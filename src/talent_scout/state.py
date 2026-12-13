
from typing import Any
from typing_extensions import TypedDict
from langgraph.graph import MessagesState


class ScoutState(MessagesState):
    """Shared state maintained throughout the Talent Market Scout workflow."""

    request: dict[str, Any]
    clarification_questions: list[str]
    clarification_answers: dict[str, str]
    search_plan: dict[str, Any]
    postings: list[dict[str, Any]]
    retry_count: int
    analysis_results: dict[str, Any]
    market_brief: dict[str, Any]
    run_notes: dict[str, Any]
    errors: list[str]
