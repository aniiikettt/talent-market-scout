
from src.talent_scout.graph import (
    MAX_BROADEN_RETRIES,
    broaden_search,
    route_after_search,
)


def make_state(
    postings=None,
    retry_count=0,
    last_search_success=True,
    results_per_page=5,
):
    return {
        "postings": postings or [],
        "retry_count": retry_count,
        "search_plan": {
            "query": "Data Engineer",
            "original_query": "Data Engineer",
            "location": "Bangalore",
            "country": "in",
            "results_per_page": results_per_page,
            "page": 1,
        },
        "analysis_results": {
            "last_search_success": last_search_success,
        },
        "run_notes": {},
        "errors": [],
    }


def test_broadens_search_when_postings_are_insufficient():
    state = make_state(postings=[{"id": "1"}])

    assert route_after_search(state) == "broaden_search"


def test_analyzes_when_enough_postings_are_available():
    postings = [{"id": str(i)} for i in range(5)]
    state = make_state(postings=postings)

    assert route_after_search(state) == "analyze_market"


def test_does_not_exceed_broadening_retry_limit():
    state = make_state(postings=[], retry_count=MAX_BROADEN_RETRIES)

    assert route_after_search(state) == "__end__"


def test_analyzes_small_sample_after_retries_are_exhausted():
    state = make_state(
        postings=[{"id": "1"}, {"id": "2"}],
        retry_count=MAX_BROADEN_RETRIES,
    )

    assert route_after_search(state) == "analyze_market"


def test_stops_when_api_search_fails():
    state = make_state(
        postings=[],
        last_search_success=False,
    )

    assert route_after_search(state) == "__end__"


def test_broadening_updates_query_and_retry_count():
    state = make_state(postings=[{"id": "1"}])

    result = broaden_search(state)

    assert result["retry_count"] == 1
    assert result["search_plan"]["query"] != "Data Engineer"
    assert result["search_plan"]["original_query"] == "Data Engineer"
    assert len(result["run_notes"]["search_broadening"]) == 1


def test_broadening_records_each_attempt():
    state = make_state(postings=[{"id": "1"}])
    first = broaden_search(state)

    next_state = {
        **state,
        "search_plan": first["search_plan"],
        "retry_count": first["retry_count"],
        "run_notes": first["run_notes"],
    }

    second = broaden_search(next_state)

    assert second["retry_count"] == 2
    assert len(second["run_notes"]["search_broadening"]) == 2
