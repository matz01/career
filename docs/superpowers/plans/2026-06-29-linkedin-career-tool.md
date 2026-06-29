# LinkedIn Career Matcher — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a CLI tool che scrapa offerte LinkedIn, le valuta contro il CV di Matteo usando Claude API, e aggiorna `applications.json` con le offerte rilevanti.

**Architecture:** Cinque moduli indipendenti (`cv_parser`, `tracker`, `job_scorer`, `linkedin_scraper`, `main`) più un `HISTORY.md` come log di progresso. Ogni modulo ha una responsabilità sola e comunica tramite plain Python dicts. I tre moduli di logica pura hanno test automatici; lo scraper Playwright richiede verifica manuale.

**Tech Stack:** Python 3.11+, Playwright (browser automation), pdfplumber (PDF extraction), Anthropic SDK (`anthropic`), python-dotenv (config), pytest (testing)

## Global Constraints

- Python 3.11+ required
- Output terminale in italiano (note, messaggi)
- `headless=False` per Playwright (richiesto per evitare il bot-detection di LinkedIn)
- Claude model: `claude-haiku-4-5-20251001`
- Deduplicazione: match esatto su `azienda` + `titolo`
- `applications.json` nella root del progetto (stessa dir degli script)
- `CV_Matteo_Villa_EN.pdf` nella root del progetto
- Non committare `.env` su git

---

### Task 1: Scaffolding + HISTORY.md

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `HISTORY.md`
- Create: `tests/__init__.py`

**Interfaces:**
- Produces: ambiente Python funzionante; `HISTORY.md` per tracking sessioni

- [ ] **Step 1: Crea requirements.txt**

```
playwright
pdfplumber
anthropic
python-dotenv
pytest
```

- [ ] **Step 2: Crea .env.example**

```
ANTHROPIC_API_KEY=your-key-here
CHROME_USER_DATA_DIR=./chrome-profile
```

- [ ] **Step 3: Crea HISTORY.md**

```markdown
# Development History

Log delle sessioni di sviluppo. Aggiornare all'inizio e alla fine di ogni sessione.

---

## Session 1 — 2026-06-29
**Status a fine sessione:** Design spec approvato, scaffolding completato
**Completato:**
- Design spec scritto e approvato (`docs/superpowers/specs/2026-06-29-linkedin-career-design.md`)
- Piano di implementazione scritto (`docs/superpowers/plans/2026-06-29-linkedin-career-tool.md`)
- HISTORY.md creato (questo file)
- requirements.txt, .env.example, tests/
**La prossima sessione deve iniziare da:**
- Task 2: implementare cv_parser.py
```

- [ ] **Step 4: Crea directory tests**

```bash
mkdir tests
touch tests/__init__.py
```

- [ ] **Step 5: Installa dipendenze**

```bash
pip install -r requirements.txt
playwright install chromium
```

Expected: nessun errore. Se `pdfplumber` fallisce su macOS: `pip install pdfplumber --no-binary :all:`.

- [ ] **Step 6: Copia .env.example → .env e imposta la chiave**

```bash
cp .env.example .env
# Apri .env e imposta ANTHROPIC_API_KEY
```

- [ ] **Step 7: Commit**

```bash
git add requirements.txt .env.example HISTORY.md tests/__init__.py
git commit -m "chore: project scaffolding + HISTORY.md"
```

---

### Task 2: cv_parser.py

**Files:**
- Create: `cv_parser.py`
- Test: `tests/test_cv_parser.py`

**Interfaces:**
- Produces: `parse_cv(path: Path = CV_PATH) -> str` — restituisce il testo grezzo del CV

- [ ] **Step 1: Scrivi il test che fallisce**

```python
# tests/test_cv_parser.py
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
```

- [ ] **Step 2: Esegui il test per verificare che fallisca**

```bash
pytest tests/test_cv_parser.py -v
```

Expected: `ModuleNotFoundError: No module named 'cv_parser'`

- [ ] **Step 3: Implementa cv_parser.py**

```python
from pathlib import Path
import pdfplumber

CV_PATH = Path("CV_Matteo_Villa_EN.pdf")

def parse_cv(path: Path = CV_PATH) -> str:
    with pdfplumber.open(path) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)
```

- [ ] **Step 4: Esegui il test per verificare che passi**

```bash
pytest tests/test_cv_parser.py -v
```

Expected: 2 test PASSED.

- [ ] **Step 5: Commit**

```bash
git add cv_parser.py tests/test_cv_parser.py
git commit -m "feat: add cv_parser module"
```

---

### Task 3: tracker.py

**Files:**
- Create: `tracker.py`
- Test: `tests/test_tracker.py`

**Interfaces:**
- Consumes: `applications.json` (file esistente nella root)
- Produces:
  - `load() -> dict`
  - `save(data: dict) -> None` — scrive JSON, ricalcola summary
  - `is_duplicate(data: dict, azienda: str, titolo: str) -> bool`
  - `add_job(data: dict, job: dict, score_result: dict) -> None` — muta `data` in-place

- [ ] **Step 1: Scrivi i test che falliscono**

```python
# tests/test_tracker.py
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
```

- [ ] **Step 2: Esegui i test per verificare che falliscano**

```bash
pytest tests/test_tracker.py -v
```

Expected: `ModuleNotFoundError: No module named 'tracker'`

- [ ] **Step 3: Implementa tracker.py**

```python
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
```

- [ ] **Step 4: Esegui i test per verificare che passino**

```bash
pytest tests/test_tracker.py -v
```

Expected: 5 test PASSED.

- [ ] **Step 5: Commit**

```bash
git add tracker.py tests/test_tracker.py
git commit -m "feat: add tracker module"
```

---

### Task 4: job_scorer.py

**Files:**
- Create: `job_scorer.py`
- Test: `tests/test_job_scorer.py`

**Interfaces:**
- Consumes: `cv_text: str` (da `parse_cv()`), `job: dict` (da `scrape_jobs()`)
- Produces: `score_job(cv_text: str, job: dict) -> dict`
  - Return shape: `{"score": int, "motivazione": str, "punti_forti": list[str], "gap": list[str]}`

- [ ] **Step 1: Scrivi il test che fallisce**

```python
# tests/test_job_scorer.py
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
```

- [ ] **Step 2: Esegui il test per verificare che fallisca**

```bash
pytest tests/test_job_scorer.py -v
```

Expected: `ModuleNotFoundError: No module named 'job_scorer'`

- [ ] **Step 3: Implementa job_scorer.py**

```python
import anthropic
import json

_SYSTEM_PROMPT = (
    "Sei un career advisor esperto. Valuta il fit tra il CV e l'offerta di lavoro. "
    "Rispondi SOLO con JSON valido nel formato: "
    "{\"score\": <1-10>, \"motivazione\": \"<1-2 righe>\", "
    "\"punti_forti\": [\"<skill>\"], \"gap\": [\"<skill>\"]}"
)

def score_job(cv_text: str, job: dict) -> dict:
    client = anthropic.Anthropic()
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=512,
        system=_SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": (
                f"CV:\n{cv_text}\n\n"
                f"Offerta: {job['titolo']} @ {job['azienda']}\n"
                f"{job.get('descrizione', '')}"
            )
        }]
    )
    return json.loads(response.content[0].text)
```

- [ ] **Step 4: Esegui il test per verificare che passi**

```bash
pytest tests/test_job_scorer.py -v
```

Expected: 2 test PASSED.

- [ ] **Step 5: Commit**

```bash
git add job_scorer.py tests/test_job_scorer.py
git commit -m "feat: add job_scorer module"
```

---

### Task 5: linkedin_scraper.py

**Files:**
- Create: `linkedin_scraper.py`

**Interfaces:**
- Consumes: `CHROME_USER_DATA_DIR` da env (default `./chrome-profile`)
- Produces: `scrape_jobs(search_query: str, max_results: int = 25, include_saved: bool = True) -> list[dict]`
  - Ogni dict: `{"azienda": str, "titolo": str, "sede": str, "url": str, "descrizione": str}`

**Nota:** Questo modulo richiede un browser reale + sessione LinkedIn attiva. I selettori sono isolati nelle costanti in cima al file — aggiornarle lì se LinkedIn cambia il DOM. I test sono manuali (vedi Step 3).

- [ ] **Step 1: Setup profilo Chrome per LinkedIn (una-tantum, manuale)**

Se `./chrome-profile` non ha ancora una sessione LinkedIn:

```bash
python -c "
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context('./chrome-profile', headless=False)
    ctx.new_page().goto('https://www.linkedin.com/login')
    input('Fai login su LinkedIn, poi premi Invio qui per salvare la sessione...')
    ctx.close()
"
```

Dopo il login e Invio, la sessione è salvata in `./chrome-profile`.

- [ ] **Step 2: Implementa linkedin_scraper.py**

```python
import os
from playwright.sync_api import sync_playwright, Page

_BASE_URL = "https://www.linkedin.com"
_SAVED_JOBS_URL = f"{_BASE_URL}/my-items/saved-jobs/"
_SEARCH_URL = f"{_BASE_URL}/jobs/search/"

# Selectors — aggiornare qui se LinkedIn cambia il DOM
_SEL_JOB_CARD = "li.jobs-search-results__list-item"
_SEL_JOB_TITLE_LINK = "a.job-card-list__title--link"
_SEL_COMPANY = ".artdeco-entity-lockup__subtitle"
_SEL_LOCATION = ".artdeco-entity-lockup__caption"
_SEL_DESCRIPTION = ".jobs-description__content"


def scrape_jobs(
    search_query: str,
    max_results: int = 25,
    include_saved: bool = True,
) -> list[dict]:
    user_data_dir = os.environ.get("CHROME_USER_DATA_DIR", "./chrome-profile")
    jobs: list[dict] = []

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False,
            args=["--start-maximized"],
        )
        page = context.new_page()

        if include_saved:
            jobs.extend(_scrape_saved_jobs(page))

        remaining = max_results - len(jobs)
        if remaining > 0:
            jobs.extend(_scrape_search(page, search_query, remaining))

        context.close()

    return jobs[:max_results]


def _scrape_saved_jobs(page: Page) -> list[dict]:
    page.goto(_SAVED_JOBS_URL, wait_until="networkidle")
    return _collect_jobs_from_list(page)


def _scrape_search(page: Page, query: str, limit: int) -> list[dict]:
    page.goto(f"{_SEARCH_URL}?keywords={query}", wait_until="networkidle")
    return _collect_jobs_from_list(page, limit=limit)


def _collect_jobs_from_list(page: Page, limit: int = 50) -> list[dict]:
    jobs = []
    cards = page.locator(_SEL_JOB_CARD).all()
    for card in cards[:limit]:
        try:
            link = card.locator(_SEL_JOB_TITLE_LINK).first
            url = link.get_attribute("href") or ""
            if url and not url.startswith("http"):
                url = f"{_BASE_URL}{url}"
            title = link.inner_text().strip()
            company = card.locator(_SEL_COMPANY).first.inner_text().strip()
            location = card.locator(_SEL_LOCATION).first.inner_text().strip()

            card.click()
            page.wait_for_selector(_SEL_DESCRIPTION, timeout=5000)
            description = page.locator(_SEL_DESCRIPTION).first.inner_text().strip()

            jobs.append({
                "titolo": title,
                "azienda": company,
                "sede": location,
                "url": url,
                "descrizione": description,
            })
        except Exception as e:
            print(f"  [warn] Card saltata — {e}")
    return jobs
```

- [ ] **Step 3: Verifica manuale**

```bash
python -c "
from dotenv import load_dotenv
load_dotenv()
from linkedin_scraper import scrape_jobs
jobs = scrape_jobs('Frontend Developer', max_results=2, include_saved=False)
for j in jobs:
    print(j['titolo'], '@', j['azienda'])
    print(' ', j['sede'])
    print('  desc length:', len(j.get('descrizione', '')))
"
```

Expected: 2 dict stampati con descrizioni non vuote. Se non appaiono risultati, la sessione LinkedIn potrebbe essere scaduta — ripetere lo Step 1.

- [ ] **Step 4: Commit**

```bash
git add linkedin_scraper.py
git commit -m "feat: add linkedin_scraper module"
```

---

### Task 6: main.py — CLI e orchestrazione

**Files:**
- Create: `main.py`

**Interfaces:**
- Consumes: tutti e quattro i moduli + argomenti CLI
- Produces: `applications.json` aggiornato; output terminale conforme allo spec

- [ ] **Step 1: Implementa main.py**

```python
import argparse
from dotenv import load_dotenv
from cv_parser import parse_cv
from linkedin_scraper import scrape_jobs
from job_scorer import score_job
from tracker import load, save, is_duplicate, add_job


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(description="LinkedIn Career Matcher")
    parser.add_argument("--search", required=True, help="Query di ricerca LinkedIn Jobs")
    parser.add_argument("--threshold", type=int, default=7, help="Score minimo (1–10)")
    parser.add_argument("--max-results", type=int, default=25, help="Numero massimo di offerte")
    parser.add_argument("--no-saved", action="store_true", help="Salta le saved jobs")
    args = parser.parse_args()

    print("Leggo il CV…")
    cv_text = parse_cv()

    print("Carico il tracker…")
    data = load()

    print(f"Avvio scraping LinkedIn (query: «{args.search}»)…")
    jobs = scrape_jobs(
        search_query=args.search,
        max_results=args.max_results,
        include_saved=not args.no_saved,
    )
    print(f"Trovate {len(jobs)} offerte. Inizio valutazione…\n")

    added = 0
    for job in jobs:
        if is_duplicate(data, job["azienda"], job["titolo"]):
            print(f"  [dup] {job['titolo']} @ {job['azienda']} — già presente, saltata")
            continue

        result = score_job(cv_text, job)
        score = result["score"]

        print(f"[{score}/10] {job['titolo']} @ {job['azienda']} ({job['sede']})")
        if result["punti_forti"]:
            print(f"  ✓ {', '.join(result['punti_forti'])}")
        if result["gap"]:
            print(f"  ✗ {', '.join(result['gap'])}")

        if score >= args.threshold:
            add_job(data, job, result)
            save(data)
            print("  → Aggiunta a applications.json")
            added += 1
        else:
            print("  → Sotto soglia, saltata")

    print(f"\nCompletato: {added} offerte aggiunte su {len(jobs)} valutate.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Smoke test end-to-end**

```bash
python main.py --search "Frontend Developer" --threshold 7 --max-results 3 --no-saved
```

Expected output pattern:
```
Leggo il CV…
Carico il tracker…
Avvio scraping LinkedIn (query: «Frontend Developer»)…
Trovate 3 offerte. Inizio valutazione…

[8/10] Frontend Developer @ SomeCompany (Remote)
  ✓ React, TypeScript
  ✗ Kafka
  → Aggiunta a applications.json

Completato: 2 offerte aggiunte su 3 valutate.
```

Se il parsing JSON di Claude fallisce, verificare che `ANTHROPIC_API_KEY` sia impostata in `.env`.

- [ ] **Step 3: Commit**

```bash
git add main.py
git commit -m "feat: add main CLI — tool is functional end-to-end"
```

---

### Task 7: Aggiorna HISTORY.md a fine sessione

Dopo aver completato l'implementazione, aggiornare `HISTORY.md` per registrare lo stato corrente.

- [ ] **Step 1: Aggiorna HISTORY.md**

Aggiungi questo blocco dopo Session 1:

```markdown
## Session 2 — <data-odierna>
**Status a fine sessione:** Tool completamente implementato e funzionante
**Completato:**
- Task 1: Scaffolding (requirements.txt, .env.example, tests/)
- Task 2: cv_parser.py — estrazione testo da PDF
- Task 3: tracker.py — lettura/scrittura applications.json
- Task 4: job_scorer.py — scoring con Claude API
- Task 5: linkedin_scraper.py — automazione browser Playwright
- Task 6: main.py — CLI e orchestrazione end-to-end
**Limitazioni note:**
- I selettori LinkedIn possono rompersi se LinkedIn aggiorna il DOM (aggiornare le costanti in linkedin_scraper.py)
- headless=False richiede display fisico (no server/CI)
- Dedup per azienda+titolo: stessa offerta con titolo diverso viene trattata come nuova
**La prossima sessione dovrebbe iniziare con:**
- Test end-to-end con sessione LinkedIn reale
- Valutare --dry-run flag (mostra risultati senza scrivere su JSON)
- Valutare cache del testo CV per evitare ri-parsing ad ogni run
```

- [ ] **Step 2: Commit**

```bash
git add HISTORY.md
git commit -m "docs: update development history — v1 complete"
```
