
from __future__ import annotations
import httpx
import time
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Tuple
from app.security.ssrf import validate_url, is_safe_redirect
from app.ingestion.extractors.html_extractor import extract_html_content
from app.ingestion.extractors.base import ExtractionResult, ExtractedBlock


def fetch_url(url: str, timeout: int = 10) -> Tuple[str, str, bytes]:
    url = validate_url(url)
    with httpx.Client(timeout=timeout, follow_redirects=False, headers={'User-Agent': 'RAGPlatformBot/1.0'}) as client:
        current = url
        for _ in range(5):
            resp = client.get(current)
            if resp.is_redirect:
                loc = resp.headers.get('location', '')
                if not is_safe_redirect(current, loc):
                    raise ValueError('Unsafe redirect blocked')
                current = urljoin(current, loc)
                current = validate_url(current)
                continue
            resp.raise_for_status()
            ctype = resp.headers.get('content-type', '')
            return current, ctype, resp.content
    raise ValueError('Too many redirects')


def ingest_url(url: str, timeout: int = 10) -> ExtractionResult:
    final_url, ctype, content = fetch_url(url, timeout=timeout)
    ctype_lower = (ctype or '').lower()
    if 'application/pdf' in ctype_lower or final_url.lower().endswith('.pdf'):
        # save temp and extract
        import tempfile, os
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
        tmp.write(content)
        tmp.close()
        try:
            from app.ingestion.extractors.pdf_extractor import extract_pdf
            res = extract_pdf(tmp.name, os.path.basename(urlparse(final_url).path) or 'downloaded.pdf')
            for b in res.blocks:
                b.source_uri = final_url
            res.metadata['source_uri'] = final_url
            res.metadata['canonical_url'] = final_url
            return res
        finally:
            os.unlink(tmp.name)
    if 'text/plain' in ctype_lower or final_url.lower().endswith('.txt'):
        text = content.decode('utf-8', errors='ignore')
        return ExtractionResult(blocks=[ExtractedBlock(text=text, source_type='txt', source_uri=final_url, section=final_url)], metadata={'source_uri': final_url, 'format': 'txt'}, extractor='text')
    # default html
    html = content.decode('utf-8', errors='ignore')
    res = extract_html_content(html, source_uri=final_url, filename=final_url)
    res.metadata['source_uri'] = final_url
    res.metadata['canonical_url'] = final_url
    return res


def crawl_site(start_url: str, max_pages: int = 5, max_depth: int = 1, timeout: int = 10) -> List[Dict[str, Any]]:
    start_url = validate_url(start_url)
    origin = urlparse(start_url)
    seen = set()
    q = [(start_url, 0)]
    results = []
    while q and len(results) < max_pages:
        url, depth = q.pop(0)
        if url in seen:
            continue
        seen.add(url)
        try:
            final_url, ctype, content = fetch_url(url, timeout=timeout)
        except Exception as e:
            results.append({'url': url, 'status': 'failed', 'error': str(e)})
            continue
        page = {'url': final_url, 'status': 'ok', 'content_type': ctype, 'depth': depth}
        results.append(page)
        if depth < max_depth and 'text/html' in (ctype or '').lower():
            soup = BeautifulSoup(content.decode('utf-8', errors='ignore'), 'lxml')
            for a in soup.find_all('a', href=True):
                href = urljoin(final_url, a['href'])
                parsed = urlparse(href)
                if parsed.scheme not in {'http','https'}:
                    continue
                if parsed.netloc != origin.netloc:
                    continue
                href = parsed._replace(fragment='').geturl()
                if href not in seen:
                    try:
                        validate_url(href)
                        q.append((href, depth+1))
                    except Exception:
                        pass
        time.sleep(0.2)
    return results
