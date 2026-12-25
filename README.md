# AI Research & Knowledge Assistant

[![CI](https://github.com/bitraze04/ai-research-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/bitraze04/ai-research-assistant/actions/workflows/ci.yml)

An AI-powered research and knowledge management platform built with
**FastAPI**. This project is designed to build a practical,
production-minded application while learning core AI engineering
concepts: LLM integration, tool calling, Retrieval-Augmented Generation
(RAG), agents, workflow orchestration, memory, MCP, browser automation,
evaluation, and deployment.

> **Project status:** Phases 1–4 (backend foundation, LLM integration,
> tool calling, RAG) and the web frontend are implemented. See the
> [Phase 1](#phase-1-implementation-notes),
> [Phase 2](#phase-2-implementation-notes),
> [Phase 3](#phase-3-implementation-notes) and
> [Phase 4](#phase-4-implementation-notes) implementation notes. Later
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
-   [Project Structure](#project-structure)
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

  LLM                     OpenAI-compatible API   Language model
                                                  integration (Groq by
                                                  default).

  Embeddings              fastembed               Local embedding and
                                                  reranking models (CPU).

  Vector search           pgvector                Store and search
                                                  document embeddings in
                                                  PostgreSQL.

  Document parsing        pypdf, python-docx      Extract text from PDF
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

-   **API** (`app/api/`, `app/middleware/`): HTTP endpoints, login checks
    and dependency wiring.
-   **Application** (`app/application/`): use cases and business rules,
    the model's tools, and the document pipeline.
-   **Domain** (`app/domain/`): database entities, request/response
    models (DTOs), exceptions, and the interfaces the application needs.
-   **Infrastructure** (`app/infrastructure/`): the code behind those
    interfaces, such as SQL queries, model providers and file storage.

Dependencies point inwards: endpoints call service interfaces
(`IChatService`), services call repository interfaces
(`IChatRepository`), and the application never imports infrastructure. `app/api/Dependencies.py` is where an
implementation is chosen for each interface. Two pragmatic exceptions:
entities are SQLAlchemy models, and services hold the database session so
that they decide when to commit.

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

## Project Structure

``` text
ai-research-assistant/
├── app/
│   ├── main.py                  # App factory, startup and shutdown
│   ├── api/
│   │   ├── routers.py           # Registers all versioned routers
│   │   ├── Dependencies.py      # Builds services and repositories
│   │   ├── ExceptionHandlers.py # One error format for every failure
│   │   └── v1/                  # One file of endpoints per resource
│   ├── application/
│   │   ├── interfaces/          # Service contracts used by the endpoints
│   │   ├── services/            # Business logic
│   │   ├── tools/               # Tools the model may call
│   │   ├── rag/                 # Parsing, chunking, retrieval, citations
│   │   └── llm/                 # Context trimming, structured output
│   ├── domain/
│   │   ├── entities/            # SQLAlchemy models
│   │   ├── dtos/                # Pydantic request/response models
│   │   ├── interfaces/          # Contracts for repositories and providers
│   │   ├── exceptions/          # ApplicationException and subclasses
│   │   └── enum/
│   ├── infrastructure/
│   │   ├── database/            # Engine and session factory
│   │   ├── persistence/         # SQL repositories
│   │   ├── vectorstore/         # Vector and keyword search (pgvector)
│   │   ├── mappers/             # Entity to DTO
│   │   ├── embeddings/          # Embedding and reranking models
│   │   ├── llm/                 # OpenAI-compatible client (Groq), fake
│   │   └── storage/             # Uploaded files
│   ├── middleware/              # Token validation, upload size limit
│   ├── shared/                  # Prompts and small helpers
│   └── core/                    # Configuration, password hashing, JWTs
├── evaluation/                  # Labelled questions for measuring search
├── frontend/                    # React web app
├── migrations/
├── scripts/
└── tests/                       # Follows the layers of app/
```

Add folders when their functionality is introduced, not before.

The reference structure and the list of interfaces are in
[ARCHITECTURE_README.md](ARCHITECTURE_README.md).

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
-   **Documents** (replaced by real uploads in Phase 4): metadata only.
    Allowed types are PDF, DOCX and TXT; the filename extension must match the content type, path separators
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
-   **Layout:** the provider interface is in
    `app/domain/interfaces/llm_provider.py`; the OpenAI-compatible
    implementation and a fake for tests are in `app/infrastructure/llm/`.
    Prompts are in `app/shared/constants/prompts.py`; context trimming
    and validated JSON output are in `app/application/llm/`. Services depend
    only on the `ILLMProvider` interface.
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
-   **Built-in tools** (`app/application/tools/builtin.py`), all read-only:

      Tool                     Purpose
      ------------------------ ----------------------------------------------------------
      `get_current_datetime`   Date, time and weekday in any IANA timezone.
      `calculate`              Exact arithmetic; accepts only maths, never runs code.
      `list_documents`         Your documents, filterable by filename and status.
      `search_conversations`   Find text in your *other* conversations; returns snippets.

-   **Adding a tool:** define a Pydantic arguments model and a handler
    `(ctx: ToolContext, args) -> JSON-serialisable`, then add a `Tool`
    to `BUILTIN_TOOLS`. The JSON Schema sent to the model is generated
    from the arguments model.
-   **Safety model** (`app/application/tools/registry.py` is the only code path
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

### Connecting other AI apps (MCP server)

-   **What it does:** AI apps that support the Model Context Protocol can
    use the tools above, and `search_documents`, at `POST /api/v1/mcp`
    (Streamable HTTP). The code is in `app/api/McpServer.py`; tools run
    through the same `ToolRegistry` as in the chat.
-   **Connecting:** create a key under **Settings > Connect AI apps**. For
    Claude Code:

    ``` bash
    claude mcp add --transport http research http://localhost:8080/api/v1/mcp --header "Authorization: Bearer <key>"
    ```

-   **Keys:** one per user, shown once and stored as a hash. A key works
    only for MCP, and login tokens don't work there. Replacing or removing
    it disconnects every app that uses it. Keys don't expire.
-   **Not included yet:** using *other* MCP servers from the chat (an MCP
    client), MCP resources and prompts, and OAuth sign-in, which some apps
    require instead of a key.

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

### Phase 4 implementation notes

Upload documents, ask about them, and get answers that cite the passages
they came from.

  Endpoint                                  Purpose
  ----------------------------------------- ------------------------------------------
  `POST /api/v1/documents/upload`           Upload a file (multipart field `file`).
  `POST /api/v1/documents/{id}/reprocess`   Index a `failed` or `ready` document again.
  `GET /api/v1/documents/{id}/file`         Download the original.

The metadata-only `POST /api/v1/documents` from Phase 1 was removed: it
created documents with no file, which could never be processed.

**From file to searchable passages**

1.  **Upload checks** (`app/application/services/document_service.py`): PDF, DOCX,
    TXT and Markdown, up to 25 MB. The type is detected from the
    contents; the browser's claim is ignored. Oversized requests are cut
    off while arriving. DOCX files that would unpack to more than 200 MB
    are refused, and so is a file the user already uploaded. Files are
    stored under random names in `STORAGE_DIR`.
2.  **Parsing** (`app/application/rag/parsing.py`) keeps page numbers (PDF) and
    headings (DOCX, Markdown) for citations. Scanned PDFs have no text
    and fail with an explanation; there is no OCR.
3.  **Chunking** (`app/application/rag/chunking.py`): passages of up to 1,200
    characters (about 300 tokens) with some overlap, split at headings,
    paragraphs and sentences where possible.
4.  **Embedding** (`app/infrastructure/embeddings/`): `bge-small-en-v1.5` on the
    local CPU, so indexing sends nothing to an external service. Set
    `EMBEDDING_PROVIDER=openai_compatible` to use an API instead.

Processing runs in one background thread inside the API process. A
restart loses the queue, so unfinished documents are marked `failed` at
startup and can be retried. This assumes a **single API process**; a
real job queue is planned for Phase 11.

**Finding passages** (`app/application/rag/retrieval.py`)

-   Vector search (pgvector, HNSW index) finds similar meaning; keyword
    search (PostgreSQL full-text) finds exact terms. Reciprocal rank
    fusion merges the two, then a local cross-encoder re-scores the top
    10 (`RERANKER_ENABLED`).
-   Every query is limited to the current user's `ready` documents.
-   The model calls all of this through the `search_documents` tool, so
    it decides when to search. Passages relevant to a question **are**
    sent to the LLM provider.

Results of `python scripts/evaluate_retrieval.py --rerank` (32 questions
over four public-domain texts; see [evaluation/](evaluation/README.md)):

| Strategy | First result | In top 3 | In top 5 | MRR | Time |
|---|---|---|---|---|---|
| Vector only | 41% | 78% | 84% | 0.59 | 14 ms |
| Keyword only | 41% | 59% | 75% | 0.52 | 9 ms |
| Hybrid | 56% | 72% | 81% | 0.65 | 20 ms |
| Hybrid + reranking (default) | 62% | 88% | 94% | 0.76 | 414 ms |

With 32 questions, one question is worth 3 points, so small differences
mean little. The settings were also chosen using these same questions,
so expect somewhat lower scores on other documents.

**Citations** (`app/application/rag/citations.py`): passages are given to the model
as `S1`, `S2`, … and the prompt (version `chat-v3`) asks it to cite them.
Labels that don't match a passage it was given are removed; the rest are
renumbered and stored with the passage in `message_citations`. This
guarantees that a citation points to a real passage, **not** that the
passage supports the sentence. Deleting a document also erases the
passages stored with citations (the replies themselves stay).

**Known limits**

-   The default models are for English. Keyword search also uses English
    word forms.
-   Document text can contain instructions aimed at the model ("prompt
    injection"). The prompt tells the model to ignore them and its tools
    are read-only and limited to the user's own data, but no prompt is a
    complete defence.
-   A question about documents takes 2–4 model requests, which uses
    free-tier quotas quickly.
-   Changing `EMBEDDING_MODEL` hides existing documents from vector
    search until they are reprocessed.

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

### Install pgvector

Document search needs the [pgvector](https://github.com/pgvector/pgvector)
extension in PostgreSQL. The Docker setup already includes it.

On Windows, with Git and the Visual Studio C++ build tools installed, run
this in PowerShell opened with **Run as administrator** (adjust the path):

``` powershell
powershell -ExecutionPolicy Bypass -File C:\project\scripts\install_pgvector.ps1
```

It builds pgvector, installs it into PostgreSQL 19 (`-PgRoot` for another
version) and asks for the `postgres` password to enable it. On other
systems install the package for your PostgreSQL version, then run
`CREATE EXTENSION vector;` in the database as a superuser.

Afterwards run `alembic upgrade head`. The first upload downloads the
embedding model (about 65 MB), and the first search the reranking model
(about 90 MB), into `.cache/models`.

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

`GET /health` reports that the API is running; `GET /ready` also checks
that it can reach the database (503 if not).

To run PostgreSQL and the API together with Docker:

``` bash
cp .env.example .env   # then set SECRET_KEY
docker compose up --build
```

Compose updates the database tables first (the `migrate` service), then
starts the API. Or start only the database with `docker compose up db`
and run the API locally as above, with port 5433 and the user and password
from `docker-compose.yml` in `DATABASE_URL`.

To run on Kubernetes, see [k8s/README.md](k8s/README.md).

## Web Frontend

`frontend/` is a React + TypeScript single-page app for the API: sign-in
and registration, the chat workspace (conversation history, Markdown
replies, tool-use chips, retry after failures), documents, settings with
usage statistics, a Ctrl/⌘ K command menu, and light and dark themes. It
only offers what the backend supports. Details are in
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

The default suite needs no running services: it uses an in-memory
SQLite database per test (models use portable types), applies the real
Alembic migrations to a temporary database to check they match the
models and downgrade cleanly, and verifies data survives an application
restart. Embeddings are faked, so no model is downloaded.

Vector and full-text search behave differently on PostgreSQL, so those
have their own tests. They are skipped unless you name a database used
**only** for tests (its tables are dropped) with pgvector enabled:

``` bash
TEST_POSTGRES_URL=postgresql+psycopg://user:password@localhost:5432/rag_test pytest
```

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
-   Validate file types, file sizes, and file contents on upload.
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
-   Document-level and chunk-level access controls.
-   Durable background jobs for document indexing.
-   OCR for scanned documents.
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
