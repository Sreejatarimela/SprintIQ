# SprintIQ — Mini AI Scrum Assistant

An AI-powered Agile project-management web application for small software teams. Combine standard Scrum/Kanban workflows with an AI Scrum Assistant that can generate structured Epics/Stories/Subtasks for human review, search existing tasks with PostgreSQL `pg_trgm`, detect potential duplicates, and propose status updates that require explicit user confirmation.

---

## Architecture

```mermaid
flowchart LR
    User["User Browser"] -->|"React + Tailwind (Vercel)"| Frontend["Frontend SPA"]
    Frontend -->|"REST + JWT (Axios)"| Backend["FastAPI Backend (Render)"]
    Backend -->|"SQLAlchemy + Alembic"| DB["PostgreSQL + pg_trgm (Neon)"]
    Backend -->|"LangChain + Tool Calling"| Agent["Single Scrum AI Agent"]
    Agent -->|"Gemini API"| Gemini["Google Gemini"]
    Agent -->|"Project-Scoped Tools"| Tools["search_backlog / check_duplicates / generate_backlog_items / update_task_status"]
    Tools -->|"Read / Propose Only"| DB
```

### Key Safety & Engineering Guarantees
- **Human-in-the-loop**: AI backlog generation (`generate_backlog_items`) and status updates (`update_task_status`) only return proposals; database writes happen only via `save-backlog` and `confirm-status`.
- **Server-side scoping**: Agent tools receive `project_id` and `current_user` strictly from the authenticated FastAPI request, never from model output.
- **Bounded execution & quota protection**: Agent tool calls are capped at `MAX_TOOL_STEPS = 5`, and AI endpoints enforce per-user sliding-window rate limiting.

---

## Local Setup

### Prerequisites
- Python 3.12+
- Node.js 18+
- PostgreSQL 15+ (or Docker Compose)

### 1. Database Setup
Start PostgreSQL (or run `docker compose up -d`) and create `ai_scrum_db` and `ai_scrum_test_db`:
```bash
createdb ai_scrum_db
createdb ai_scrum_test_db
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit backend/.env with your DATABASE_URL, TEST_DATABASE_URL, JWT_SECRET, and GEMINI_API_KEY
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
Open `http://localhost:5173`.

---

## API Reference

### Health & Auth
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check |
| `POST` | `/api/auth/register` | Register user & return JWT |
| `POST` | `/api/auth/login` | Login & return JWT |
| `GET` | `/api/auth/me` | Get current authenticated user |

### Projects & Members
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/projects` | List projects for current user |
| `POST` | `/api/projects` | Create a new project |
| `GET` | `/api/projects/{project_id}` | Get project details & members |
| `PATCH` | `/api/projects/{project_id}` | Update project (Owner) |
| `DELETE` | `/api/projects/{project_id}` | Delete project (Owner) |
| `POST` | `/api/projects/{project_id}/members` | Add member by email (Owner) |

### Backlog & Search
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/projects/{project_id}/backlog` | List Epics, Stories, and Subtasks |
| `GET` | `/api/projects/{project_id}/backlog/search` | Fuzzy `pg_trgm` search & filters (`q`, `status`, `priority`, `assigned_to_me`) |
| `POST` | `/api/projects/{project_id}/epics` | Create Epic |
| `PATCH` | `/api/projects/{project_id}/epics/{epic_id}` | Update Epic |
| `DELETE` | `/api/projects/{project_id}/epics/{epic_id}` | Delete Epic |
| `POST` | `/api/projects/{project_id}/epics/{epic_id}/stories` | Create Story |
| `PATCH` | `/api/projects/{project_id}/stories/{story_id}` | Update Story |
| `DELETE` | `/api/projects/{project_id}/stories/{story_id}` | Delete Story |
| `POST` | `/api/projects/{project_id}/stories/{story_id}/subtasks` | Create Subtask |
| `PATCH` | `/api/projects/{project_id}/subtasks/{subtask_id}` | Update Subtask |
| `DELETE` | `/api/projects/{project_id}/subtasks/{subtask_id}` | Delete Subtask |

### AI & Scrum Agent
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/projects/{project_id}/ai/generate-backlog` | Propose Epics/Stories/Subtasks from description (rate-limited) |
| `POST` | `/api/projects/{project_id}/ai/save-backlog` | Save user-approved backlog items |
| `POST` | `/api/projects/{project_id}/ai/chat` | Chat with the single Scrum AI agent (rate-limited, max 5 tool steps) |
| `POST` | `/api/projects/{project_id}/ai/confirm-status` | Persist an agent-proposed task status change |
| `POST` | `/api/projects/{project_id}/ai/check-duplicates` | Check for similar/duplicate tasks using `pg_trgm` |

---

## Running Tests

Run the full backend test suite against `TEST_DATABASE_URL` (`ai_scrum_test_db`):
```bash
cd backend
.\venv\Scripts\python.exe -m pytest tests -v
```
All Gemini LLM calls are mocked in tests; PostgreSQL (`pg_trgm` enabled) is used for real database integration tests.
