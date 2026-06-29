import json
from datetime import date
from pathlib import Path

TRACKER_PATH = Path("applications.json")

_STATO_KEYS = {
    "Candidato": "candidato",
    "In corso": "in_corso",
    "Rifiutato": "rifiutato",
    "Da valutare": "da_valutare",
}

def load() -> dict:
    return json.loads(TRACKER_PATH.read_text(encoding="utf-8"))

def save(data: dict) -> None:
    apps = data["applications"]
    summary = {"total": len(apps)}
    for stato, key in _STATO_KEYS.items():
        summary[key] = sum(1 for a in apps if a.get("stato") == stato)
    data["summary"] = summary
    data["last_updated"] = date.today().isoformat()
    TRACKER_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def is_duplicate(data: dict, azienda: str, titolo: str) -> bool:
    return any(
        a.get("azienda") == azienda and a.get("titolo") == titolo
        for a in data["applications"]
    )

def add_job(data: dict, job: dict, score_result: dict) -> None:
    score = score_result["score"]
    data["applications"].append({
        "azienda": job["azienda"],
        "titolo": job["titolo"],
        "sede": job["sede"],
        "stato": "Da valutare",
        "data_candidatura": date.today().isoformat(),
        "note": f"Score {score}/10 — {score_result['motivazione']}",
        "priorita": "alta" if score >= 8 else "media",
        "url": job.get("url", ""),
        "score": score,
    })
