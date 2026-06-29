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

---

## Session 2 — 2026-06-29
**Status a fine sessione:** Tool completamente implementato e funzionante
**Completato:**
- Task 1: Scaffolding (requirements.txt, .env.example, tests/)
- Task 2: cv_parser.py — estrazione testo da PDF (pdfplumber, 2 test)
- Task 3: tracker.py — lettura/scrittura applications.json, dedup, ricalcolo sommario (5 test)
- Task 4: job_scorer.py — scoring con Claude API (claude-haiku-4-5-20251001, 2 test)
- Task 5: linkedin_scraper.py — automazione browser Playwright (fix: forwarding max_results, URL encoding)
- Task 6: main.py — CLI e orchestrazione end-to-end (argparse, input validation, ANTHROPIC_API_KEY preflight)
**Test suite:** 9 test totali, tutti passanti
**Limitazioni note:**
- I selettori LinkedIn possono rompersi se LinkedIn aggiorna il DOM (aggiornare le costanti in linkedin_scraper.py)
- headless=False richiede display fisico (no server/CI)
- Dedup per azienda+titolo: stessa offerta con titolo diverso viene trattata come nuova
**La prossima sessione dovrebbe iniziare con:**
- Test end-to-end con sessione LinkedIn reale
- Valutare --dry-run flag (mostra risultati senza scrivere su JSON)
- Valutare cache del testo CV per evitare ri-parsing ad ogni run
