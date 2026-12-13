# Talent Market Scout Agent — Technical Write-up

## 1. Architecture and State Graph

The agent is built with Python, LangGraph, LangChain, Pydantic, and the Adzuna Jobs API. A typed state object carries the user's request, clarification responses, search parameters, retrieved postings, retry information, and final market brief through the workflow.

The LangGraph workflow validates the request, plans the search, retrieves job postings through a LangChain tool bound to a Gemini model, and analyzes the results into a structured market brief. Conditional edges control clarification and search broadening. Duplicate postings are removed, and broader searches are bounded to at most two retries. For more than 200 postings, the analysis is split into batches of 100 and the batch findings are merged.

Pydantic models validate the final output. The agent generates both JSON and readable Markdown reports containing market insights, skill demand, salary statistics where comparable data exists, recommendations, hiring outlook, confidence, and run notes.

## 2. Human-in-the-Loop

When the job role or location is missing or too vague, the graph pauses using LangGraph's `interrupt()` mechanism and asks the user for clarification. The user's answers are applied to the graph state, after which execution resumes using `Command(resume=...)`. A `MemorySaver` checkpointer and the same thread ID preserve the execution context across the pause and resume.

This prevents the agent from proceeding with an underspecified search when essential information is missing.

## 3. Failure Modes and Limitations

Search quality depends on the availability and coverage of the Adzuna API. API failures, rate limits, sparse results, or limited geographic coverage may affect the findings; bounded retries cannot guarantee enough postings.

Salary information may be missing or lack explicit currency and pay-period metadata. In such cases, the agent avoids calculating a misleading median or percentile from incomparable figures. Skill detection uses a predefined set of skill names and aliases, so unfamiliar variants may be missed. Model-generated interpretations and recommendations can also be imperfect; conclusions should be considered evidence-based estimates rather than guarantees about the entire labor market.

## 4. What I Would Build Next

With more time, I would add more job data sources, expand and test the skill taxonomy, improve salary normalization and data-quality checks, and introduce stronger evidence tracing from each insight to its supporting postings. I would also add more integration tests for API failures, checkpoint recovery, and low-result searches, alongside evaluation cases to measure output consistency and recommendation quality.