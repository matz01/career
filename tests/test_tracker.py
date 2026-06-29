import copy
import json
import pytest
from pathlib import Path
from unittest.mock import patch
from tracker import load, save, is_duplicate, add_job

SAMPLE_DATA = {
    "last_updated": "2026-06-29",
    "summary": {"total": 1, "candidato": 1, "in_corso": 0, "rifiutato": 0, "da_valutare": 0},
    "applications": [
        {
            "azienda": "Revolut", "titolo": "Frontend Developer", "sede": "Remote",
            "stato": "Candidato", "data_candidatura": "2026-06-29", "note": "", "priorita": "alta"
        }
    ]
}

def test_is_duplicate_found():
    assert is_duplicate(SAMPLE_DATA, "Revolut", "Frontend Developer") is True

def test_is_duplicate_not_found():
    assert is_duplicate(SAMPLE_DATA, "Revolut", "Backend Developer") is False

def test_add_job_appends_entry():
    data = copy.deepcopy(SAMPLE_DATA)
    job = {"azienda": "Stripe", "titolo": "Frontend Dev", "sede": "Remote",
           "url": "https://linkedin.com/jobs/1", "descrizione": "..."}
    score_result = {"score": 8, "motivazione": "Forte match su React.", "punti_forti": ["React"], "gap": []}
    add_job(data, job, score_result)
    assert len(data["applications"]) == 2
    new = data["applications"][-1]
    assert new["azienda"] == "Stripe"
    assert new["score"] == 8
    assert new["priorita"] == "alta"
    assert new["stato"] == "Da valutare"
    assert "8/10" in new["note"]

def test_add_job_media_priority():
    data = copy.deepcopy(SAMPLE_DATA)
    job = {"azienda": "Acme", "titolo": "Dev", "sede": "Remote",
           "url": "https://linkedin.com/jobs/2", "descrizione": "..."}
    score_result = {"score": 7, "motivazione": "Buon match.", "punti_forti": [], "gap": []}
    add_job(data, job, score_result)
    assert data["applications"][-1]["priorita"] == "media"

def test_save_recalculates_summary(tmp_path):
    data = copy.deepcopy(SAMPLE_DATA)
    tracker_file = tmp_path / "applications.json"
    tracker_file.write_text(json.dumps(data))
    with patch("tracker.TRACKER_PATH", tracker_file):
        save(data)
        saved = json.loads(tracker_file.read_text())
    assert saved["summary"]["total"] == 1
    assert saved["summary"]["candidato"] == 1
    assert saved["last_updated"] is not None
