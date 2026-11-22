from ..config import Config
from .graph import Graph
class Reasoner:
    def __init__(self,cfg:Config):self.graph=Graph(cfg)
    def run(self,goal:dict,document_id:str|None):
        from neo_reasoning import Workspace,Pattern,Controller
        from neo_reasoning.operators import StructuredForwardInference,StructuredHypothesisTesting,StructuredBackwardChaining,NormativeAnalysis
        if not all(isinstance(goal.get(k),str) and goal[k].strip() for k in ('subject','predicate')):
            return {'steps':[],'diagnostics':['No usable structured goal; reasoning skipped'],'goal':goal}
        pattern=Pattern(goal['subject'],goal['predicate'],goal.get('object',''))
        ws=Workspace(goal=pattern,document_ids=[document_id] if document_id else [])
        controller=Controller()
        for op in (StructuredForwardInference(),StructuredHypothesisTesting(),StructuredBackwardChaining(),NormativeAnalysis()):controller.register(op)
        steps=[]
        with self.graph.open(ws.document_ids) as graph:
            for action in controller.actions(graph,ws):
                try:result=controller.execute(graph,ws,action);steps.append({'operator':action.operator,'result':result})
                except Exception as exc:steps.append({'operator':action.operator,'error':str(exc)})
        return {'steps':steps,'diagnostics':[s['error'] for s in steps if 'error' in s],'goal':goal}
