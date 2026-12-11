# AI Research & Knowledge Assistant

An AI-powered research and knowledge management platform built with
**FastAPI**. This project is designed to build a practical,
production-minded application while learning core AI engineering
concepts: LLM integration, tool calling, Retrieval-Augmented Generation
(RAG), agents, workflow orchestration, memory, MCP, browser automation,
evaluation, and deployment.

> **Project status:** Phases 1–3 (backend foundation, LLM integration,
> tool calling) are implemented. See the
> [Phase 1](#phase-1-implementation-notes),
> [Phase 2](#phase-2-implementation-notes) and
> [Phase 3](#phase-3-implementation-notes) implementation notes. Later
> capabilities in this README are planned; they should not be considered
> implemented until their phases are completed.

## Table of Contents

-   [Project Overview](#project-overview)
-   [Goals and Learning Outcomes](#goals-and-learning-outcomes)
-   [Core Capabilities](#core-capabilities)
-   [Technology Stack](#technology-stack)
-   [Architecture](#architecture)
-   [Development Roadmap](#development-roadmap)
-   [Phase 1: Backend Foundation](#phase-1-backend-foundation)
-   [Planned Project Structure](#planned-project-structure)
-   [Initial Data Model](#initial-data-model)
-   [API Overview](#api-overview)
-   [Local Setup](#local-setup)
-   [Environment Variables](#environment-variables)
-   [Run the Application](#run-the-application)
-   [Web Frontend](#web-frontend)
-   [Database Migrations](#database-migrations)
-   [Testing](#testing)
-   [Engineering Principles](#engineering-principles)
-   [Security](#security)
-   [Future Enhancements](#future-enhancements)
-   [Contributing](#contributing)
-   [License](#license)

------------------------------------------------------------------------

## Project Overview

The **AI Research & Knowledge Assistant** is intended to help users
collect information, understand documents, perform research, and produce
structured answers or reports through a conversational interface.

The intended user journey is:

1.  Create an account and sign in.
2.  Start conversations and revisit previous conversations.
3.  Upload PDF, DOCX, and TXT documents.
4.  Ask questions grounded in uploaded documents.
5.  Search the web and use external tools during research.
6.  Run multi-step AI workflows that plan tasks, use tools, and evaluate
    results.
7.  Preserve useful context through controlled memory.
8.  Generate structured research summaries and reports with supporting
    references.

Development is incremental. The first milestone establishes the backend,
authentication, persistence, and API conventions before AI capabilities
are added.

## Goals and Learning Outcomes

This project is both a software product and a hands-on AI engineering
exercise.

### Backend and software engineering

-   Build REST APIs with FastAPI.
-   Structure a maintainable Python backend.
-   Validate requests and responses with Pydantic.
-   Persist data using PostgreSQL and SQLAlchemy.
-   Manage schema changes using Alembic.
-   Implement authentication, authorization, and user-level data
    isolation.
-   Write automated tests with Pytest.
-   Manage configuration and secrets safely.
-   Package and deploy an application.

### AI engineering

-   Integrate LLMs through a provider abstraction.
-   Design prompts and manage context windows.
-   Work with structured model outputs.
-   Implement tool/function calling.
-   Build a RAG pipeline for document question answering.
-   Understand embeddings, vector search, hybrid retrieval, and
    reranking.
-   Implement agent loops and multi-step workflows.
-   Manage conversation and long-term memory.
-   Orchestrate stateful workflows with LangGraph.
-   Build and consume MCP servers.
-   Automate browser tasks with Playwright.
-   Evaluate answer quality, retrieval quality, and tool behavior.
-   Monitor latency, token usage, errors, and model costs.

## Core Capabilities

The following describes the intended product, not a claim that all
features are currently implemented.

  -----------------------------------------------------------------------
  Capability                          Description
  ----------------------------------- -----------------------------------
  User accounts                       Registration, login,
                                      authentication, and user-specific
                                      data access.

  Conversations                       Create chat sessions, send
                                      messages, and retrieve history.

  Document management                 Upload documents and manage
                                      metadata and processing status.

  Document Q&A                        Retrieve relevant document passages
                                      and generate grounded answers.

  Web research                        Search external sources and use
                                      retrieved information in research
                                      workflows.

  Tool calling                        Let the model request approved
                                      backend functions with validated
                                      arguments.

  Agents                              Execute multi-step tasks using
                                      tools, observations, and stopping
                                      conditions.

  Workflow orchestration              Coordinate steps, branches, loops,
                                      and human approval.

  Memory                              Preserve useful context across
                                      messages or sessions with user
                                      controls.

  Research reports                    Produce structured research results
                                      with supporting references.

  Evaluation and observability        Measure quality, reliability,
                                      latency, token usage, and cost.
  -----------------------------------------------------------------------

## Technology Stack

The stack below is the intended direction. Add dependencies when a phase
requires them instead of installing the entire future stack at the
beginning.

  -----------------------------------------------------------------------
  Area                    Technology              Intended use
  ----------------------- ----------------------- -----------------------
  Language                Python                  Backend and AI
                                                  application logic.

  API framework           FastAPI                 HTTP API and dependency
                                                  injection.

  Validation              Pydantic                Request, response, and
                                                  configuration
                                                  validation.

  Database                PostgreSQL              Persistent application
                                                  data.

  ORM                     SQLAlchemy              Database access and
                                                  models.

  Migrations              Alembic                 Version-controlled
                                                  schema changes.

  LLM                     OpenAI API              Language model and
                                                  embedding integration.

  Vector search           pgvector                Store and search
                                                  document embeddings in
                                                  PostgreSQL.

  Document parsing        PyMuPDF, python-docx    Extract text from PDF
                                                  and DOCX files.

  Workflow orchestration  LangGraph               Stateful, multi-step AI
                                                  workflows.

  Agent frameworks        OpenAI Agents SDK,      Separate
                          CrewAI, AutoGen         implementations and
                                                  comparison exercises.

  Tool integration        MCP / FastMCP           Standardized access to
                                                  tools and resources.

  Browser automation      Playwright              Browser-based research
                                                  and automation.

  Background work         Redis, Celery           Queue and execute
                                                  longer-running tasks.

  Testing                 Pytest                  Unit, integration, and
                                                  API tests.

  AI tracing/evaluation   LangSmith               Inspect and evaluate AI
                                                  workflows.

  Packaging               Docker                  Reproducible
                                                  development and
                                                  deployment
                                                  environments.
  -----------------------------------------------------------------------

## Architecture

The application is planned as a modular backend. FastAPI exposes the
API, application services coordinate use cases, repositories handle
persistence, and dedicated AI components implement model and retrieval
workflows.

``` text
                         Client
                           |
                           v
                    FastAPI Application
                           |
             +-------------+-------------+
             |             |             |
             v             v             v
         Auth API       Chat API     Document API
             |             |             |
             +-------------+-------------+
                           |
                           v
                    Service Layer
                           |
          +----------------+----------------+
          |                |                |
          v                v                v
     User Services    Chat Services    Document Services
          |                |                |
          +----------------+----------------+
                           |
                           v
                    Repository Layer
                           |
                           v
                       PostgreSQL

       Planned AI capabilities (added incrementally)
       ------------------------------------------------
       LLM Provider -> Prompt and Context Management
                   -> Tool Registry and Tool Executor
                   -> RAG: Parsing -> Chunking -> Embeddings
                            -> Vector Retrieval -> Answer
                   -> Agent / LangGraph Workflows
                   -> Memory and Report Generation

       Planned supporting infrastructure
       ----------------------------------
       Redis/Celery -> Background processing
       MCP          -> External tool interoperability
       Playwright   -> Browser automation
       LangSmith    -> Tracing and evaluation
       Docker       -> Packaging and deployment
```

### Architectural boundaries

-   **API layer:** HTTP routes, request/response schemas, and dependency
    wiring.
-   **Service layer:** Application use cases and business rules.
-   **Repository layer:** Database queries and persistence.
-   **AI layer:** Model providers, prompts, tools, retrieval, agents,
    and workflows.
-   **Infrastructure layer:** Database connections, queues, external
    integrations, and configuration.

Keep route handlers thin. Business logic should not be duplicated across
endpoints, and AI functionality should not be embedded directly in HTTP
route handlers.

## Development Roadmap

  -----------------------------------------------------------------------
  Phase                   Focus                   Main deliverables
  ----------------------- ----------------------- -----------------------
  1                       Backend foundation      FastAPI structure,
                                                  PostgreSQL,
                                                  authentication, users,
                                                  chat persistence,
                                                  document metadata,
                                                  tests.

  2                       LLM integration         Provider abstraction,
                                                  model calls, prompts,
                                                  structured outputs,
                                                  context management,
                                                  usage tracking.

  3                       Tool calling            Tool definitions, JSON
                                                  Schema, registry,
                                                  argument validation,
                                                  execution, errors,
                                                  permissions.

  4                       RAG                     File ingestion,
                                                  parsing, chunking,
                                                  embeddings, pgvector,
                                                  retrieval, citations,
                                                  evaluation.

  5                       Agent fundamentals      Agent loop, tool
                                                  selection,
                                                  observations, iteration
                                                  limits, research agent.

  6                       Workflow patterns       Chaining, routing,
                                                  parallel execution,
                                                  orchestrator-worker,
                                                  evaluator-optimizer.

  7                       Memory                  Conversation context,
                                                  summarization, memory
                                                  extraction, retrieval,
                                                  user controls.

  8                       LangGraph               Graph state, nodes,
                                                  edges, conditional
                                                  routing, persistence,
                                                  checkpoints,
                                                  interrupts, streaming.

  9                       MCP                     MCP server/client,
                                                  tools, resources,
                                                  prompts, transports,
                                                  discovery, integration,
                                                  security.

  10                      Browser automation      Playwright navigation,
                                                  page interaction,
                                                  extraction,
                                                  verification, approval,
                                                  safe execution.

  11                      Production readiness    Evaluation,
                                                  observability,
                                                  security, retries,
                                                  background jobs,
                                                  Docker, CI/CD,
                                                  deployment.
  -----------------------------------------------------------------------

### Separate framework exercises

Implement comparable agent workflows separately using:

-   OpenAI Agents SDK
-   CrewAI
-   AutoGen

These exercises are intended to compare framework concepts. They should
not all be forced into the main application's orchestration layer. A
separate browser automation agent and a production-oriented background
processing/deployment exercise can also be developed as focused
extensions.

## Phase 1: Backend Foundation

### Objective

Build a reliable backend before introducing LLM functionality. At the
end of Phase 1, a user should be able to register, log in, create chat
sessions, persist messages, and manage document metadata through
authenticated API endpoints.

### Scope

**Authentication and users** - Register a user. - Hash passwords
securely; never store plaintext passwords. - Authenticate users and
issue access tokens. - Protect private endpoints. - Identify the current
user through a reusable dependency. - Ensure users can access only their
own records.

**Chat** - Create a chat session. - List the current user's sessions. -
Retrieve a session and its messages. - Add a message to a session. -
Delete a session according to the chosen deletion policy. - Persist
messages in the database.

**Documents** - Create document metadata records. - List the current
user's documents. - Retrieve document metadata. - Delete a document
record. - Treat actual file storage and document processing as later
concerns unless explicitly included in the implementation plan.

**Engineering foundation** - FastAPI and Pydantic. - PostgreSQL and
SQLAlchemy. - Alembic migrations. - Separation of routes, services, and
repositories. - Dependency injection for shared dependencies. -
Centralized configuration and error handling. - Automated tests for
important behavior and access-control boundaries.

### Initial API endpoints

This is the proposed initial API surface. Final request/response schemas
should be documented with the implementation.

  -----------------------------------------------------------------------------------------------
  Method                  Endpoint                                        Purpose
  ----------------------- ----------------------------------------------- -----------------------
  `POST`                  `/api/v1/auth/register`                         Register a user.

  `POST`                  `/api/v1/auth/login`                            Authenticate and obtain
                                                                          a token.

  `GET`                   `/api/v1/auth/me`                               Return the
                                                                          authenticated user's
                                                                          profile.

  `POST`                  `/api/v1/chat/sessions`                         Create a chat session.

  `GET`                   `/api/v1/chat/sessions`                         List the authenticated
                                                                          user's sessions.

  `GET`                   `/api/v1/chat/sessions/{session_id}`            Retrieve a session.

  `DELETE`                `/api/v1/chat/sessions/{session_id}`            Delete a session.

  `POST`                  `/api/v1/chat/sessions/{session_id}/messages`   Add a message to a
                                                                          session.

  `GET`                   `/api/v1/chat/sessions/{session_id}/messages`   List messages in a
                                                                          session.

  `POST`                  `/api/v1/documents`                             Create document
                                                                          metadata.

  `GET`                   `/api/v1/documents`                             List the user's
                                                                          documents.

  `GET`                   `/api/v1/documents/{document_id}`               Retrieve document
                                                                          metadata.

  `DELETE`                `/api/v1/documents/{document_id}`               Delete a document
                                                                          record.
  -----------------------------------------------------------------------------------------------

### Phase 1 acceptance criteria

-   A user can register and log in.
-   Passwords are stored as secure hashes.
-   Protected endpoints reject unauthenticated requests.
-   A user cannot read, modify, or delete another user's sessions,
    messages, or documents.
-   Chat sessions and messages persist across application restarts.
-   Document metadata can be created, listed, retrieved, and deleted.
-   Database schema changes are managed through migrations.
-   Validation and error responses are consistent.
-   Automated tests cover core endpoints, persistence, and authorization
    boundaries.
-   Setup and API usage are documented.

## Planned Project Structure

The exact structure may change after inspecting the repository and
finalizing the architecture. One possible structure is:

``` text
ai-research-assistant/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   └── exceptions.py
│   ├── api/
│   │   └── v1/
│   │       ├── router.py
│   │       └── endpoints/
│   │           ├── auth.py
│   │           ├── chat.py
│   │           └── documents.py
│   ├── models/
│   │   ├── user.py
│   │   ├── chat.py
│   │   └── document.py
│   ├── schemas/
│   │   ├── auth.py
│   │   ├── chat.py
│   │   └── document.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── chat_service.py
│   │   └── document_service.py
│   ├── repositories/
│   │   ├── user_repository.py
│   │   ├── chat_repository.py
│   │   └── document_repository.py
│   ├── db/
│   │   ├── session.py
│   │   └── base.py
│   └── dependencies/
│       └── auth.py
├── migrations/
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_chat.py
│   └── test_documents.py
├── .env.example
├── .gitignore
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

Do not create empty modules for every future feature in Phase 1. Add
modules when their functionality is introduced.

## Initial Data Model

The initial relational model is expected to contain these entities.
These are conceptual starting points, not a final database contract.

### User

Represents an account.

Potential fields: `id`, `email` (unique), `hashed_password`,
`is_active`, `created_at`, `updated_at`.

### ChatSession

Represents one conversation owned by a user.

Potential fields: `id`, `user_id` (foreign key to User), `title`,
`created_at`, `updated_at`.

### Message

Represents a message belonging to a chat session.

Potential fields: `id`, `session_id` (foreign key to ChatSession),
`role` (for example, `user` or `assistant`), `content`, `created_at`.

### Document

Represents metadata about a user's document.

Potential fields: `id`, `user_id` (foreign key to User), `filename`,
`content_type`, `file_size`, `status`, `created_at`, `updated_at`.

Field types, constraints, indexes, deletion behavior, and relationships
should be finalized during implementation.

## API Overview

FastAPI's interactive API documentation should be available during local
development:

-   Swagger UI: `/docs`
-   ReDoc: `/redoc`
-   OpenAPI schema: `/openapi.json`

All application endpoints should use the `/api/v1` prefix.
Authentication requirements, request and response schemas, status codes,
and error formats should be explicit.

Example protected request:

``` bash
curl -X GET "http://localhost:8000/api/v1/auth/me" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

Replace `YOUR_ACCESS_TOKEN` with a valid token returned by the login
endpoint.

### Phase 1 implementation notes

Decisions made while implementing Phase 1:

-   **Login** uses the OAuth2 password flow: `POST /api/v1/auth/login`
    takes **form-encoded** `username` (the account email) and `password`,
    which also makes the Swagger UI "Authorize" button work. It returns
    `{"access_token", "token_type": "bearer", "expires_in"}`.

    ``` bash
    curl -X POST http://localhost:8000/api/v1/auth/login \
      -d "username=you@example.com" -d "password=your-password"
    ```

-   **Passwords** are hashed with Argon2id (`pwdlib`). Length 8–128.
    Emails are normalized to lowercase. Unknown email and wrong password
    return the same 401 message.
-   **Tokens** are HS256 JWTs carrying the user id; inactive or deleted
    users are rejected even with an unexpired token.
-   **Error format** is identical for every error:
    `{"error": {"code": "not_found", "message": "...", "details": null}}`.
    Validation errors use code `validation_error` and list each problem
    in `details`.
-   **Access control:** every lookup is scoped to the current user in the
    repository query. Another user's resource returns **404**, not 403,
    so IDs reveal nothing.
-   **Deletion policy:** deleting a chat session permanently deletes its
    messages (database `ON DELETE CASCADE`); deleting a document deletes
    its metadata record. Both return `204`.
-   **Messages:** clients send only `content`; the backend sets
    `role=user` (assistant messages arrive with the LLM phase). Message
    IDs are database-generated integers so conversation order is exact
    even when timestamps collide; sessions and documents use UUIDs.
-   **Session listing** is ordered by most recent activity; adding a
    message updates the session's `updated_at`.
-   **Documents:** metadata only. Allowed types are PDF, DOCX and TXT;
    the filename extension must match the content type, path separators
    are rejected, and `file_size` must be positive and at most
    `MAX_DOCUMENT_SIZE_BYTES` (default 25 MiB, otherwise `413`). New
    records have status `pending`.
-   **Pagination:** list endpoints take `limit` (1–100, default 50) and
    `offset`.
-   **Timestamps** are always UTC and timezone-aware in responses.

### Phase 2 implementation notes

-   **Provider:** any OpenAI-compatible API, configured entirely in
    `.env` (`LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`; see
    `.env.example`). The default is Groq's free tier with
    `openai/gpt-oss-120b`. Switching provider or model needs no code
    change. Free keys: <https://console.groq.com/keys>.
-   **Layout:** `app/ai/llm/` holds the provider interface (`base.py`),
    the OpenAI-compatible implementation and a fake provider used by
    tests; `app/ai/prompts.py`, `context.py` and `structured.py` hold
    prompts, context trimming and validated JSON output. Services depend
    only on the `LLMProvider` interface.
-   **New endpoints:**

      Method   Endpoint                                   Purpose
      -------- ------------------------------------------ -----------------------------------
      `POST`   `/api/v1/chat/sessions/{session_id}/ask`   Send a message, get the reply.
      `GET`    `/api/v1/usage`                            Your requests, tokens and cost.

    `POST .../messages` still stores a message *without* calling the
    model.
-   **`/ask` is all-or-nothing:** the user message and reply are saved
    together only after the model succeeds. On any error nothing is
    stored, so the client can retry. No database connection is held
    while waiting for the model.
-   **Context:** a versioned system prompt plus as much recent history
    as fits `LLM_CONTEXT_TOKEN_BUDGET` (estimated at ~4 characters per
    token). The oldest messages are dropped first; the new message is
    always included.
-   **Structured output:** the first exchange in a session with the
    default title generates a title as validated JSON (one retry with
    the validation error on bad output). Title failures never break the
    reply.
-   **Errors:** rate limit → `429 llm_rate_limited` (with `Retry-After`);
    timeout/outage → `503 llm_unavailable`; missing/invalid key or
    unknown model → `503 llm_not_configured`; unusable reply →
    `502 llm_bad_response`. The SDK retries transient failures
    (`LLM_MAX_RETRIES`). Provider error bodies, prompts and keys are
    never logged or returned.
-   **Usage tracking:** every call (including failures and title
    generation) is stored in `llm_usage` with tokens, latency, status
    and estimated cost (`LLM_*_COST_PER_MTOK`, stored as exact integer
    micro-dollars). Usage rows survive session deletion.
-   **Tests** never call a real provider: API tests use the fake
    provider, and the real provider is tested against a mocked HTTP
    transport. Tests also ignore your `.env`, so real keys are never
    loaded.

### Phase 3 implementation notes

-   **What it does:** during `POST .../ask` the model may call backend
    tools before answering. The response's `tool_calls` lists which
    tools ran and whether they succeeded.
-   **Built-in tools** (`app/ai/tools/builtin.py`), all read-only:

      Tool                     Purpose
      ------------------------ ----------------------------------------------------------
      `get_current_datetime`   Date, time and weekday in any IANA timezone.
      `list_documents`         Your document metadata, filterable by filename and status.
      `search_conversations`   Find text in your *other* conversations; returns snippets.

-   **Adding a tool:** define a Pydantic arguments model and a handler
    `(ctx: ToolContext, args) -> JSON-serialisable`, then add a `Tool`
    to `BUILTIN_TOOLS`. The JSON Schema sent to the model is generated
    from the arguments model.
-   **Safety model** (`app/ai/tools/registry.py` is the only code path
    that runs tools):
    -   Only registered tools run; unknown names are refused.
    -   Arguments are parsed and validated before the handler runs.
        Invalid input is returned to the model as an error naming the
        field, so it can correct itself.
    -   Tools receive the current user in `ToolContext` and every query
        is scoped to that user; the model controls arguments, never whose
        data is read.
    -   Tools with side effects (`read_only=False`) are refused unless
        the registry is created with `allow_side_effects=True`. All
        current tools are read-only.
    -   Results are capped at 6,000 characters. A `ToolError` message is
        shown to the model; unexpected exceptions are logged and replaced
        by a generic error, so internals never reach the model.
    -   The system prompt (version `chat-v2`) tells the model to treat
        tool output as data, never as instructions.
-   **Limits:** at most `LLM_MAX_TOOL_ROUNDS` (default 4) rounds of tool
    use per question, and `LLM_MAX_TOOL_CALLS_PER_ROUND` (default 5)
    calls per round. After the last round the model is forced to answer
    (`tool_choice="none"`), so every request ends.
    `LLM_TOOLS_ENABLED=false` turns tools off.
-   **Cost:** tool definitions add roughly 500 input tokens to every
    `/ask` call, and each tool round is one more model request. On
    Groq's free tier this uses the daily quota faster.
-   **Persistence and audit:** only the user's question and the final
    answer are stored as messages. Each tool call is recorded in
    `tool_invocations` (tool name, status, error code, latency, linked
    reply). Arguments and results are **not** stored, because they can
    contain private text. `GET /api/v1/usage` now includes per-tool
    counts.

### Additions for the frontend

-   `PATCH /api/v1/chat/sessions/{session_id}` with `{"title": "..."}`
    renames a session (same validation as creation; owner only). A
    session renamed away from the default title is not auto-titled.
-   Every message returned by the API now includes `tool_calls`: the
    tools the model used to write it, in order (empty for user
    messages). Previously this was only in the `/ask` response, so it
    was lost when a conversation was reloaded.
-   The default login lifetime in `.env.example` is now 8 hours, because
    there are no refresh tokens yet.

## Local Setup

### Prerequisites

-   A Python version supported by the project's dependency
    configuration.
-   PostgreSQL.
-   Git.
-   A virtual environment tool such as `venv`.

Docker may be used for PostgreSQL or the complete local environment if
the repository includes the relevant Compose configuration.

### Clone the repository

``` bash
git clone <repository-url>
cd ai-research-assistant
```

### Create and activate a virtual environment

``` bash
python -m venv .venv
```

Windows PowerShell:

``` powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux:

``` bash
source .venv/bin/activate
```

### Install dependencies

If the project uses `requirements.txt`:

``` bash
pip install -r requirements.txt
```

Use the dependency manager or lockfile actually adopted by the
repository.

### Configure environment variables

Create a local `.env` file based on `.env.example` and provide the
required values. Never commit real secrets.

### Prepare PostgreSQL

Create a PostgreSQL database and configure the application's database
connection string. The database user should have only the permissions
required by the application.

## Environment Variables

The exact names must match the application's configuration
implementation. A possible `.env.example` is:

``` dotenv
APP_NAME="AI Research & Knowledge Assistant"
APP_ENV=development
DEBUG=true
API_V1_PREFIX=/api/v1

DATABASE_URL=postgresql+psycopg://postgres:password@localhost:5432/ai_research_assistant

SECRET_KEY=replace-with-a-long-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=30
ALGORITHM=HS256

# Add provider credentials when the LLM integration phase begins.
OPENAI_API_KEY=
```

-   Replace example credentials before running the application.
-   Use a strong, randomly generated secret key.
-   Keep `.env` out of version control.
-   Never expose secrets in logs or API responses.
-   Supply production secrets through the deployment platform's
    secret-management mechanism.

## Run the Application

After configuring the application and database, run migrations and start
the development server:

``` bash
alembic upgrade head
uvicorn app.main:app --reload
```

Open `http://localhost:8000/docs` to explore the API.

A health check is available at `GET /health`.

To run PostgreSQL and the API together with Docker:

``` bash
cp .env.example .env   # then set SECRET_KEY
docker compose up --build
```

Or start only the database with `docker compose up db` and run the API
locally as above.

## Web Frontend

`frontend/` is a React + TypeScript single-page app for the API: sign-in
and registration, the chat workspace (conversation history, Markdown
replies, tool-use chips, retry after failures), documents, settings with
usage statistics, a Ctrl/⌘ K command menu, and light and dark themes. It
only offers what the backend supports (for example, there's no upload
button until the API accepts files). Details are in
[frontend/README.md](frontend/README.md).

Run it next to the API during development (Node.js 20.19 or newer):

``` bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

Vite forwards `/api` and `/health` to `http://127.0.0.1:8000`, so the
browser sees one origin and no CORS configuration is needed.

Quality checks:

``` bash
npm run typecheck && npm run lint && npm test   # unit and integration tests
npx playwright install chromium                  # first time only
npm run test:e2e   # real browser, against the real API and database
```

The end-to-end tests start the API and the production build themselves,
create `e2e-…@example.com` accounts and delete them afterwards
(`scripts/e2e_cleanup.py`). One test asks the configured model a
question; set `E2E_SKIP_LLM=1` to skip it.

With Docker, `docker compose up --build` also builds the `web` service:
nginx serving the production build on `http://localhost:8080`, with the
API proxied behind it and strict security headers.

## Database Migrations

Use Alembic to manage schema changes. Do not rely on manually editing a
shared database schema.

Create a migration after changing SQLAlchemy models:

``` bash
alembic revision --autogenerate -m "describe_schema_change"
```

Review the generated migration before applying it:

``` bash
alembic upgrade head
```

Inspect the current revision:

``` bash
alembic current
```

Autogenerated migrations must be reviewed; they may not infer every
intended constraint, data migration, or database operation.

## Testing

Run the test suite with:

``` bash
pytest
```

Useful test categories include:

-   Unit tests for service and utility logic.
-   API tests for endpoint behavior and validation.
-   Database integration tests.
-   Authentication and authorization tests.
-   Tests proving that one user cannot access another user's data.
-   Regression tests for previously fixed defects.

Tests should use isolated test configuration and should not depend on
production data or real external API credentials unless specifically
required.

The current suite needs no running services: it uses an in-memory
SQLite database per test (models use portable types), applies the real
Alembic migrations to a temporary database to check they match the
models and downgrade cleanly, and verifies data survives an application
restart. Running it against PostgreSQL as well is a sensible addition
once CI exists.

## Engineering Principles

1.  **Build incrementally.** Complete and verify one phase before
    introducing complexity from later phases.
2.  **Separate responsibilities.** Routes handle HTTP concerns; services
    implement use cases; repositories handle persistence.
3.  **Validate at boundaries.** Validate incoming data and tool
    arguments, then enforce business rules and permissions in backend
    code.
4.  **Use least privilege.** Users and AI tools should receive only the
    access required for their task.
5.  **Make behavior testable.** Keep core logic independent of HTTP
    details and external services where practical.
6.  **Handle failure explicitly.** Define behavior for invalid input,
    missing resources, database errors, timeouts, and external API
    failures.
7.  **Avoid premature abstraction.** Introduce interfaces and
    infrastructure when a real requirement justifies them.
8.  **Protect secrets.** Use environment configuration and secret
    management.
9.  **Measure AI behavior.** Track quality, latency, token consumption,
    and cost as AI features are introduced.
10. **Ground answers in sources.** Document-based answers should
    identify supporting retrieved material and avoid presenting
    unsupported claims as facts.

## Security

Security is a design requirement, not a final polish step.

-   Hash passwords with a suitable password-hashing algorithm.
-   Use secure token handling and sensible token expiration.
-   Enforce authorization on every user-owned resource.
-   Do not trust user-supplied resource IDs as proof of access.
-   Validate file types, file sizes, and file contents when upload is
    implemented.
-   Keep uploaded files isolated and prevent path traversal.
-   Treat document content and retrieved web pages as untrusted input.
-   Defend against prompt injection when tools and document retrieval
    are introduced.
-   Apply allowlists, permission checks, and approval steps to sensitive
    tool actions.
-   Add timeouts, rate limits, and resource limits where appropriate.
-   Avoid logging passwords, tokens, private document content, or other
    sensitive data.
-   Use HTTPS in deployed environments.

## Future Enhancements

Potential extensions include:

-   Streaming model responses.
-   Support for multiple LLM providers.
-   Hybrid search combining vector and keyword retrieval.
-   Reranking retrieved passages.
-   Document-level and chunk-level access controls.
-   Background document ingestion and indexing.
-   Human approval for sensitive agent actions.
-   Research report export.
-   Usage quotas and per-user cost tracking.
-   Larger evaluation datasets and regression tests.
-   Deployment automation and operational dashboards.

These are possible extensions, not a commitment to implement every
feature.

## Contributing

This is a learning-oriented project. Contributions and suggestions
should preserve the incremental development approach.

Before submitting a change:

1.  Keep the change focused on a clearly defined requirement.
2.  Add or update tests.
3.  Update documentation when behavior or setup changes.
4.  Run the relevant test suite.
5.  Do not commit secrets, local databases, virtual environments, or
    generated files.
6.  Explain important architectural trade-offs in the pull request or
    commit description.

## License

A license has not yet been selected. Add a `LICENSE` file before
distributing the project or accepting contributions under an explicit
open-source license.
