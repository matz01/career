from pathlib import Path
import pytest
from cv_parser import parse_cv

CV_PATH = Path("CV_Matteo_Villa_EN.pdf")

def test_parse_cv_returns_nonempty_string():
    if not CV_PATH.exists():
        pytest.skip("CV PDF non trovato — eseguire dalla root del progetto")
    text = parse_cv()
    assert isinstance(text, str)
    assert len(text) > 100

def test_parse_cv_contains_name():
    if not CV_PATH.exists():
        pytest.skip("CV PDF non trovato")
    text = parse_cv()
    assert "Matteo" in text or "Villa" in text
