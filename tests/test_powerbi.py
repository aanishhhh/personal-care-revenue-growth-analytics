from pathlib import Path
import pytest
from src.powerbi import parse_dax


def test_multiline_dax():
    root=Path(__file__).resolve().parents[1]
    blocks=parse_dax((root/'dashboard/measures.dax').read_text(encoding='utf-8'))
    definitions=dict(blocks)
    assert len(blocks)==24
    assert not any(n.lower().startswith('var ') for n in definitions)
    for name in ['Scenario GP','Scenario Revenue','Scenario Units','Scenario Delta GP','Selected Delta Units','Other Brand Delta Units']:
        expr=definitions[name]
        assert expr.startswith('VAR p =')
        assert '\nVAR d =' in expr
        assert '\nRETURN IF(' in expr
        assert expr.count('(')==expr.count(')')


def test_duplicate_dax_rejected():
    with pytest.raises(ValueError,match='Duplicate'):
        parse_dax('Test Measure = 1\ntest measure = 2')
