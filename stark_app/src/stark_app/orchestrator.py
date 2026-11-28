import json
from uuid import uuid4
from .contracts import Query, Answer
from .adapters.llm import Provider, parse_json
from .adapters.documents import Documents
from .adapters.graph import Graph
from .prompts import ANSWER_SYSTEM, OPERATOR_SYSTEM
from pydantic import BaseModel, Field

class Operator(BaseModel):
    id: str = ""
    depends_on: list[str] = Field(default_factory=list,max_length=30)
    operator: str = Field(min_length=1,max_length=80)
    clause: str = Field(max_length=4000)
    page: int | None = Field(default=None, ge=1)
    outcome: str = Field(min_length=1,max_length=4000)

class Orchestrator:
    def __init__(self,cfg):
        self.cfg=cfg; self.llm=Provider(cfg); self.docs=Documents(cfg); self.graph=Graph(cfg)
    async def answer(self,q:Query)->Answer:
        path=self.docs.path(q.document_id)
        common=dict(provider='gemini',mode='ai',structured={'source':'original_pdf','operator_source':'ai_generated_explanation'})
        if not path:
            return Answer(answer='Select or upload the original PDF first.',status='unresolved',**common)
        try:
            response=await self.llm.answer_pdf(ANSWER_SYSTEM,q.question,path,q.history,'gemini')
        except Exception as exc:
            return Answer(answer='PDF analysis failed: '+str(exc),status='unresolved',diagnostics=[str(exc)],**common)
        steps=[]; diagnostics=[]
        prompt=json.dumps({'question':q.question,'answer':response,'previous_operators':q.previous_operators},ensure_ascii=False)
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
                        steps.append({**op.model_dump(),'id':uid,'depends_on':deps,'source':'ai_generated_explanation'})
                        if op.id and op.id not in known: known[op.id]=uid
                    except (ValueError,TypeError): continue
                if not steps and (records or not q.previous_operators): raise ValueError('No valid operator records returned')
                break
            except Exception as exc:
                diagnostics.append('Operator generation attempt '+str(attempt+1)+': '+str(exc))
        return Answer(answer=response,status='llm_interpreted',reasoning_steps=steps,diagnostics=diagnostics,**common)
