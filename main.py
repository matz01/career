import argparse
import os
import sys
from dotenv import load_dotenv
from cv_parser import parse_cv
from linkedin_scraper import scrape_jobs
from job_scorer import score_job
from tracker import load, save, is_duplicate, add_job


def main() -> None:
    load_dotenv()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Errore: ANTHROPIC_API_KEY non impostata. Aggiungila al file .env", file=sys.stderr)
        sys.exit(1)

    parser = argparse.ArgumentParser(description="LinkedIn Career Matcher")
    parser.add_argument("--search", required=True, help="Query di ricerca LinkedIn Jobs")
    parser.add_argument("--threshold", type=int, default=7, help="Score minimo (1–10)")
    parser.add_argument("--max-results", type=int, default=25, help="Numero massimo di offerte")
    parser.add_argument("--no-saved", action="store_true", help="Salta le saved jobs")
    args = parser.parse_args()

    if not 1 <= args.threshold <= 10:
        parser.error("--threshold deve essere tra 1 e 10")
    if args.max_results < 1:
        parser.error("--max-results deve essere un intero positivo")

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
