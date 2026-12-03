import asyncio
import json
from types import SimpleNamespace
from stark_app.orchestrator import Orchestrator
from stark_app.contracts import Query
from stark_app.adapters.reasoner import Reasoner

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

def test_reasoner_output_sent_to_gemini(tmp_path):
    p=tmp_path/'x.pdf';p.write_bytes(b'%PDF-test')
    o=Orchestrator.__new__(Orchestrator)
    o.docs=SimpleNamespace(path=lambda _:p)
    reasoner_runs=[]
    o.reasoner=SimpleNamespace(
        preview_facts=lambda doc_id,pdf_path:('doc_123',[{'id':'prop_1','subject':'Provider','predicate':'must deliver','object':'report','modality':'obligation','normalized_text':'Provider must deliver report'}]),
        fallback_goal=Reasoner.fallback_goal,
        run=lambda goal,neo4j_doc_id,raw_doc_id:(
            reasoner_runs.append((goal,neo4j_doc_id,raw_doc_id)) or {
                'connected':True,
                'neo4j_document_id':neo4j_doc_id,
                'document_in_neo4j':True,
                'fact_count':1,
                'goal':goal,
                'matched_propositions':[{'proposition_id':'prop_1','triple':['Provider','must deliver','report'],'modality':'obligation','normalized_text':'Provider must deliver report','source_quote':'Provider must deliver report.','bindings':{}}],
                'sample_propositions':[],
                'operator_outputs':[{'operator':'hypothesis_testing','result':{'status':'unknown','qualified_fact_ids':['prop_1']}}],
                'executed_operations':1,
                'unresolved_questions':[],
                'diagnostics':[],
            }
        ),
    )
    calls=[]
    async def generate(system,user,provider,json_mode=False):
        return '{"subject":"Provider","predicate":"must deliver","object":"report","modality":"obligation"}'
    async def answer_pdf(system,prompt,pdf_path,history,provider,json_mode=False):
        calls.append((prompt,json_mode))
        if json_mode:
            return '{"operators":[{"id":"op1","operator":"HypothesisTesting","clause":"Provider must deliver report.","page":2,"outcome":"Matches Neo4j prop_1","depends_on":[]}]}'
        return 'The Provider must deliver the report (page 2).'
    o.llm=SimpleNamespace(generate=generate,answer_pdf=answer_pdf)

    r=asyncio.run(o.answer(Query(question='What must Provider deliver?',document_id='upload_abc')))
    assert len(reasoner_runs)==1
    assert reasoner_runs[0][1]=='doc_123'
    assert len(calls)==2
    assert 'NEO4J REASONING ENGINE OUTPUT' in calls[0][0]
    assert 'hypothesis_testing' in calls[0][0]
    assert 'neo4j_reasoning' in json.loads(calls[1][0])
    assert r.answer=='The Provider must deliver the report (page 2).'
    assert r.structured['neo4j_document_id']=='doc_123'
    assert r.structured['executed_operations']==1
    assert r.citations and r.citations[0]['proposition_id']=='prop_1'
    assert r.reasoning_steps[0]['source']=='neo4j_reasoner_and_ai_explanation'
