from ..config import Config
class Ingest:
    def __init__(self,cfg:Config):self.cfg=cfg
    def run(self,path:str,max_clauses:int|None=None,revision:str|None=None):
        from legal_graph_ingest import GraphIngestor
        with GraphIngestor(ollama_model=self.cfg.ollama_model,neo4j_uri=self.cfg.neo4j_uri,neo4j_username=self.cfg.neo4j_username,neo4j_password=self.cfg.neo4j_password,neo4j_database=self.cfg.neo4j_database) as ingestor:
            report=ingestor.ingest(path,resolve=False,max_clauses=max_clauses,revision=revision)
            return vars(report)
