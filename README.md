# Traveldo

AI-powered travel itinerary planner with a terminal-style chat interface.
Tell it where you want to go and it builds a personalized day-by-day itinerary.

---

## Stack

| Layer     | Technology                                      |
|-----------|-------------------------------------------------|
| Frontend  | React 18, Vite, CSS Modules                     |
| Backend   | Python, FastAPI, uvicorn                        |
| AI        | LangGraph, Anthropic Claude (claude-sonnet-4-6) |
| Streaming | Server-Sent Events (SSE)                        |

---

## Prerequisites

- Node.js >= 18
- Python >= 3.11
- An Anthropic API key

---

## Project structure

```
traveldo/
├── backend/
│   ├── app/
│   │   ├── main.py              FastAPI app + CORS
│   │   ├── api/routes.py        /api/chat, /api/chat/stream, /api/health
│   │   ├── models/schemas.py    Pydantic request/response models
│   │   └── graph/
│   │       ├── state.py         TravelState TypedDict
│   │       ├── nodes.py         LangGraph node functions
│   │       └── itinerary_graph.py  Compiled graph (singleton)
│   ├── tests/
│   │   ├── unit/                Schemas, nodes, graph unit tests
│   │   └── integration/         API endpoint tests
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── pytest.ini
└── frontend/
    ├── src/
    │   ├── components/          ChatInterface, MessageBubble, InputBar, TypingIndicator
    │   ├── hooks/useChat.js     Chat state management
    │   ├── api/chat.js          SSE streaming client
    │   └── __tests__/           Component, hook, and API tests
    ├── package.json
    └── vite.config.js
```

---

## Setup

### 1. Clone and enter the project

```bash
git clone <repo-url>
cd traveldo
```

### 2. Backend

```bash
cd backend

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install runtime dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Open .env and set ANTHROPIC_API_KEY=your_key_here
```

### 3. Frontend

```bash
cd frontend
npm install
```

---

## Running the app

Open two terminals.

**Terminal 1 — backend:**

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`.

**Terminal 2 — frontend:**

```bash
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser.

The Vite dev server proxies all `/api/*` requests to the backend, so no CORS configuration is needed during development.

---

## Running tests

### Backend

```bash
cd backend
source .venv/bin/activate

# Install dev dependencies (includes pytest)
pip install -r requirements-dev.txt

# Run all tests
pytest

# Run with verbose output
pytest -v

# Run unit tests only
pytest tests/unit/

# Run integration tests only
pytest tests/integration/

# Run a specific test file
pytest tests/unit/test_nodes.py

# Run a specific test by name
pytest -k "test_classify_intent"

# Run with coverage report
pytest --cov=app --cov-report=term-missing
```

### Frontend

```bash
cd frontend

# Watch mode (re-runs on file change — use during development)
npm test

# Single run (use in CI)
npm run test:run

# With coverage report
npm run test:coverage

# Run a specific test file
npx vitest run src/__tests__/components/InputBar.test.jsx

# Run tests matching a name pattern
npx vitest run -t "sends message"
```

---

## API reference

### `GET /api/health`

Returns service status.

```json
{ "status": "ok", "service": "traveldo" }
```

---

### `POST /api/chat`

Send a message and receive a complete response.

**Request:**
```json
{
  "message": "2 weeks in Japan, love food and hiking",
  "session_id": "unique-session-id"
}
```

**Response:**
```json
{
  "response": "Day 1: Arrive in Tokyo...",
  "session_id": "unique-session-id"
}
```

---

### `POST /api/chat/stream`

Same request body as `/api/chat`. Returns a `text/event-stream` response for token-by-token streaming.

**Event types:**

```
data: {"type": "token",  "content": "Day 1: "}
data: {"type": "token",  "content": "Tokyo"}
data: {"type": "done",   "content": ""}
data: {"type": "error",  "content": "error message"}
```

The `session_id` is used as the LangGraph thread ID, so conversation context (preferences, prior itinerary) is preserved across turns within the same session.

---

## Environment variables

| Variable          | Required | Default                   | Description                        |
|-------------------|----------|---------------------------|------------------------------------|
| `ANTHROPIC_API_KEY` | Yes    | —                         | Your Anthropic API key             |
| `ALLOWED_ORIGINS`   | No     | `http://localhost:5173`   | Comma-separated CORS origins       |

---

## Development notes

- **New session** button in the UI generates a fresh `session_id`, clearing conversation memory.
- LangGraph `MemorySaver` keeps state in-memory — restarting the backend clears all sessions.
- The frontend proxies `/api` to `http://localhost:8000` via Vite's dev server config. For production, configure a reverse proxy (nginx, Caddy, etc.) accordingly.
- All text colors meet WCAG AA contrast (4.5:1 minimum) against the dark background.
