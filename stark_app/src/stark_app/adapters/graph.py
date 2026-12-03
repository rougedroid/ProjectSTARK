import hashlib
import json
from pathlib import Path
from ..config import Config

class Graph:
    def __init__(self,cfg:Config):self.cfg=cfg
    def open(self,docs=None):
        from neo_reasoning import KnowledgeGraph
        return KnowledgeGraph(self.cfg.neo4j_uri,self.cfg.neo4j_username,self.cfg.neo4j_password,self.cfg.neo4j_database,document_ids=docs or [])
    def documents(self):
        with self.open() as graph:return [vars(d) for d in graph.documents()]
    def resolve_document_id(self,document_id:str|None=None,pdf_path:Path|None=None)->str|None:
        mapping=self.cfg.data_dir/'document_map.json'
        if document_id and mapping.is_file():
            try:
                links=json.loads(mapping.read_text())
                if document_id in links:return document_id
                for doc_id,upload_id in links.items():
                    if upload_id==document_id:return doc_id
            except (ValueError,OSError):pass
        file_sha=hashlib.sha256(pdf_path.read_bytes()).hexdigest() if pdf_path and pdf_path.is_file() else None
        docs=self.documents()
        if document_id:
            for d in docs:
                if d.get('document_id')==document_id:return d['document_id']
        if file_sha:
            for d in docs:
                if d.get('sha256')==file_sha:return d['document_id']
        if pdf_path:
            for d in docs:
                if d.get('filename')==pdf_path.name:return d['document_id']
        return None
    def retrieve(self,document_id=None,limit=120):
        with self.open([document_id] if document_id else []) as graph:
            return [dict(id=p.proposition_id,subject=p.subject,predicate=p.predicate,object=p.object,modality=p.modality,source_quote=p.source_quote,normalized_text=p.normalized_text,logic_json=p.logic_json) for p in graph.facts(limit=limit)]
    def health(self):
        with self.open() as graph:graph.driver.verify_connectivity()
        return True
