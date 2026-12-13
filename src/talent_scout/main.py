import json
import uuid
from pathlib import Path

from langgraph.types import Command

from src.talent_scout.graph import graph


def to_plain_dict(brief):
    """Convert a structured brief into a JSON-compatible dictionary."""
    if hasattr(brief, "model_dump"):
        return brief.model_dump(mode="json")
    return brief if isinstance(brief, dict) else {}


def record_clarification(brief, result):
    """Add the actual human-in-the-loop questions and answers to run notes."""
    if not brief:
        return brief

    questions = result.get("clarification_questions", []) or []
    answers = result.get("clarification_answers", {}) or {}
    if not questions:
        return brief

    recorded_answers = {}
    if isinstance(answers, dict):
        query_answer = answers.get("query")
        location_answer = answers.get("location")

        if query_answer:
            recorded_answers[
                "Which specific job title or role should I research?"
            ] = str(query_answer)
        if location_answer:
            recorded_answers[
                "Which city or location should I search in?"
            ] = str(location_answer)

    # MarketBrief and RunNotes are Pydantic models in the normal workflow.
    if hasattr(brief, "run_notes"):
        brief.run_notes.questions_asked = list(questions)
        brief.run_notes.answers_received = recorded_answers
        return brief

    # Also support a dictionary-shaped brief for tests or alternate callers.
    if isinstance(brief, dict):
        notes = brief.setdefault("run_notes", {})
        notes["questions_asked"] = list(questions)
        notes["answers_received"] = recorded_answers

    return brief


def render_markdown(brief):
    """Render a market brief as a readable Markdown report."""
    data = to_plain_dict(brief)

    lines = [
        "# Talent Market Scout — Market Brief",
        "",
        "## Executive Summary",
        "",
        data.get("summary", "No summary available."),
        "",
        "## Market Insights",
        "",
    ]

    insights = data.get("insights", [])
    if insights:
        for item in insights:
            lines.extend(
                [
                    f"### {item.get('finding', 'Insight')}",
                    f"- **Confidence:** {item.get('confidence', 'Unknown')}",
                    f"- **Supporting postings:** {item.get('supporting_postings', 0)}",
                    "",
                ]
            )
    else:
        lines.extend(["No insights available.", ""])

    stats = data.get("salary_statistics", {})
    lines.extend(
        [
            "## Salary Statistics",
            "",
            f"- **Currency:** {stats.get('currency', 'Unspecified')}",
            f"- **Pay period:** {stats.get('pay_period', 'unspecified')}",
            f"- **Median:** {stats.get('median') if stats.get('median') is not None else 'Unavailable'}",
            f"- **25th percentile:** {stats.get('percentile_25') if stats.get('percentile_25') is not None else 'Unavailable'}",
            f"- **75th percentile:** {stats.get('percentile_75') if stats.get('percentile_75') is not None else 'Unavailable'}",
            f"- **Salary disclosed:** {stats.get('disclosed_postings', 0)} / {stats.get('total_postings', 0)} postings",
            f"- **Disclosure rate:** {stats.get('disclosure_rate_percent', 0)}%",
            "",
            "## In-Demand Skills",
            "",
            "| Skill | Postings mentioning skill |",
            "|---|---:|",
        ]
    )

    for skill in data.get("skill_demand", []):
        lines.append(
            f"| {skill.get('skill', 'Unknown')} | {skill.get('posting_count', 0)} |"
        )

    recommendations = data.get("recommendations", {})
    lines.extend(
        [
            "",
            "## Recommendations",
            "",
            f"- **Suggested job title:** {recommendations.get('suggested_job_title', 'Unavailable')}",
            f"- **Salary range:** {recommendations.get('salary_min') if recommendations.get('salary_min') is not None else 'Unavailable'} – {recommendations.get('salary_max') if recommendations.get('salary_max') is not None else 'Unavailable'}",
            f"- **Currency:** {recommendations.get('currency', 'Unspecified')}",
            f"- **Pay period:** {recommendations.get('pay_period', 'unspecified')}",
            f"- **Priority skills:** {', '.join(recommendations.get('top_skills', [])) or 'Unavailable'}",
            "",
            "## Hiring Outlook",
            "",
        ]
    )

    outlook = data.get("hiring_outlook", {})
    lines.extend(
        [
            f"**Assessment:** {outlook.get('outlook', 'Unavailable')}",
            "",
            outlook.get("explanation", "No explanation available."),
            "",
            "## Run Notes",
            "",
        ]
    )

    notes = data.get("run_notes", {})
    lines.append(f"- **Postings analyzed:** {notes.get('postings_analyzed', 0)}")

    for question in notes.get("questions_asked", []):
        lines.append(f"- **Question asked:** {question}")

    for key, value in notes.get("answers_received", {}).items():
        lines.append(f"- **Answer — {key}:** {value}")

    for assumption in notes.get("assumptions", []):
        lines.append(f"- **Assumption:** {assumption}")

    lines.append("")
    return "\n".join(lines)


def save_reports(brief):
    """Save the final market brief in JSON and Markdown formats."""
    data = to_plain_dict(brief)

    project_root = Path(__file__).resolve().parents[2]
    output_dir = project_root / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)

    json_path = output_dir / "market_brief.json"
    markdown_path = output_dir / "market_brief.md"

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)

    markdown_path.write_text(render_markdown(data), encoding="utf-8")
    return json_path, markdown_path


def run_agent(user_request: dict) -> None:
    """Run the Talent Market Scout workflow with resumable clarification."""
    initial_state = {
        "messages": [],
        "request": user_request,
        "clarification_questions": [],
        "clarification_answers": {},
        "search_plan": {},
        "postings": [],
        "retry_count": 0,
        "analysis_results": {},
        "market_brief": {},
        "run_notes": {},
        "errors": [],
    }

    # Reuse the same thread ID when resuming the interrupted graph.
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    print("\nStarting Talent Market Scout Agent...")

    try:
        result = graph.invoke(initial_state, config=config)

        while "__interrupt__" in result:
            questions = []
            for item in result["__interrupt__"]:
                value = getattr(item, "value", {})
                if isinstance(value, dict):
                    questions.extend(value.get("questions", []))

            if not questions:
                print("\nThe agent paused but did not provide clarification questions.")
                return

            print("\nPlease clarify your request:")
            answers = {}
            for question in questions:
                print(f"- {question}")
                question_lower = question.lower()

                if "job title" in question_lower or "role" in question_lower:
                    answer = input("Job title or keywords: ").strip()
                    if answer:
                        answers["query"] = answer
                elif "location" in question_lower or "city" in question_lower:
                    answer = input("Target location: ").strip()
                    if answer:
                        answers["location"] = answer

            if not answers:
                print("\nNo clarification answers provided. Ending this run.")
                return

            result = graph.invoke(Command(resume=answers), config=config)

    except Exception as exc:
        print(f"\nAgent execution failed: {exc}")
        return

    errors = result.get("errors", [])
    if errors:
        print("\nThe workflow encountered an error:")
        for error in errors:
            print(f"- {error}")
        return

    print("\nJob Search Summary")
    print("------------------")
    print("Search plan:", result.get("search_plan", {}))

    postings = result.get("postings", [])
    print("Postings retrieved:", len(postings))
    print("\nRetrieved Job Postings (Source Data)")
    print("-----------------------------------")

    for index, posting in enumerate(postings, start=1):
        print(f"\nPosting {index}")
        print(json.dumps(posting, indent=2, ensure_ascii=False))

    brief = result.get("market_brief", {})
    if brief:
        brief = record_clarification(brief, result)
        json_path, markdown_path = save_reports(brief)

        print("\nReports saved successfully:")
        print(f"JSON: {json_path}")
        print(f"Markdown: {markdown_path}")
        print("\nMarket Brief (JSON)")
        print("-------------------")
        print(json.dumps(to_plain_dict(brief), indent=2, ensure_ascii=False))
    else:
        print("\nNo market brief was generated.")


def get_user_request() -> dict:
    """Collect job-search criteria interactively."""
    print("\n=== Talent Market Scout ===")

    query = input("Job title or keywords [Data Analyst]: ").strip()
    location = input("Target location [Bangalore]: ").strip()
    country = input("Country code [in]: ").strip()
    results_input = input("Number of postings (1-50) [5]: ").strip()

    query = query or "Data Analyst"
    location = location or "Bangalore"
    country = (country or "in").lower()

    try:
        results_per_page = int(results_input) if results_input else 5
    except ValueError:
        print("Invalid number. Using the default of 5 postings.")
        results_per_page = 5

    if not 1 <= results_per_page <= 50:
        print("Number must be between 1 and 50. Using 5 postings.")
        results_per_page = 5

    return {
        "query": query,
        "location": location,
        "country": country,
        "results_per_page": results_per_page,
    }


if __name__ == "__main__":
    run_agent(get_user_request())
