
from __future__ import annotations
from .base import ExtractionResult, ExtractedBlock
import pandas as pd

def extract_excel(path: str, filename: str) -> ExtractionResult:
    xls = pd.ExcelFile(path)
    blocks = []
    meta = {'format': 'excel', 'sheets': xls.sheet_names}
    for sheet in xls.sheet_names:
        df = pd.read_excel(path, sheet_name=sheet, dtype=str).fillna('')
        cols = list(df.columns)
        blocks.append(ExtractedBlock(text=f"Sheet: {sheet}\nColumns: {', '.join(str(c) for c in cols)}\nRows: {len(df)}", section=f'Sheet:{sheet}', source_type='excel', meta={'sheet': sheet, 'columns': [str(c) for c in cols], 'row_count': len(df)}))
        batch_size = 20
        for start in range(0, len(df), batch_size):
            batch = df.iloc[start:start+batch_size]
            lines = [f"Sheet: {sheet} | Rows {start+1}-{start+len(batch)}"]
            lines.append(' | '.join(str(c) for c in cols))
            lines.append(' | '.join(['---']*len(cols)))
            for _, row in batch.iterrows():
                lines.append(' | '.join(str(row.get(c,'')) for c in cols))
            blocks.append(ExtractedBlock(text='\n'.join(lines), section=f'Sheet:{sheet} rows {start+1}-{start+len(batch)}', source_type='excel_rows', meta={'sheet': sheet, 'row_start': start+1, 'row_end': start+len(batch), 'columns': [str(c) for c in cols]}))
    return ExtractionResult(blocks=blocks, metadata=meta, extractor='excel')
