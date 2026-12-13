# Joveo Talent Market Scout Agent

A Python-based recruitment market research agent that retrieves job postings from the Adzuna Jobs API and uses Gemini to generate a structured market brief.

## Features

- LangGraph workflow with typed state.
- Job-posting retrieval through Adzuna.
- Pydantic structured output using Gemini.
- Skill-demand counts based on unique postings.
- Salary statistics and disclosure rate.
- Market insights, recommendations, and hiring outlook.
- API retry handling.
- Automated tests for schemas, calculations, and API retry behavior.

## Requirements

- Python 3.14 or a compatible version.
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

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Add your API credentials to `.env`:

```text
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
GEMINI_API_KEY=your_gemini_api_key
```

Never commit API keys or publish credentials.

## Run the application

From the project root:

```powershell
python -m src.talent_scout.main
```

Enter the requested job title, location, country code, and posting count.

## Run tests

```powershell
python -m pytest -v
```

## Project structure

- `src/talent_scout/` — Application source code.
- `tests/` — Automated tests.
- `samples/` — Sample runs and reports.
- `docs/` — Supporting documentation.
- `.env.example` — Environment-variable template.
- `requirements.txt` — Python dependencies.

## Known limitations

Interactive clarification and resume, bounded search broadening, duplicate handling, large-result batch analysis, and Markdown report generation remain to be implemented and tested.

Salary comparisons also require consistent currency and pay-period information.

## Data limitations

Findings reflect the retrieved postings, not necessarily the entire job market. Search relevance, sample size, and salary disclosure can affect results.

## Security

Keep `.env` out of version control. Use `.env.example` to document configuration requirements without exposing secrets.