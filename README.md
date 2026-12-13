# Joveo Talent Market Scout Agent

A Python-based recruitment market research agent that retrieves job postings from the Adzuna Jobs API and uses Gemini to generate a structured market brief.

## Features

- **LangGraph workflow** with typed state and conditional routing.
- **Human-in-the-loop clarification** for vague or incomplete job-search requests.
- **Tool-based job retrieval** using the Adzuna API and a Gemini-bound LangChain tool.
- **Bounded search broadening** when the initial search returns too few postings.
- **Duplicate handling** to avoid counting the same job posting multiple times.
- **Pydantic structured output** for consistent market briefs.
- **Skill-demand analysis** that counts each skill at most once per posting and merges common skill variants.
- **Salary statistics** including median, middle 50% range, and salary disclosure rate when comparable salary metadata is available.
- **Batch analysis** for datasets containing more than 200 postings.
- **JSON and Markdown reports** containing market insights, recommendations, hiring outlook, and run notes.
- **Automated tests** covering schemas, API behavior, graph logic, and analysis calculations.

## Requirements

- Python 3.14 or a compatible Python version supported by the project dependencies.
- Adzuna API credentials.
- Google Gemini API key.

## Installation

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

## Configuration

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Add your API credentials to `.env`:

```text
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
GEMINI_API_KEY=your_gemini_api_key
```

Never commit `.env` or expose API credentials. The `.env.example` file documents the required variables without containing actual secrets.

## Run the application

From the project root:

```powershell
python -m src.talent_scout.main
```

Enter the requested job title or keywords, target location, country code, and number of postings. If the request is vague, the agent asks clarifying questions before searching.

Generated reports are saved to:

```text
outputs/
├── market_brief.json
└── market_brief.md
```

## Run tests

Run the automated test suite:

```powershell
python -m pytest -v
```

## Project structure

```text
src/talent_scout/   Application source code
tests/              Automated tests
samples/            Sample market briefs
docs/               Supporting documentation
.env.example        Environment-variable template
requirements.txt    Python dependencies
```

## Architecture

The application uses LangGraph to orchestrate clarification, search planning, job retrieval, bounded search broadening, and market analysis.

Job retrieval is exposed as a LangChain tool and bound to Gemini. Pydantic models define the structured output schema, while Python performs deterministic calculations for skill demand and salary statistics.

The graph uses checkpointing to support interrupt-and-resume behavior during human clarification.

## Known limitations

- Market findings depend on the relevance, availability, and size of the retrieved job-posting sample.
- Salary statistics are withheld when currency or pay-period information is missing or inconsistent.
- Skill extraction uses a predefined set of skill names and aliases, so uncommon skills or unrecognized variants may be missed.
- A small sample may not represent the broader hiring market; confidence and hiring-outlook assessments should be interpreted accordingly.
- API availability, rate limits, and data quality can affect retrieval results.

## Data limitations

The agent analyzes retrieved job postings rather than the entire labor market. Salary disclosure rates describe the analyzed sample, not all employers or vacancies. Missing salary metadata must not be interpreted as evidence that a role has no salary information available elsewhere.

## Security

Keep `.env` out of version control. Use `.env.example` to document configuration requirements without exposing secrets.