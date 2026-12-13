
from typing import Literal

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from src.talent_scout.analysis import analyze_postings
from src.talent_scout.jobs_api import search_jobs
from src.talent_scout.state import ScoutState
from src.talent_scout.tool_agent import search_model

MAX_BROADEN_RETRIES = 2
MIN_POSTINGS_FOR_ANALYSIS = 5


def clarify_request(state: ScoutState) -> dict:
    request = state.get("request") or {}
    questions = []

    query = str(request.get("query", "")).strip()
    location = str(request.get("location", "")).strip()

    vague_queries = {
        "something in technology",
        "technology",
        "tech",
        "anything",
        "any job",
        "any role",
    }

    vague_locations = {
        "anywhere",
        "any place",
        "any location",
        "all locations",
    }

    if not query or query.lower() in vague_queries:
        questions.append("Which specific job title or role should I research?")

    if not location or location.lower() in vague_locations:
        questions.append("Which city or location should I search in?")

    if not questions:
        return {
            "clarification_questions": [],
            "clarification_answers": {},
        }

    answers = interrupt({
        "type": "clarification",
        "questions": questions,
    })

    updated_request = {**request}

    if isinstance(answers, dict):
         if "query" in answers:
            answer_query = str(answers["query"]).strip()
            if answer_query and answer_query.lower() not in vague_queries:
                updated_request["query"] = answer_query
            else:
                updated_request["query"] = ""

            if "location" in answers:
                answer_location = str(answers["location"]).strip()
            if answer_location and answer_location.lower() not in vague_locations:
                updated_request["location"] = answer_location
            else:
                updated_request["location"] = ""

    return {
        "request": updated_request,
        "clarification_questions": questions,
        "clarification_answers": answers if isinstance(answers, dict) else {},
    }


def route_after_clarification(
    state: ScoutState,
) -> Literal["plan_search", "clarify_request"]:
    request = state.get("request") or {}

    query = str(request.get("query", "")).strip().lower()
    location = str(request.get("location", "")).strip().lower()

    vague_queries = {
        "",
        "something in technology",
        "technology",
        "tech",
        "anything",
        "any job",
        "any role",
    }

    vague_locations = {
        "",
        "anywhere",
        "any place",
        "any location",
        "all locations",
    }

    if query in vague_queries or location in vague_locations:
        return "clarify_request"

    return "plan_search"


def plan_search(state: ScoutState) -> dict:
    request = state["request"]

    plan = {
        "query": request["query"].strip(),
        "original_query": request["query"].strip(),
        "location": request["location"].strip(),
        "country": str(request.get("country", "in")).lower(),
        "results_per_page": min(
            max(int(request.get("results_per_page", 10)), 1),
            50,
        ),
        "page": 1,
    }

    return {
        "search_plan": plan,
        "retry_count": 0,
        "errors": [],
    }


def retrieve_postings(state: ScoutState) -> dict:
    plan = state["search_plan"]

    
def retrieve_postings(state: ScoutState) -> dict:
    plan = state["search_plan"]

    try:
        # Ask Gemini to select and call the bound search tool.
        response = search_model.invoke([
            (
                "system",
                "You are a job-search assistant. Call the search_jobs "
                "tool exactly once using the supplied search plan. "
                "Preserve the query, location, country, page, and "
                "results_per_page exactly as supplied. Do not invent "
                "or modify search criteria."
            ),
            (
                "human",
                f"Search plan: {plan}"
            ),
        ])

        tool_calls = getattr(response, "tool_calls", [])

        if not tool_calls:
            raise RuntimeError(
                "Gemini did not request the search_jobs tool."
            )

        tool_call = next(
            (
                call for call in tool_calls
                if call.get("name") == "search_jobs"
            ),
            None,
        )

        if tool_call is None:
            raise RuntimeError(
                "Gemini requested an unexpected tool."
            )

        args = tool_call.get("args", {})

        # Validate the model-generated arguments against the plan.
        if (
            args.get("query") != plan["query"]
            or args.get("location") != plan["location"]
            or str(args.get("country", "in")).lower()
            != str(plan.get("country", "in")).lower()
        ):
            raise RuntimeError(
                "Gemini returned search arguments that do not "
                "match the approved search plan."
            )

        results_per_page = int(
            args.get("results_per_page", plan["results_per_page"])
        )
        page = int(args.get("page", plan.get("page", 1)))

        if not 1 <= results_per_page <= 50 or page < 1:
            raise RuntimeError(
                "Gemini returned invalid pagination arguments."
            )

        # Execute the tool call selected by Gemini.
        result = search_jobs.invoke({
            "query": args["query"],
            "location": args["location"],
            "country": str(args.get("country", "in")).lower(),
            "page": page,
            "results_per_page": results_per_page,
        })

    except Exception as exc:
        error = f"Model-assisted job search failed: {exc}"
        return {
            "postings": state.get("postings", []),
            "errors": [*state.get("errors", []), error],
            "analysis_results": {
                **state.get("analysis_results", {}),
                "last_search_success": False,
            },
        }

    if not result.get("success"):
        error = result.get("error", "Job search failed.")
        return {
            "postings": state.get("postings", []),
            "errors": [*state.get("errors", []), error],
            "analysis_results": {
                **state.get("analysis_results", {}),
                "last_search_success": False,
            },
        }

    postings = result.get("results", [])

    # Keep unique postings when broadening the query.
    existing = state.get("postings", [])
    seen_ids = {
        str(posting.get("id"))
        for posting in existing
        if posting.get("id")
    }

    combined = list(existing)

    for posting in postings:
        posting_id = str(posting.get("id", ""))

        if posting_id and posting_id in seen_ids:
            continue

        combined.append(posting)

        if posting_id:
            seen_ids.add(posting_id)

    return {
        "postings": combined,
        "errors": state.get("errors", []),
        "analysis_results": {
            **state.get("analysis_results", {}),
            "total_matches": result.get("total_matches", 0),
            "results_returned": len(combined),
            "last_search_success": True,
        },
    }


    # Keep unique postings when broadening the query.
    existing = state.get("postings", [])
    seen_ids = {
        str(posting.get("id"))
        for posting in existing
        if posting.get("id")
    }

    combined = list(existing)

    for posting in postings:
        posting_id = str(posting.get("id", ""))

        if posting_id and posting_id in seen_ids:
            continue

        combined.append(posting)

        if posting_id:
            seen_ids.add(posting_id)

    return {
        "postings": combined,
        "errors": state.get("errors", []),
        "analysis_results": {
            **state.get("analysis_results", {}),
            "total_matches": result.get("total_matches", 0),
            "results_returned": len(combined),
            "last_search_success": True,
        },
    }


def route_after_search(
    state: ScoutState,
) -> Literal["analyze_market", "broaden_search", "__end__"]:
    postings = state.get("postings", [])
    plan = state.get("search_plan", {})
    retry_count = state.get("retry_count", 0)
    last_search_success = state.get("analysis_results", {}).get(
        "last_search_success", False
    )

    # Do not broaden after an API failure.
    if not last_search_success:
        return END

    # Five postings, or the requested number if lower, is the
    # minimum evidence threshold for analysis.
    target = min(
        MIN_POSTINGS_FOR_ANALYSIS,
        int(plan.get("results_per_page", MIN_POSTINGS_FOR_ANALYSIS)),
    )

    if len(postings) >= target:
        return "analyze_market"

    if retry_count < MAX_BROADEN_RETRIES:
        return "broaden_search"

    # Analyze a small available sample rather than discarding it.
    if postings:
        return "analyze_market"

    return END


def broaden_search(state: ScoutState) -> dict:
    plan = dict(state["search_plan"])
    retry_count = state.get("retry_count", 0) + 1
    original_query = str(plan.get("original_query", plan["query"])).strip()

    # Use a different query on each retry. For longer queries, remove
    # the last term to make the search less restrictive. For short
    # queries, add a generic jobs keyword.
    terms = original_query.split()

    if len(terms) > 2:
        broadened_query = " ".join(terms[:-1])
    else:
        broadened_query = f"{original_query} jobs"

    # Avoid repeating a query if the original was already broad.
    if broadened_query.lower() == str(plan["query"]).lower():
        broadened_query = f"{original_query} opportunities"

    plan["query"] = broadened_query

    notes = list(state.get("run_notes", {}).get("search_broadening", []))
    notes.append({
        "retry": retry_count,
        "query": broadened_query,
        "reason": "The previous search returned fewer postings than the minimum evidence threshold.",
    })

    return {
        "search_plan": plan,
        "retry_count": retry_count,
        "run_notes": {
            **state.get("run_notes", {}),
            "search_broadening": notes,
        },
    }


def analyze_market(state: ScoutState) -> dict:
    brief = analyze_postings(state["postings"])

    existing_notes = state.get("run_notes", {})

    return {
        "market_brief": brief.model_dump(),
        "run_notes": {
            **brief.run_notes.model_dump(),
            "search_broadening": existing_notes.get(
                "search_broadening", []
            ),
        },
    }


def build_graph():
    workflow = StateGraph(ScoutState)

    workflow.add_node("clarify_request", clarify_request)
    workflow.add_node("plan_search", plan_search)
    workflow.add_node("retrieve_postings", retrieve_postings)
    workflow.add_node("broaden_search", broaden_search)
    workflow.add_node("analyze_market", analyze_market)

    workflow.add_edge(START, "clarify_request")

    workflow.add_conditional_edges(
        "clarify_request",
        route_after_clarification,
        {
            "plan_search": "plan_search",
             "clarify_request": "clarify_request",
        },
    )

    workflow.add_edge("plan_search", "retrieve_postings")

    workflow.add_conditional_edges(
        "retrieve_postings",
        route_after_search,
        {
            "analyze_market": "analyze_market",
            "broaden_search": "broaden_search",
            END: END,
        },
    )

    workflow.add_edge("broaden_search", "retrieve_postings")
    workflow.add_edge("analyze_market", END)

    return workflow.compile(checkpointer=MemorySaver())


graph = build_graph()
