import asyncio
from types import SimpleNamespace
from stark_app.orchestrator import Orchestrator
from stark_app.contracts import Query

def test_pipeline(tmp_path):
    p=tmp_path/'x.pdf';p.write_bytes(b'%PDF-test')
    o=Orchestrator.__new__(Orchestrator);o.docs=SimpleNamespace(path=lambda _:p)
    calls=[]
    async def answer(*args,**kwargs):
        calls.append((args,kwargs));assert args[2]==p
        if kwargs.get('json_mode'):return '{"operators":[{"operator":"EntityResolution","clause":"Client is A","page":1,"outcome":"A is client"}]}'
        return 'A is the client.'
    o.llm=SimpleNamespace(answer_pdf=answer)
    r=asyncio.run(o.answer(Query(question='Who is client?')))
    assert r.answer=='A is the client.' and r.reasoning_steps[0]['page']==1 and len(calls)==2
    async def broken(*args,**kwargs):
        if kwargs.get('json_mode'):return 'bad JSON'
        return 'Answer preserved'
    o.llm=SimpleNamespace(answer_pdf=broken)
    r=asyncio.run(o.answer(Query(question='Who is client?')))
    assert r.answer=='Answer preserved' and not r.reasoning_steps and len(r.diagnostics)==2

def test_incremental_dependencies(tmp_path):
    p=tmp_path/'x.pdf';p.write_bytes(b'%PDF-test')
    o=Orchestrator.__new__(Orchestrator);o.docs=SimpleNamespace(path=lambda _:p)
    async def answer(*args,**kwargs):
        if not kwargs.get('json_mode'):return 'Answer'
        return '{"operators":[{"id":"a","operator":"EvidenceLookup","clause":"A","outcome":"A","depends_on":["old","unknown","b"]},{"id":"b","operator":"ForwardInference","clause":"B","outcome":"B","depends_on":["a","old"]}]}'
    o.llm=SimpleNamespace(answer_pdf=answer)
    r=asyncio.run(o.answer(Query(question='Follow up',previous_operators=[{'id':'old'}])))
    a,b=r.reasoning_steps
    assert a['depends_on']==['old'] and b['depends_on']==[a['id'],'old']
