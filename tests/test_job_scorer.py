import json
from unittest.mock import MagicMock, patch
from job_scorer import score_job

MOCK_RESPONSE = {
    "score": 8,
    "motivazione": "Forte match su React e TypeScript. Gap su Kafka.",
    "punti_forti": ["React", "TypeScript"],
    "gap": ["Kafka"]
}

def _make_mock_client(response_json: dict):
    mock_msg = MagicMock()
    mock_msg.content[0].text = json.dumps(response_json)
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_msg
    return mock_client

def test_score_job_returns_correct_shape():
    job = {"titolo": "Frontend Dev", "azienda": "Acme", "descrizione": "React, TypeScript required"}
    with patch("job_scorer.anthropic.Anthropic", return_value=_make_mock_client(MOCK_RESPONSE)):
        result = score_job("CV text here", job)
    assert result["score"] == 8
    assert isinstance(result["motivazione"], str)
    assert isinstance(result["punti_forti"], list)
    assert isinstance(result["gap"], list)

def test_score_job_uses_correct_model():
    job = {"titolo": "Dev", "azienda": "Co", "descrizione": "stuff"}
    mock_client = _make_mock_client(MOCK_RESPONSE)
    with patch("job_scorer.anthropic.Anthropic", return_value=mock_client):
        score_job("cv", job)
    call_kwargs = mock_client.messages.create.call_args
    assert call_kwargs.kwargs["model"] == "claude-haiku-4-5-20251001"
