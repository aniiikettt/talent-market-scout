
import json
import os
import re

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from src.talent_scout.prompts import MARKET_ANALYSIS_PROMPT
from src.talent_scout.schemas import MarketBrief, SkillDemand

load_dotenv(override=True)


def create_analysis_model():
    """Create Gemini with structured MarketBrief output."""
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Check your .env file."
        )

    model = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        api_key=api_key,
        max_retries=3,
        timeout=60,
    )

    return model.with_structured_output(MarketBrief)


def calculate_skill_demand(postings: list[dict]) -> list[dict]:
    """Count skills mentioned in actual job postings."""

    
    skills = {
        "SQL": [
            "sql",
            "structured query language",
            "sql server",
            "t-sql",
            "mysql",
            "postgresql",
            "postgres",
        ],
        "Python": ["python"],
        "PySpark": ["pyspark"],
        "Apache Spark": ["apache spark"],
        "Scala": ["scala"],
        "Databricks": ["databricks"],
        "ETL": ["etl", "extract transform load"],
        "ELT": ["elt"],
        "AWS": ["aws", "amazon web services"],
        "Azure": ["azure", "microsoft azure"],
        "Google Cloud": [
            "google cloud",
            "google cloud platform",
            "gcp",
        ],
        "Linux": ["linux"],
        "CI/CD": ["ci/cd", "continuous integration"],
        "Excel": ["excel", "microsoft excel"],
        "Power BI": [
            "power bi",
            "powerbi",
            "power-bi",
            "microsoft power bi",
        ],
        "Tableau": ["tableau"],
        "Machine Learning": ["machine learning"],
        "Statistics": ["statistics", "statistical analysis"],
        "Data Visualization": [
            "data visualization",
            "data visualisation",
        ],
        "Pandas": ["pandas"],
        "NumPy": ["numpy"],
    }

    counts = {}

    for skill, keywords in skills.items():
        count = 0

        for posting in postings:
            text = " ".join(
                str(posting.get(field) or "")
                for field in ("title", "description", "category")
            )

            if any(
                re.search(
                    rf"(?<!\w){re.escape(keyword)}(?!\w)",
                    text,
                    re.IGNORECASE,
                )
                for keyword in keywords
            ):
                count += 1

        if count:
            counts[skill] = count

    return [
        {"skill": skill, "posting_count": count}
        for skill, count in sorted(
            counts.items(),
            key=lambda item: (-item[1], item[0]),
        )
    ]



def calculate_salary_statistics(postings: list[dict]) -> dict:
    """Calculate salary statistics using comparable source data."""

    def percentile(values, p):
        if not values:
            return None

        if len(values) == 1:
            return values[0]

        position = (len(values) - 1) * p
        lower = int(position)
        upper = min(lower + 1, len(values) - 1)
        fraction = position - lower

        return values[lower] + fraction * (
            values[upper] - values[lower]
        )

    # Count postings with salary bounds, even if metadata is missing.
    salary_disclosed = []

    # Only these postings can be used for comparable statistics.
    comparable_jobs = []

    for job in postings:
        salary_min = job.get("salary_min")
        salary_max = job.get("salary_max")

        if salary_min is None or salary_max is None:
            continue

        try:
            low = float(salary_min)
            high = float(salary_max)
        except (TypeError, ValueError):
            continue

        if low < 0 or high < low:
            continue

        salary_disclosed.append(job)

        currency = (
            job.get("salary_currency") or job.get("currency")
        )
        pay_period = (
            job.get("salary_period") or job.get("pay_period")
        )

        if not currency or not pay_period:
            continue

        comparable_jobs.append({
            "low": low,
            "high": high,
            "currency": str(currency).strip().upper(),
            "period": str(pay_period).strip().lower(),
        })

    groups = {}

    for job in comparable_jobs:
        key = (job["currency"], job["period"])
        groups.setdefault(key, []).append(job)

    # Combine salary values only when all comparable records use
    # the same currency and pay period.
    comparable = (
        bool(salary_disclosed)
        and len(comparable_jobs) == len(salary_disclosed)
        and len(groups) == 1
    )

    salaries = []

    if comparable:
        salaries = sorted(
            (job["low"] + job["high"]) / 2
            for job in comparable_jobs
        )

    currency = (
        next(iter(groups))[0] if comparable else "Unspecified"
    )
    pay_period = (
        next(iter(groups))[1] if comparable else "unspecified"
    )

    return {
        "total_postings": len(postings),
        "disclosed_postings": len(salary_disclosed),
        "disclosure_rate_percent": (
            round(len(salary_disclosed) / len(postings) * 100, 2)
            if postings else 0.0
        ),
        "currency": currency,
        "pay_period": pay_period,
        "median": percentile(salaries, 0.5) if comparable else None,
        "percentile_25": (
            percentile(salaries, 0.25) if comparable else None
        ),
        "percentile_75": (
            percentile(salaries, 0.75) if comparable else None
        ),
        "salary_min": (
            min(job["low"] for job in comparable_jobs)
            if comparable else None
        ),
        "salary_max": (
            max(job["high"] for job in comparable_jobs)
            if comparable else None
        ),
    }


def analyze_postings(postings: list[dict]) -> MarketBrief:
    """Analyze job postings and return a validated market brief."""

    if not postings:
        raise ValueError(
            "Cannot analyze an empty list of job postings."
        )

    
    model = create_analysis_model()

    analysis_instructions = f"""
{MARKET_ANALYSIS_PROMPT}

Important requirements:
- Analyze only the supplied postings.
- Do not invent salary figures, company details, experience
  requirements, or hiring trends.
- Count skills based on postings that actually mention them.
- Python calculates verified skill counts separately.
- If salary information is unavailable, use null for estimates.
- Never assume a salary is annual, monthly, or hourly unless
  the source explicitly confirms the pay period.
- Record the actual number of supplied postings in run_notes.
- Distinguish observed findings from recommendations.
- Do not state specific salary amounts in summaries or insights.
- Do not mention salary disclosure counts or percentages in prose.
- Treat hiring outlook as an assessment, not a verified statistic.
- Make insight supporting_postings counts evidence-based.
- Do not claim a skill appears more frequently than its verified
  Python-calculated count.
"""

    def build_prompt(batch, batch_number=None, total_batches=None):
        batch_context = ""

        if batch_number is not None:
            batch_context = (
                f"\nThis is batch {batch_number} of {total_batches}. "
                "Analyze only the postings in this batch."
            )

        return f"""
{analysis_instructions}

{batch_context}

JOB POSTINGS:
{json.dumps(batch, ensure_ascii=False)}
"""

    # Use one request for up to 200 postings.
    if len(postings) <= 200:
        brief = model.invoke(build_prompt(postings))

    else:
        # Analyze larger datasets in batches of 100.
        batch_size = 100
        batch_briefs = [
            model.invoke(
                build_prompt(
                    postings[start:start + batch_size],
                    batch_number=(start // batch_size) + 1,
                    total_batches=(
                        len(postings) + batch_size - 1
                    ) // batch_size,
                )
            )
            for start in range(0, len(postings), batch_size)
        ]

        # Merge the batch analyses into one structured market brief.
        merge_prompt = f"""
You are combining structured analyses of separate batches of
job postings from the same market research run.

Combine the following batch analyses into ONE MarketBrief.

Rules:
- Combine the summaries into one concise overall summary.
- Merge overlapping insights when they express the same finding.
- For matching findings from different batches, aggregate their
  supporting posting counts only when the findings are comparable
  and the batches contain separate postings.
- Never claim more supporting postings than the total dataset.
- Do not invent findings, skills, salaries, or employer details.
- Preserve uncertainty and lower confidence when evidence is weak.
- Combine recommendations into one coherent recommendation.
- Assess hiring outlook using the available batch evidence.
- Merge questions, answers, and assumptions without unnecessary
  duplication.
- Do not add salary amounts or disclosure percentages to prose.
- Python will recalculate salary statistics, skill counts,
  recommendations' top skills, and the total posting count
  using the complete original dataset.

Total original postings: {len(postings)}

BATCH ANALYSES:
{json.dumps(
    [item.model_dump() for item in batch_briefs],
    ensure_ascii=False,
)}
"""

        brief = model.invoke(merge_prompt)


    # Calculate salary statistics from the source data.

    salary_data = calculate_salary_statistics(postings)
    stats = brief.salary_statistics
    stats.currency = salary_data["currency"]
    stats.pay_period = salary_data["pay_period"]
    stats.total_postings = salary_data["total_postings"]
    stats.disclosed_postings = salary_data["disclosed_postings"]
    stats.disclosure_rate_percent = salary_data[
        "disclosure_rate_percent"]
    stats.median = salary_data["median"]
    stats.percentile_25 = salary_data["percentile_25"]
    stats.percentile_75 = salary_data["percentile_75"]

    brief.recommendations.salary_min = salary_data["salary_min"]
    brief.recommendations.salary_max = salary_data["salary_max"]
    brief.recommendations.currency = salary_data["currency"]
    brief.recommendations.pay_period = salary_data["pay_period"]


    # Replace AI-generated skill counts with verified counts.
    brief.skill_demand = [
        SkillDemand(**item)
        for item in calculate_skill_demand(postings)
    ]

    # Keep skill-related insight counts consistent with source data.
    verified_skill_counts = {
        item.skill.lower(): item.posting_count
        for item in brief.skill_demand
    }

    for insight in brief.insights:
        finding = insight.finding.lower()

        matched_skills = [
            (skill, count)
            for skill, count in verified_skill_counts.items()
            if skill in finding
        ]

        if len(matched_skills) == 1:
            insight.supporting_postings = matched_skills[0][1]

    # Use only verified skills in the recommendations.
    brief.recommendations.top_skills = [
        item.skill for item in brief.skill_demand[:5]
    ]

    # Record the actual number of postings analyzed.
    
    brief.run_notes.postings_analyzed = len(postings)


    # Do not retain unsupported salary, pay-period, or currency assumptions.
    brief.run_notes.assumptions = [
    assumption
    for assumption in brief.run_notes.assumptions
    if not any(
        term in assumption.lower()
        for term in (
            "assumed salary",
            "salary figures",
            "annual basis",
            "annual salary",
            "yearly salary",
            "currency defaults to inr",
            "based on bangalore locations",
            "assumed currency",
            "currency assumed",
            "inr based on location",
        )
    )
]
    return brief