# Layered Architecture Reference

The structure this project's backend is based on, how our folders map to
it, and the interfaces that connect the layers. For setup and features,
see [README.md](README.md).

## Reference structure

```text
project-api/
├── app/
│   ├── main.py                  # FastAPI app factory, middleware, exception handlers
│   ├── api/
│   │   ├── routers.py           # Registers all versioned routers
│   │   ├── Dependencies.py      # DI factory functions for all services/repos
│   │   ├── ExceptionHandlers.py # Global exception handlers
│   │   └── v1/                  # One controller file per resource
│   ├── application/
│   │   └── services/            # Business logic layer
│   ├── domain/
│   │   ├── entities/            # SQLAlchemy ORM models
│   │   ├── dtos/                # Pydantic request/response models
│   │   ├── interfaces/          # Abstract repository contracts (ABCs)
│   │   ├── exceptions/          # ApplicationException
│   │   └── enum/                # Domain enumerations
│   ├── infrastructure/
│   │   ├── database/            # Sync & async SQLAlchemy session factories
│   │   ├── persistence/         # Concrete repository implementations
│   │   ├── mappers/             # Entity <-> DTO mappers
│   │   ├── llm/                 # Azure LLM client
│   │   ├── vectorstore/         # Azure AI Search client
│   │   ├── email/               # Microsoft Graph email client
│   │   └── listeners/           # PostgreSQL NOTIFY listener (prompt evaluation)
│   ├── middleware/
│   │   └── AuthMiddleware.py    # JWT Bearer token validation
│   ├── shared/
│   │   ├── cache/               # Async LRU cache with TTL
│   │   ├── constants/           # SQL query strings, env constants, templates
│   │   ├── utils/               # Calculation, parsing, time, validation helpers
│   │   └── mailTemplate/        # HTML email templates
│   └── core/
│       └── Config.py            # pydantic-settings configuration
├── tests/                       # Mirrors app/ structure
├── .github/workflows/           # GitHub Actions CI/CD pipelines
├── requirements.txt
├── pytest.ini
└── RELEASE_NOTES.md
```

## How a request flows

Each layer calls the next one through an interface:

```text
Controller          app/api/v1/auth.py
  calls IAuthService         app/application/interfaces/
Service             AuthService, app/application/services/
  calls IUserRepository      app/domain/interfaces/
Repository          UserRepository, app/infrastructure/persistence/
  runs SQL on PostgreSQL
```

`app/api/Dependencies.py` is the one place that knows which class stands
behind each interface.

## Differences in this project

| Reference | Here |
|---|---|
| `infrastructure/llm/` (Azure) | Any OpenAI-compatible API; Groq by default |
| `infrastructure/vectorstore/` (Azure AI Search) | PostgreSQL with pgvector |
| `infrastructure/database/` (sync and async) | Sync only |
| `email/`, `listeners/`, `cache/`, `mailTemplate/` | Not present: no such features |
| `.github/workflows/`, `RELEASE_NOTES.md` | Not present yet |
| `domain/interfaces/` (repositories) | Same, plus AI models and file storage |
| - | Added `application/interfaces/` for service contracts |
| - | Added `application/tools/`, `application/rag/`, `application/llm/` |
| - | Added `infrastructure/embeddings/`, `infrastructure/storage/` |

## Interfaces

An interface says *what* can be done, not *how*. Interface names start
with `I`; the class that implements one inherits from it, and Python
refuses to create a class that is missing a method.

### Services (`app/application/interfaces/`)

| Interface | Implementation | Responsible for |
|---|---|---|
| `IAuthService` | `AuthService` | Accounts and login |
| `IChatService` | `ChatService` | Chat sessions and messages |
| `IAssistantService` | `AssistantService` | Answering questions |
| `IDocumentService` | `DocumentService` | Uploading and managing documents |
| `IUsageService` | `UsageService` | Model usage and cost |
| `IIngestionService` | `IngestionService` | Indexing one document |
| `IIngestionQueue` | `IngestionQueue` | Running indexing in the background |

They are here rather than in `domain/interfaces/` because some mention
application types, and the domain must not depend on the application.

### Repositories (`app/domain/interfaces/`)

| Interface | Implementation | Responsible for |
|---|---|---|
| `IUserRepository` | `UserRepository` | Accounts |
| `IChatRepository` | `ChatRepository` | Chats, messages, citations |
| `IDocumentRepository` | `DocumentRepository` | Documents and their processing status |
| `IChunkRepository` | `ChunkRepository` | Passages, vector and keyword search |
| `IUsageRepository` | `UsageRepository` | Model usage and tool-call log |

### AI models and files (`app/domain/interfaces/`)

| Interface | Implementation | Responsible for |
|---|---|---|
| `ILLMProvider` | `OpenAICompatibleProvider`, `FakeLLMProvider` (tests) | Writing answers |
| `IEmbeddingProvider` | `LocalEmbeddingProvider`, `OpenAICompatibleEmbeddingProvider`, `FakeEmbeddingProvider` (tests) | Turning text into vectors |
| `IReranker` | `LocalReranker` | Re-scoring search results |
| `IFileStorage` | `LocalFileStorage` | Keeping uploaded files |

### Example: registering an account

```python
# app/api/v1/auth.py: the controller knows only IAuthService
Service = Annotated[IAuthService, Depends(get_auth_service)]

@router.post("/register")
def register(data: UserCreate, service: Service) -> UserRead:
    return service.register(data)

# app/application/services/auth_service.py: knows only IUserRepository
class AuthService(IAuthService):
    def __init__(self, db: Session, users: IUserRepository): ...

# app/infrastructure/persistence/user_repository.py: the SQL
class UserRepository(IUserRepository):
    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

# app/api/Dependencies.py: connects them
def get_auth_service(db: DbSession) -> IAuthService:
    return AuthService(db, UserRepository(db))
```

To replace an implementation, write a new class that implements the same
interface and change `Dependencies.py`. The callers stay the same.
