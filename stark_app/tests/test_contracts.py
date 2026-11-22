from stark_app.contracts import Query,Answer
def test_query_defaults():
    q=Query(question='Is termination allowed?')
    assert q.provider is None and q.document_id is None
def test_answer_contract():
    a=Answer(answer='Unknown',status='unresolved',provider='ollama',mode='hybrid')
    assert a.reasoning_steps==[] and a.citations==[]
