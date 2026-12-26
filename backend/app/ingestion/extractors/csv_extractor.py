
from __future__ import annotations
from .base import ExtractionResult, ExtractedBlock
import pandas as pd

def extract_csv(path: str, filename: str, sep=None) -> ExtractionResult:
    try:
        if sep is None:
            # try to detect
            df = pd.read_csv(path, sep=None, engine='python', dtype=str).fillna('')
        else:
            df = pd.read_csv(path, sep=sep, dtype=str).fillna('')
    except Exception:
        df = pd.read_csv(path, dtype=str).fillna('')
    blocks = []
    # represent as row-wise chunks for retrieval friendliness
    cols = list(df.columns)
    # summary block
    summary = f"CSV file: {filename}\nColumns: {', '.join(cols)}\nRows: {len(df)}"
    blocks.append(ExtractedBlock(text=summary, section='summary', source_type='csv', meta={'columns': cols, 'row_count': len(df)}))
    # row blocks in batches
    batch_size = 20
    for start in range(0, len(df), batch_size):
        batch = df.iloc[start:start+batch_size]
        lines = [f"Rows {start+1}-{min(start+batch_size, len(df))} of {filename}"]
        lines.append(' | '.join(cols))
        lines.append(' | '.join(['---']*len(cols)))
        for i, (_, row) in enumerate(batch.iterrows(), start=start+1):
            lines.append(' | '.join(str(row.get(c,'')) for c in cols))
        blocks.append(ExtractedBlock(text='\n'.join(lines), section=f'rows {start+1}-{start+len(batch)}', source_type='csv_rows', meta={'row_start': start+1, 'row_end': start+len(batch), 'columns': cols}))
    return ExtractionResult(blocks=blocks, metadata={'format': 'csv', 'columns': cols, 'row_count': len(df)}, extractor='csv')
