import asyncio
import json
from uuid import uuid4
from .contracts import Query, Answer
from .adapters.llm import Provider, parse_json
from .adapters.documents import Documents
from .adapters.graph import Graph
from .adapters.reasoner import Reasoner
from .prompts import ANSWER_SYSTEM, GOAL_SYSTEM, OPERATOR_SYSTEM
from pydantic import BaseModel, Field

class Operator(BaseModel):
    id: str = ""
    depends_on: list[str] = Field(default_factory=list,max_length=30)
    operator: str = Field(min_length=1,max_length=80)
    clause: str = Field(max_length=4000)
    page: int | None = Field(default=None, ge=1)
    outcome: str = Field(min_length=1,max_length=4000)

def _extract_citations(reasoner_output: dict | None) -> list[dict]:
    if not isinstance(reasoner_output, dict):
        return []
    seen, citations = set(), []
    for m in reasoner_output.get('matched_propositions') or []:
        pid = m.get('proposition_id')
        if pid and pid not in seen:
            seen.add(pid)
            citations.append({'proposition_id': pid, 'triple': m.get('triple'), 'quote': m.get('source_quote', '')})
    for op in reasoner_output.get('operator_outputs') or []:
        res = op.get('result') if isinstance(op, dict) else None
        if not isinstance(res, dict):
            continue
        for key in ('supporting_fact_ids', 'contradicting_fact_ids', 'qualified_fact_ids', 'seeds'):
            for pid in res.get(key) or []:
                if isinstance(pid, str) and pid and pid not in seen:
                    seen.add(pid)
                    citations.append({'proposition_id': pid, 'operator': op.get('operator')})
    return citations

class Orchestrator:
    def __init__(self,cfg):
        self.cfg=cfg; self.llm=Provider(cfg); self.docs=Documents(cfg); self.graph=Graph(cfg); self.reasoner=Reasoner(cfg,self.graph)
    async def answer(self,q:Query)->Answer:
        path=self.docs.path(q.document_id)
        common=dict(provider='gemini',mode='hybrid',structured={'source':'original_pdf','operator_source':'ai_generated_explanation'})
        if not path:
            return Answer(answer='Select or upload the original PDF first.',status='unresolved',**common)
        diagnostics=[]; reasoner_output=None; reasoner=getattr(self,'reasoner',None)
        if reasoner is not None:
            neo4j_doc_id=None; preview_facts=[]
            try:
                neo4j_doc_id,preview_facts=await asyncio.to_thread(reasoner.preview_facts,q.document_id,path)
            except Exception as exc:
                diagnostics.append('Neo4j lookup failed: '+str(exc))
            goal={}
            try:
                candidates=[{'id':f['id'],'triple':[f['subject'],f['predicate'],f['object']],'modality':f.get('modality'),'text':f.get('normalized_text','')} for f in preview_facts[:25]]
                goal_prompt=json.dumps({'question':q.question,'candidate_propositions':candidates},ensure_ascii=False)
                raw_goal=await self.llm.generate(GOAL_SYSTEM,goal_prompt,'gemini',json_mode=True)
                parsed_goal=parse_json(raw_goal)
                if isinstance(parsed_goal,dict) and str(parsed_goal.get('subject','')).strip() and str(parsed_goal.get('predicate','')).strip():
                    goal=parsed_goal
            except Exception:
                pass
            if not goal:
                goal=reasoner.fallback_goal(q.question,preview_facts)
            try:
                reasoner_output=await asyncio.to_thread(reasoner.run,goal,neo4j_doc_id,q.document_id)
                diagnostics.extend(reasoner_output.get('diagnostics') or [])
            except Exception as exc:
                reasoner_output={'connected':False,'error':str(exc),'goal':goal,'operator_outputs':[]}
                diagnostics.append('Neo4j reasoner failed: '+str(exc))
        if reasoner_output is not None:
            common['structured']={
                'source':'original_pdf_and_neo4j_reasoner' if reasoner_output.get('connected') else 'original_pdf',
                'operator_source':'neo4j_reasoner_and_ai_explanation' if reasoner_output.get('connected') else 'ai_generated_explanation',
                'neo4j_document_id':reasoner_output.get('neo4j_document_id'),
                'document_in_neo4j':reasoner_output.get('document_in_neo4j',False),
                'fact_count':reasoner_output.get('fact_count',0),
                'goal':reasoner_output.get('goal'),
                'executed_operations':reasoner_output.get('executed_operations',0),
                'neo4j_operator_outputs':reasoner_output.get('operator_outputs',[]),
                'unresolved_questions':reasoner_output.get('unresolved_questions',[]),
            }
            reasoner_json=json.dumps(reasoner_output,ensure_ascii=False,default=str)[:14000]
            answer_prompt=f"Question: {q.question}\n\nNEO4J REASONING ENGINE OUTPUT:\n{reasoner_json}\n\nAnswer using the attached original PDF as primary evidence while incorporating the Neo4j reasoning output above."
        else:
            answer_prompt=q.question
        try:
            response=await self.llm.answer_pdf(ANSWER_SYSTEM,answer_prompt,path,q.history,'gemini')
        except Exception as exc:
            return Answer(answer='PDF analysis failed: '+str(exc),status='unresolved',diagnostics=diagnostics+[str(exc)],**common)
        steps=[]
        op_payload={'question':q.question,'answer':response[:10000],'previous_operators':q.previous_operators}
        if reasoner_output is not None:
            op_payload['neo4j_reasoning']=json.loads(json.dumps(reasoner_output,ensure_ascii=False,default=str))
        prompt=json.dumps(op_payload,ensure_ascii=False)
        step_source='neo4j_reasoner_and_ai_explanation' if reasoner_output and reasoner_output.get('connected') else 'ai_generated_explanation'
        for attempt in range(2):
            try:
                raw=await self.llm.answer_pdf(OPERATOR_SYSTEM,prompt,path,[],'gemini',json_mode=True)
                obj=parse_json(raw)
                records=obj.get('operators') if isinstance(obj,dict) else None
                if not isinstance(records,list): raise ValueError('Expected operator array')
                steps=[]
                known={str(x.get("id")):str(x.get("id")) for x in q.previous_operators if x.get("id")}
                for record in records[:6]:
                    try:
                        op=Operator.model_validate(record)
                        uid=uuid4().hex
                        deps=list(dict.fromkeys(known[d] for d in op.depends_on if d in known))
                        steps.append({**op.model_dump(),'id':uid,'depends_on':deps,'source':step_source})
                        if op.id and op.id not in known: known[op.id]=uid
                    except (ValueError,TypeError): continue
                if not steps and (records or not q.previous_operators): raise ValueError('No valid operator records returned')
                break
            except Exception as exc:
                diagnostics.append('Operator generation attempt '+str(attempt+1)+': '+str(exc))
        citations=_extract_citations(reasoner_output)
        return Answer(answer=response,status='llm_interpreted',citations=citations,reasoning_steps=steps,diagnostics=diagnostics,**common)
