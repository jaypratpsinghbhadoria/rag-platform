
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

@dataclass
class ExtractedBlock:
    text: str
    page_number: Optional[int] = None
    section: str = ''
    source_type: str = ''
    source_uri: str = ''
    meta: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ExtractionResult:
    blocks: List[ExtractedBlock] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    extractor: str = ''

    @property
    def text(self) -> str:
        return '\n\n'.join(b.text for b in self.blocks if b.text and b.text.strip())
