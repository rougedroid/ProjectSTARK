from pathlib import Path
import json
import fitz
from ..config import Config
class Documents:
    def __init__(self,cfg:Config):
        self.cfg=cfg;self.dir=cfg.data_dir/'documents';self.dir.mkdir(parents=True,exist_ok=True)
    def path(self,document_id:str|None)->Path|None:
        if not document_id or not all(c.isalnum() or c in '_-' for c in document_id):return None
        p=self.dir/(document_id+'.pdf')
        if p.is_file():return p
        mapping=self.cfg.data_dir/'document_map.json'
        if mapping.is_file():
            upload_id=json.loads(mapping.read_text()).get(document_id)
            if upload_id and all(c.isalnum() or c in '_-' for c in upload_id):
                p=self.dir/(upload_id+'.pdf')
                if p.is_file():return p
        return None
    def text(self,document_id:str|None)->str:
        p=self.path(document_id)
        if not p:return ''
        with fitz.open(p) as pdf:return '\n'.join(f'[PDF page {i+1}] '+page.get_text() for i,page in enumerate(pdf))
    def list(self):
        labels=self.cfg.data_dir/'uploads.json'
        names=json.loads(labels.read_text()) if labels.is_file() else {}
        return [{'document_id':f.stem,'filename':names.get(f.stem,f.name),'source':'local_pdf'} for f in sorted(self.dir.glob('upload_*.pdf'))]
