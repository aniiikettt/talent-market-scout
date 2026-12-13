
from unittest.mock import Mock, patch

from src.talent_scout.jobs_api import search_jobs


def test_search_jobs_retries_after_503():
    success_response = Mock()
    success_response.status_code = 200
    success_response.headers = {}
    success_response.json.return_value = {
        "count": 1,
        "results": [
            {
                "id": "123",
                "title": "Data Analyst",
                "company": {"display_name": "Test Company"},
                "location": {"display_name": "Bangalore"},
                "description": "SQL and Python",
                "created": "2026-12-01",
                "redirect_url": "https://example.com/job",
                "salary_min": 800000,
                "salary_max": 1000000,
                "salary_is_predicted": "0",
                "category": {"label": "IT Jobs"},
            }
        ],
    }

    temporary_error = Mock()
    temporary_error.status_code = 503
    temporary_error.headers = {}

    with patch(
        "src.talent_scout.jobs_api.requests.get",
        side_effect=[temporary_error, success_response],
    ) as mock_get, patch(
        "src.talent_scout.jobs_api.time.sleep"
    ):
        result = search_jobs.invoke(
            {
                "query": "Data Analyst",
                "location": "Bangalore",
                "country": "in",
                "page": 1,
                "results_per_page": 5,
            }
        )

    assert result["success"] is True
    assert result["results_returned"] == 1
    assert result["results"][0]["title"] == "Data Analyst"
    assert mock_get.call_count == 2
