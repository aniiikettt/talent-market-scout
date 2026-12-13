
from src.talent_scout.schemas import (
    MarketInsight,
    SkillDemand,
    SalaryStatistics,
)


def test_market_insight_accepts_valid_data():
    insight = MarketInsight(
        finding="SQL is frequently requested.",
        confidence="High",
        supporting_postings=2,
    )

    assert insight.supporting_postings == 2
    assert insight.confidence == "High"


def test_skill_demand_accepts_valid_data():
    skill = SkillDemand(
        skill="SQL",
        posting_count=2,
    )

    assert skill.skill == "SQL"
    assert skill.posting_count == 2


def test_salary_statistics_accepts_missing_salary_values():
    stats = SalaryStatistics(
        currency="INR",
        pay_period="unspecified",
        median=None,
        percentile_25=None,
        percentile_75=None,
        disclosed_postings=0,
        total_postings=5,
        disclosure_rate_percent=0,
    )

    assert stats.median is None
    assert stats.disclosed_postings == 0
    assert stats.total_postings == 5


from src.talent_scout.analysis import (
    calculate_skill_demand,
    calculate_salary_statistics,
)

def test_calculate_salary_statistics_with_disclosed_salaries():
    postings = [
        {"salary_min": 800000, "salary_max": 1000000},
        {"salary_min": 1200000, "salary_max": 1600000},
        {"salary_min": 1000000, "salary_max": 1200000},
        {"salary_min": None, "salary_max": None},
    ]

    postings = [
    {
        "salary_min": 800000,
        "salary_max": 1000000,
        "salary_currency": "INR",
        "salary_period": "annual",
    },
    {
        "salary_min": 1200000,
        "salary_max": 1600000,
        "salary_currency": "INR",
        "salary_period": "annual",
    },
    {
        "salary_min": 1000000,
        "salary_max": 1200000,
        "salary_currency": "INR",
        "salary_period": "annual",
    },
    {"salary_min": None, "salary_max": None},
]

    result = calculate_salary_statistics(postings)

    assert result["total_postings"] == 4
    assert result["disclosed_postings"] == 3
    assert result["disclosure_rate_percent"] == 75.0
    assert result["median"] == 1100000
    assert result["percentile_25"] == 1000000
    assert result["percentile_75"] == 1250000
    assert result["salary_min"] == 800000
    assert result["salary_max"] == 1600000


def test_calculate_salary_statistics_with_no_disclosed_salaries():
    postings = [
        {"salary_min": None, "salary_max": None},
        {"salary_min": None, "salary_max": None},
    ]

    result = calculate_salary_statistics(postings)

    assert result["total_postings"] == 2
    assert result["disclosed_postings"] == 0
    assert result["disclosure_rate_percent"] == 0.0
    assert result["median"] is None
    assert result["percentile_25"] is None
    assert result["percentile_75"] is None
    assert result["salary_min"] is None
    assert result["salary_max"] is None


def test_calculate_salary_statistics_with_one_disclosed_salary():
    postings = [
        {"salary_min": 600000, "salary_max": 800000},
        {"salary_min": None, "salary_max": None},
    ]
    postings = [
    {
        "salary_min": 600000,
        "salary_max": 800000,
        "salary_currency": "INR",
        "salary_period": "annual",
    },
    {"salary_min": None, "salary_max": None},
]

    result = calculate_salary_statistics(postings)

    assert result["total_postings"] == 2
    assert result["disclosed_postings"] == 1
    assert result["disclosure_rate_percent"] == 50.0
    assert result["median"] == 700000
    assert result["percentile_25"] == 700000
    assert result["percentile_75"] == 700000



def test_calculate_skill_demand_counts_postings_not_mentions():
    postings = [
        {
            "title": "Data Analyst",
            "description": "SQL and Python. SQL is required.",
            "category": "IT",
        },
        {
            "title": "Business Analyst",
            "description": "SQL and Power BI experience required.",
            "category": "Analytics",
        },
        {
            "title": "Junior Analyst",
            "description": "Excel and Tableau skills required.",
            "category": "IT",
        },
    ]

    result = calculate_skill_demand(postings)
    counts = {
        item["skill"]: item["posting_count"]
        for item in result
    }

    assert counts["SQL"] == 2
    assert counts["Python"] == 1
    assert counts["Power BI"] == 1
    assert counts["Excel"] == 1
    assert counts["Tableau"] == 1


def test_calculate_skill_demand_returns_empty_for_no_postings():
    result = calculate_skill_demand([])

    assert result == []


def test_calculate_skill_demand_counts_each_skill_once_per_posting():
    postings = [
        {
            "title": "Python Data Engineer",
            "description": "Python, Python, SQL, and SQL are required.",
            "category": "Python",
        },
        {
            "title": "SQL Analyst",
            "description": "SQL experience required.",
            "category": "Analytics",
        },
    ]

    result = calculate_skill_demand(postings)
    counts = {
        item["skill"]: item["posting_count"]
        for item in result
    }

    assert counts["Python"] == 1
    assert counts["SQL"] == 2


def test_calculate_salary_statistics_returns_zero_rate_for_empty_postings():
    result = calculate_salary_statistics([])

    assert result["total_postings"] == 0
    assert result["disclosed_postings"] == 0
    assert result["disclosure_rate_percent"] == 0.0
    assert result["median"] is None
    assert result["salary_min"] is None
    assert result["salary_max"] is None

def test_calculate_skill_demand_detects_data_engineering_tools():
    postings = [
        {
            "title": "Data Engineer",
            "description": (
                "Python, PySpark, Apache Spark, Scala, Databricks, "
                "AWS, Linux, CI/CD, and ETL."
            ),
            "category": "IT Jobs",
        },
        {
            "title": "Data Engineer",
            "description": (
                "Python, PySpark, Databricks, Google Cloud, and ELT."
            ),
            "category": "IT Jobs",
        },
    ]

    result = calculate_skill_demand(postings)
    counts = {
        item["skill"]: item["posting_count"]
        for item in result
    }

    assert counts["Python"] == 2
    assert counts["PySpark"] == 2
    assert counts["Databricks"] == 2
    assert counts["Apache Spark"] == 1
    assert counts["Scala"] == 1
    assert counts["AWS"] == 1
    assert counts["Linux"] == 1
    assert counts["CI/CD"] == 1
    assert counts["ETL"] == 1
    assert counts["ELT"] == 1
    assert counts["Google Cloud"] == 1

def test_calculate_skill_demand_does_not_match_skill_substrings():
    postings = [
        {
            "title": "Data Engineer",
            "description": (
                "Build scalable data pipelines using Python."
            ),
            "category": "IT Jobs",
        }
    ]

    result = calculate_skill_demand(postings)
    counts = {
        item["skill"]: item["posting_count"]
        for item in result
    }

    assert "Scala" not in counts
    assert counts["Python"] == 1


def test_calculate_skill_demand_matches_case_insensitively():
    postings = [
        {
            "title": "DATA ENGINEER",
            "description": "PYTHON, pyspark, and APACHE SPARK.",
            "category": "IT Jobs",
        }
    ]

    result = calculate_skill_demand(postings)
    counts = {
        item["skill"]: item["posting_count"]
        for item in result
    }

    assert counts["Python"] == 1
    assert counts["PySpark"] == 1
    assert counts["Apache Spark"] == 1


def test_salary_statistics_without_metadata():
    postings = [
        {
            "salary_min": 800000,
            "salary_max": 1000000,
            "salary_currency": "INR",
            "salary_period": "annual",
        },
        {
            "salary_min": 1000000,
            "salary_max": 1200000,
        },
    ]

    result = calculate_salary_statistics(postings)

    assert result["total_postings"] == 2
    assert result["disclosed_postings"] == 2
    assert result["disclosure_rate_percent"] == 100.0
    assert result["median"] is None
    assert result["percentile_25"] is None
    assert result["percentile_75"] is None
    assert result["currency"] == "Unspecified"
    assert result["pay_period"] == "unspecified"

from src.talent_scout.analysis import analyze_postings
from src.talent_scout.schemas import (
    HiringOutlookAssessment,
    MarketBrief,
    MarketRecommendations,
    RunNotes,
    SalaryStatistics,
)


def test_large_dataset_uses_batches_and_full_dataset_stats(monkeypatch):
    class FakeModel:
        def __init__(self):
            self.prompts = []

        def invoke(self, prompt):
            self.prompts.append(prompt)
            return MarketBrief(
                summary="Data Analyst market analysis.",
                insights=[],
                salary_statistics=SalaryStatistics(
                    currency="Unspecified",
                    pay_period="unspecified",
                    disclosed_postings=0,
                    total_postings=0,
                    disclosure_rate_percent=0,
                ),
                skill_demand=[],
                recommendations=MarketRecommendations(
                    suggested_job_title="Data Analyst",
                    currency="Unspecified",
                    pay_period="unspecified",
                    top_skills=[],
                ),
                hiring_outlook=HiringOutlookAssessment(
                    outlook="Competitive",
                    explanation="Based on the supplied postings.",
                ),
                run_notes=RunNotes(postings_analyzed=0),
            )

    fake_model = FakeModel()

    monkeypatch.setattr(
        "src.talent_scout.analysis.create_analysis_model",
        lambda: fake_model,
    )

    postings = [
        {
            "id": str(i),
            "title": "Data Analyst",
            "description": "SQL and Python skills required.",
        }
        for i in range(201)
    ]

    brief = analyze_postings(postings)

    # 3 batches of postings + 1 merge request.
    assert len(fake_model.prompts) == 4
    assert "batch 1 of 3" in fake_model.prompts[0].lower()
    assert "batch 2 of 3" in fake_model.prompts[1].lower()
    assert "batch 3 of 3" in fake_model.prompts[2].lower()
    assert "batch analyses" in fake_model.prompts[3].lower()

    # Final counts must use all 201 original postings.
    assert brief.run_notes.postings_analyzed == 201
    assert brief.salary_statistics.total_postings == 201

    skill_counts = {
        skill.skill: skill.posting_count
        for skill in brief.skill_demand
    }
    assert skill_counts["SQL"] == 201
    assert skill_counts["Python"] == 201

def test_skill_demand_handles_variants_and_counts_once_per_posting():
    from src.talent_scout.analysis import calculate_skill_demand

    postings = [
        {
            "title": "Data Analyst",
            "description": (
                "SQL, SQL, and Microsoft SQL Server. "
                "Power BI and PowerBI."
            ),
        },
        {
            "title": "BI Analyst",
            "description": (
                "MySQL database experience and Power-BI dashboards."
            ),
        },
        {
            "title": "Reporting Analyst",
            "description": "Excel and Tableau experience.",
        },
    ]

    result = {
        item["skill"]: item["posting_count"]
        for item in calculate_skill_demand(postings)
    }

    assert result["SQL"] == 2
    assert result["Power BI"] == 2
    assert result["Excel"] == 1
    assert result["Tableau"] == 1


