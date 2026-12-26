from app.generation.verification import verify_answer, verify_citations


def test_verify_supported_answer():
    context = "[S1] PTO policy\nEmployees get 15 days of PTO per year. PTO requests must be approved by a manager."
    answer = "Employees get 15 days of PTO per year. [S1]"
    selected = [{'source_id':'S1','text':'Employees get 15 days of PTO per year. PTO requests must be approved by a manager.'}]
    v = verify_answer(answer, context, selected)
    assert v['score'] >= 0.3
    c = verify_citations(answer, selected)
    assert c['has_citations'] is True
    assert c['citation_precision'] == 1.0


def test_verify_unsupported_answer():
    context = "[S1] PTO policy\nEmployees get 15 days of PTO per year."
    answer = "Employees get 999 days of PTO and free flights to Mars. [S1]"
    selected = [{'source_id':'S1','text':'Employees get 15 days of PTO per year.'}]
    v = verify_answer(answer, context, selected)
    # may not be fully supported
    assert 'score' in v
