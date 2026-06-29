# LinkedIn Career Matcher — Design Spec

**Date:** 2026-06-29  
**Status:** Approved

## Overview

A Python + Playwright tool that scrapes LinkedIn job listings (from search and saved jobs), scores each one against the user's CV using Claude API, and updates `applications.json` with relevant matches for manual review.

## Project Structure

```
linkedin-career/
├── CV_Matteo_Villa_EN.pdf   # CV sorgente (input, non modificato)
├── applications.json         # tracker candidature (input/output)
├── main.py                   # CLI entry point
├── linkedin_scraper.py       # Playwright → lista offerte
├── cv_parser.py              # PDF → testo strutturato
├── job_scorer.py             # Claude API → score + reasoning
├── tracker.py                # legge/scrive applications.json
├── requirements.txt
└── .env                      # ANTHROPIC_API_KEY
```

## CLI

```bash
python main.py --search "Frontend Developer" --threshold 7
```

| Argomento | Default | Descrizione |
|-----------|---------|-------------|
| `--search` | obbligatorio | Query di ricerca LinkedIn Jobs |
| `--threshold` | `7` | Score minimo (1–10) per salvare l'offerta |
| `--max-results` | `25` | Numero massimo di offerte da cercare |
| `--no-saved` | flag | Se presente, salta le saved jobs (default: incluse) |

## Data Flow

1. `main.py` parsa gli argomenti CLI e orchestra i moduli.
2. `cv_parser.py` legge `CV_Matteo_Villa_EN.pdf` con `pdfplumber` → testo grezzo del CV (eseguito una volta).
3. `linkedin_scraper.py` apre Chrome con il profilo persistente esistente (già loggato), raccoglie offerte da:
   - `linkedin.com/my-items/saved-jobs/` (saved jobs)
   - `linkedin.com/jobs/search/?keywords=<query>` (ricerca)
   - Per ogni offerta clicca sul dettaglio per estrarre la descrizione completa.
4. Deduplicazione: salta offerte già presenti in `applications.json` (match su `azienda` + `titolo`).
5. Per ogni nuova offerta → `job_scorer.py` chiama Claude API → score + motivazione.
6. Offerte ≥ threshold → `tracker.py` le aggiunge a `applications.json` come `"Da valutare"`.

## Moduli

### `linkedin_scraper.py`

Usa `playwright.chromium.launch_persistent_context` con:
- `user_data_dir` = profilo Chrome esistente dell'utente (già loggato a LinkedIn)
- `headless=False` — necessario per evitare il rilevamento bot di LinkedIn

Restituisce una lista di dict:
```python
{
    "azienda": str,
    "titolo": str,
    "sede": str,
    "url": str,
    "descrizione": str,  # testo completo dell'offerta
}
```

### `cv_parser.py`

Usa `pdfplumber` per estrarre il testo dal PDF. Restituisce una stringa. Nessuna strutturazione: il testo grezzo è sufficiente come contesto per Claude.

### `job_scorer.py`

Chiama `claude-haiku-4-5` (veloce, economico per valutazioni in batch).

Prompt schema:
```
System: Sei un career advisor esperto. Valuta il fit tra il CV e l'offerta di lavoro.
        Rispondi SOLO con JSON valido.
User:   CV: <testo cv>
        Offerta: <titolo> @ <azienda> - <descrizione>
```

Output JSON atteso:
```json
{
  "score": 8,
  "motivazione": "Forte match su React e TypeScript. Gap su Kafka.",
  "punti_forti": ["React", "TypeScript", "esperienza fintech"],
  "gap": ["Kafka"]
}
```

`motivazione` (1-2 righe) → campo `note` in `applications.json`.  
`punti_forti` e `gap` → solo output terminale, non salvati nel JSON.

### `tracker.py`

Legge e scrive `applications.json`. Ricalcola il `summary` ad ogni scrittura contando gli stati.

Schema entry aggiunta:
```json
{
  "azienda": "Revolut",
  "titolo": "Frontend Developer",
  "sede": "Remote",
  "stato": "Da valutare",
  "data_candidatura": "2026-06-29",
  "note": "Score 8/10 — forte match su React/TypeScript, gap su Kafka",
  "priorita": "alta",
  "url": "https://linkedin.com/jobs/view/...",
  "score": 8
}
```

Priorità assegnata automaticamente:
- `score ≥ 8` → `"alta"`
- `score 6–7` → `"media"`
- `score < threshold` → non salvata

## Output Terminale

Per ogni offerta valutata:
```
[8/10] Frontend Developer @ Revolut (Remote)
  ✓ React, TypeScript, esperienza fintech
  ✗ Kafka
  → Aggiunta a applications.json

[5/10] Data Engineer @ Acme (Milan)
  → Sotto soglia, saltata
```

## Dipendenze

```
playwright
pdfplumber
anthropic
python-dotenv
```

## Configurazione

`ANTHROPIC_API_KEY` in `.env` (non committato).

## Limitazioni Note

- LinkedIn può aggiornare il DOM e rompere i selettori — i selettori Playwright sono isolati in `linkedin_scraper.py` per facilitare la manutenzione.
- `headless=False` richiede un display (non funziona su server senza GUI).
- La deduplicazione usa `azienda` + `titolo` come chiave primaria. Se due offerte hanno stessa azienda e stesso titolo ma URL diversi, vengono trattate come duplicati (la seconda viene saltata). Caso raro nella pratica.
