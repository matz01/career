import os
from urllib.parse import quote_plus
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
    """Scrape LinkedIn job listings.

    Args:
        search_query: Keywords to search for on LinkedIn Jobs.
        max_results: Maximum number of job dicts to return.
        include_saved: If True, first collect saved jobs from the user's profile.

    Returns:
        List of dicts with keys: azienda, titolo, sede, url, descrizione.

    Notes:
        Requires a persisted Chrome profile with an active LinkedIn session.
        Set the CHROME_USER_DATA_DIR env var to point to that profile directory
        (defaults to ./chrome-profile).

        One-time setup to create/login the profile:
            python -c "
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                ctx = p.chromium.launch_persistent_context('./chrome-profile', headless=False)
                ctx.new_page().goto('https://www.linkedin.com/login')
                input('Log in on LinkedIn then press Enter to save the session...')
                ctx.close()
            "
    """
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
            jobs.extend(_scrape_saved_jobs(page, max_results))

        remaining = max_results - len(jobs)
        if remaining > 0:
            jobs.extend(_scrape_search(page, search_query, remaining))

        context.close()

    return jobs[:max_results]


def _scrape_saved_jobs(page: Page, limit: int = 50) -> list[dict]:
    """Navigate to the saved-jobs page and collect all job cards."""
    page.goto(_SAVED_JOBS_URL, wait_until="networkidle")
    return _collect_jobs_from_list(page, limit=limit)


def _scrape_search(page: Page, query: str, limit: int) -> list[dict]:
    """Navigate to the jobs-search page and collect up to *limit* job cards."""
    page.goto(f"{_SEARCH_URL}?keywords={quote_plus(query)}", wait_until="networkidle")
    return _collect_jobs_from_list(page, limit=limit)


def _collect_jobs_from_list(page: Page, limit: int = 50) -> list[dict]:
    """Iterate job cards visible on the current page and extract job details.

    For each card:
    - Reads title, company, and location from the card element.
    - Clicks the card to reveal the detail panel, then reads the description.
    - Skips cards that raise any exception (stale element, timeout, etc.)
      and logs a warning.
    """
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
