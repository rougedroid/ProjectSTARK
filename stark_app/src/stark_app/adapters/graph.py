from ..config import Config
class Graph:
    def __init__(self,cfg:Config):self.cfg=cfg
    def open(self,docs=None):
        from neo_reasoning import KnowledgeGraph
        return KnowledgeGraph(self.cfg.neo4j_uri,self.cfg.neo4j_username,self.cfg.neo4j_password,self.cfg.neo4j_database,document_ids=docs or [])
    def documents(self):
        with self.open() as graph:return [vars(d) for d in graph.documents()]
    def retrieve(self,document_id=None,limit=120):
        with self.open([document_id] if document_id else []) as graph:
            return [dict(id=p.proposition_id,subject=p.subject,predicate=p.predicate,object=p.object,modality=p.modality,source_quote=p.source_quote,normalized_text=p.normalized_text,logic_json=p.logic_json) for p in graph.facts(limit=limit)]
    def health(self):
        with self.open() as graph:graph.driver.verify_connectivity()
        return True
