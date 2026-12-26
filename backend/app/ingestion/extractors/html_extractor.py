
from __future__ import annotations
from .base import ExtractionResult, ExtractedBlock
from bs4 import BeautifulSoup
import re

def extract_html_content(html: str, source_uri: str = '', filename: str = '') -> ExtractionResult:
    soup = BeautifulSoup(html, 'lxml')
    for tag in soup(['script', 'style', 'noscript', 'nav', 'footer', 'header', 'aside', 'form', 'iframe']):
        tag.decompose()
    title = ''
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
    # prefer main/article
    main = soup.find('main') or soup.find('article') or soup.find('body') or soup
    blocks = []
    # extract headings and paragraphs/tables/lists
    current_section = title or filename or source_uri
    buf = []
    def flush():
        nonlocal buf
        txt = '\n'.join([l for l in buf if l.strip()]).strip()
        if txt:
            blocks.append(ExtractedBlock(text=txt, section=current_section, source_type='html', source_uri=source_uri, meta={'title': title}))
        buf = []
    for el in main.find_all(['h1','h2','h3','h4','h5','h6','p','li','pre','table','blockquote']):
        name = el.name.lower()
        if name in {'h1','h2','h3','h4','h5','h6'}:
            flush()
            current_section = el.get_text(' ', strip=True) or current_section
            buf.append(current_section)
        elif name == 'table':
            flush()
            rows = []
            for tr in el.find_all('tr'):
                cells = [c.get_text(' ', strip=True) for c in tr.find_all(['th','td'])]
                if cells:
                    rows.append(cells)
            if rows:
                header = rows[0]
                lines = [' | '.join(header), ' | '.join(['---']*len(header))]
                for r in rows[1:]:
                    lines.append(' | '.join(r))
                blocks.append(ExtractedBlock(text='\n'.join(lines), section=current_section, source_type='html_table', source_uri=source_uri, meta={'title': title}))
        else:
            txt = el.get_text(' ', strip=True)
            if txt:
                buf.append(txt)
    flush()
    if not blocks:
        text = main.get_text('\n', strip=True)
        text = re.sub(r'\n{3,}', '\n\n', text)
        if text.strip():
            blocks.append(ExtractedBlock(text=text.strip(), section=current_section, source_type='html', source_uri=source_uri, meta={'title': title}))
    meta = {'title': title, 'format': 'html', 'source_uri': source_uri}
    # meta tags
    desc = soup.find('meta', attrs={'name': 'description'})
    if desc and desc.get('content'):
        meta['description'] = desc['content']
    canonical = soup.find('link', attrs={'rel': 'canonical'})
    if canonical and canonical.get('href'):
        meta['canonical'] = canonical['href']
    return ExtractionResult(blocks=blocks, metadata=meta, extractor='html')

def extract_html_file(path: str, filename: str) -> ExtractionResult:
    html = open(path, 'r', errors='ignore').read()
    return extract_html_content(html, filename=filename)
