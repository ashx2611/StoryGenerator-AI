# FARMStack Copilot Instructions

## Architecture Overview

**FARMStack** is an interactive story generator using **F**astAPI (backend) + **R**eact (frontend) + **M**odels/LLMs. It generates branching choose-your-own-adventure stories via LLM, persists them in PostgreSQL, and serves them through a REST API.

### Data Flow
1. **Frontend** (`StoryGenerator.jsx`) → submits theme to `/api/stories/create`
2. **Backend** receives request, creates a `StoryJob`, starts background task
3. **LLM Task** (`StoryGenerator.generate_story()`) calls Ollama/LangChain to generate story tree
4. **Database** persists `Story` → `StoryNode` hierarchy (parent-child relationships via JSON `options`)
5. **Frontend** polls `/api/jobs/{job_id}` every 15s until `status=completed`, then fetches `/api/stories/{story_id}`
6. **Story Viewer** (`StoryLoader.jsx`) renders story tree with clickable choices

### Key Boundaries
- **Backend**: FastAPI + SQLAlchemy ORM + LangChain/Ollama integration
- **Frontend**: React Router SPA with axios for HTTP
- **Database**: PostgreSQL with SQLAlchemy models
- **LLM**: Local Ollama instance (model: `tinyllama`)

## Backend Conventions

### FastAPI Structure
- **Entry point**: `backend/main.py` — creates FastAPI app, sets CORS, includes routers
- **Routers**: Two separate routers in `routers/` — `story.py` (story CRUD + generation) and `job.py` (job status polling)
- **Middleware**: CORS configured via `settings.ALLOWED_ORIGINS` (comma-separated list in `.env`)
- **Database**: Session injected via `Depends(get_db)` from `db/database.py`

### Database Models

**Story** (`models/story.py`):
```python
Story(id, title, session_id, created_at)
  └─ nodes: List[StoryNode]  # one-to-many relationship
```

**StoryNode** (`models/story.py`):
```python
StoryNode(id, story_id, content, is_root, is_ending, is_winning, options[JSON])
  options: [{"text": "...", "node_id": 123}, ...]  # stored as JSON array
```

**StoryJob** (`models/job.py`):
```python
StoryJob(id, job_id[UUID], session_id, theme, status, story_id, error, created_at, completed_at)
  # status: "pending" → "processing" → "completed" or "failed"
```

### LLM Integration

**StoryGenerator** (`core/story_generator.py`):
- Uses **LangChain** + **Ollama** (not OpenAI yet)
- `_get_llm()`: Returns `ChatOllama(model="tinyllama", temperature=0.7)`
- `generate_story()`: Builds tree recursively via `_process_story_node()`
- Output format: `StoryLLMResponse` → Pydantic model with nested `StoryNodeLLM` structure
- Prompts: Defined in `core/prompts.py` (use `STORY_PROMPT` constant)

**Key Pattern**: LLM returns nested node structure; backend flattens it into DB via recursive processing.

### Session & Cookie Management
- Each user gets a unique `session_id` (UUID) via `Depends(get_session_id)` in `routers/story.py`
- Session cookie is httponly and persisted across requests for story tracking

## Frontend Conventions

### Component Structure
- **Routes**: Two main routes — `/` (StoryGenerator) and `/story/:id` (StoryLoader)
- **Components**: Modular, in `src/components/`
  - `StoryGenerator.jsx`: Theme input → story creation workflow
  - `StoryLoader.jsx`: Fetch & render story tree
  - `ThemeInput.jsx`: Form for theme selection
  - `LoadingStatus.jsx`: Displays generation progress
  - `StoryGame.jsx`: Story playback logic

### Polling Pattern
```javascript
// StoryGenerator.jsx polls job status every 15s
if (jobId && jobStatus === "processing") {
  pollInterval = setInterval(() => pollJobStatus(jobId), 15000)
}
```
When `status === "completed"`, redirects to `/story/{story_id}`.

### Axios Configuration
- **CORS**: `axios.defaults.withCredentials = true` (sends cookies)
- **Base URL**: Defined as `/api` in `src/util.js` → `API_BASE_URL`
- All requests: `${API_BASE_URL}/stories/...` or `${API_BASE_URL}/jobs/...`

### State Management
Uses React hooks (`useState`, `useEffect`) locally in components. No Redux/Context yet.

## Configuration & Environment

### Backend `.env`
```
API_PREFIX=/api
DEBUG=false
ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000
OPENAI_API_KEY=<not used yet, for future>
DATABASE_URL=postgresql://user:pass@localhost/farmstack
```

### Settings Class
`core/config.py` uses Pydantic `BaseSettings` — auto-loads from `.env` with validation.

## Development Workflows

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload  # Hot reload on file changes
```
API docs: `http://localhost:8000/docs` (Swagger UI)

### Frontend
```bash
cd frontend
npm install
npm run dev  # Vite dev server on :5173
npm run build  # Production build
npm run lint
```

### Database Setup
- Ollama must be running: `ollama run tinyllama`
- Tables auto-created on app startup via `create_tables()` in `main.py`
- Use `DATABASE_URL` to target PostgreSQL instance

## Common Patterns to Follow

1. **Request-Response Workflow**: Always wrap async work in `StoryJob` to decouple from HTTP request lifecycle
2. **Recursive Node Processing**: When traversing story trees, use depth-first recursion (see `_process_story_node`)
3. **Error Propagation**: Capture LLM errors in job, store error message in DB for frontend polling
4. **JSON Storage**: Story options stored as JSON in `StoryNode.options` — parse/validate with Pydantic on retrieval
5. **Type Safety**: Use Pydantic schemas for both API validation (`schemas/`) and LLM parsing (`core/models.py`)

## Known Gotchas

- **Ollama Model**: Ensure `tinyllama` is pulled locally; OpenAI integration not implemented
- **Database Init**: `create_tables()` must run before any queries (happens in `main.py`)
- **CORS Origins**: Must include frontend URL in `ALLOWED_ORIGINS`, or browser blocks requests
- **Background Tasks**: Story generation runs in background; frontend must poll for completion
- **Session Tracking**: `session_id` cookie persists user context; ensure httponly flag set correctly
