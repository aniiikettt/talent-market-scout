
import os
import time
from typing import Any

import requests
from dotenv import load_dotenv
from langchain.tools import tool

load_dotenv(override=True)

ADZUNA_BASE_URL = "https://api.adzuna.com/v1/api"

MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 2


@tool
def search_jobs(
    query: str,
    location: str,
    country: str = "in",
    page: int = 1,
    results_per_page: int = 20,
) -> dict[str, Any]:
    """Search real job postings using the Adzuna Jobs API.

    Args:
        query: Job title or keywords, e.g. Data Analyst.
        location: Target location, e.g. Bangalore.
        country: Adzuna country code, e.g. in, gb, or us.
        page: Result page number, starting at 1.
        results_per_page: Number of results to request, from 1 to 50.
    """
    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")

    if not app_id or not app_key:
        return {
            "success": False,
            "error": "Missing Adzuna credentials. Check your local .env file.",
            "results": [],
        }

    if not query.strip() or not location.strip():
        return {
            "success": False,
            "error": "Both query and location are required.",
            "results": [],
        }

    if page < 1 or not 1 <= results_per_page <= 50:
        return {
            "success": False,
            "error": "Page must be positive and results_per_page must be 1-50.",
            "results": [],
        }

    url = (
        f"{ADZUNA_BASE_URL}/jobs/"
        f"{country.lower()}/search/{page}"
    )

    params = {
        "app_id": app_id,
        "app_key": app_key,
        "what": query.strip(),
        "where": location.strip(),
        "results_per_page": results_per_page,
        "content-type": "application/json",
    }

    payload = None
    last_error = "Adzuna request failed."

    for attempt in range(MAX_RETRIES + 1):
        try:
            response = requests.get(
                url,
                params=params,
                timeout=20,
            )

            # Retry temporary server errors and rate limits.
            if response.status_code == 429 or response.status_code >= 500:
                last_error = (
                    f"Adzuna returned HTTP {response.status_code}."
                )

                if attempt < MAX_RETRIES:
                    retry_after = response.headers.get("Retry-After")

                    try:
                        delay = min(
                            max(float(retry_after), 0),
                            30,
                        ) if retry_after else (
                            RETRY_DELAY_SECONDS * (2 ** attempt)
                        )
                    except ValueError:
                        delay = RETRY_DELAY_SECONDS * (2 ** attempt)

                    time.sleep(delay)
                    continue

                return {
                    "success": False,
                    "error": last_error,
                    "results": [],
                }

            response.raise_for_status()
            payload = response.json()
            break

        except requests.Timeout:
            last_error = "Adzuna request timed out."

        except requests.HTTPError as exc:
            status_code = (
                exc.response.status_code
                if exc.response is not None
                else None
            )
            return {
                "success": False,
                "error": f"Adzuna returned HTTP {status_code}.",
                "results": [],
            }

        except requests.RequestException:
            last_error = "Adzuna request failed."

        except ValueError:
            return {
                "success": False,
                "error": "Adzuna returned invalid JSON.",
                "results": [],
            }

        if attempt < MAX_RETRIES:
            time.sleep(RETRY_DELAY_SECONDS * (2 ** attempt))

    if payload is None:
        return {
            "success": False,
            "error": last_error,
            "results": [],
        }

    jobs = []

    for job in payload.get("results", []):
        company = job.get("company") or {}
        job_location = job.get("location") or {}

        jobs.append(
            {
                "id": str(job.get("id", "")),
                "title": job.get("title", ""),
                "company": company.get("display_name", ""),
                "location": job_location.get("display_name", ""),
                "description": job.get("description", ""),
                "created": job.get("created"),
                "url": job.get("redirect_url", ""),
                "salary_min": job.get("salary_min"),
"salary_max": job.get("salary_max"),
"salary_currency": (
    job.get("salary_currency") or job.get("currency")
),
"salary_period": (
    job.get("salary_period") or job.get("pay_period")
),
                
                "salary_is_predicted": job.get(
                    "salary_is_predicted"
                ),
                "category": (
                    (job.get("category") or {}).get("label", "")
                ),
            }
        )

    return {
        "success": True,
        "query": query,
        "location": location,
        "country": country.lower(),
        "total_matches": payload.get("count", len(jobs)),
        "results_returned": len(jobs),
        "results": jobs,
    }
