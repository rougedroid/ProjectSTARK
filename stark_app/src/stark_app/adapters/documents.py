from pathlib import Path
import json
import fitz
from ..config import Config
class Documents:
    def __init__(self,cfg:Config):self.cfg=cfg;self.dir=cfg.data_dir/'documents';self.dir.mkdir(parents=True,exist_ok=True)
    def path(self,document_id:str)->Path|None:
        # Only locally uploaded documents can be opened; never accept arbitrary paths.
        if not document_id or not all(c.isalnum() or c in '_-' for c in document_id):return None
        p=self.dir/(document_id+'.pdf')
        return p if p.is_file() else None
    def text(self,document_id:str|None)->str:
        p=self.path(document_id or '')
        if not p and document_id:
            mapping=self.cfg.data_dir/'document_map.json'
            if mapping.exists():
                upload_id=json.loads(mapping.read_text()).get(document_id)
                p=self.path(upload_id) if upload_id else None
        if not p:return ''
        with fitz.open(p) as pdf:return '\n'.join(f'[PDF page {i+1}] '+page.get_text() for i,page in enumerate(pdf))[:self.cfg.max_context_chars]
