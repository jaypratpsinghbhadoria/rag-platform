
from __future__ import annotations
from .base import ExtractionResult, ExtractedBlock
import json

def _flatten(obj, prefix=''):
    items = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            items.extend(_flatten(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            items.extend(_flatten(v, f"{prefix}[{i}]"))
    else:
        items.append((prefix, obj))
    return items


def extract_json(path: str, filename: str) -> ExtractionResult:
    text = open(path, 'r', errors='ignore').read()
    blocks = []
    try:
        data = json.loads(text)
    except Exception:
        # try JSONL
        lines = []
        for i, line in enumerate(text.splitlines(), start=1):
            line=line.strip()
            if not line: continue
            try:
                obj = json.loads(line)
                lines.append(obj)
            except Exception:
                pass
        if lines:
            data = lines
        else:
            raise
    # if it's a list of objects, make row-like blocks
    if isinstance(data, list):
        batch = []
        for i, item in enumerate(data, start=1):
            if isinstance(item, dict):
                flat = {k: (json.dumps(v, ensure_ascii=False) if isinstance(v,(dict,list)) else v) for k,v in item.items()}
                batch.append(flat)
            else:
                batch.append({'value': item})
            if len(batch) >= 20:
                blocks.append(_json_batch_block(batch, filename, i-len(batch)+1, i))
                batch = []
        if batch:
            blocks.append(_json_batch_block(batch, filename, len(data)-len(batch)+1, len(data)))
        meta = {'format': 'json', 'items': len(data)}
    else:
        flat = _flatten(data)
        lines = [f"{k}: {v}" for k,v in flat]
        # chunk by lines
        for i in range(0, len(lines), 40):
            chunk_lines = lines[i:i+40]
            blocks.append(ExtractedBlock(text='\n'.join(chunk_lines), section=f'{filename} part {i//40+1}', source_type='json', meta={'keys': len(chunk_lines)}))
        meta = {'format': 'json', 'keys': len(flat)}
    return ExtractionResult(blocks=blocks, metadata=meta, extractor='json')


def _json_batch_block(batch, filename, start, end):
    keys = []
    for item in batch:
        for k in item.keys():
            if k not in keys: keys.append(k)
    lines = [f"JSON records {start}-{end} from {filename}", ' | '.join(keys), ' | '.join(['---']*len(keys))]
    for item in batch:
        lines.append(' | '.join(str(item.get(k,'')) for k in keys))
    return ExtractedBlock(text='\n'.join(lines), section=f'records {start}-{end}', source_type='json_rows', meta={'row_start': start, 'row_end': end, 'columns': keys})
