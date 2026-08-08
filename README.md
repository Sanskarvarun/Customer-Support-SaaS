# SupportFlow AI

> **AI-powered customer support for modern commerce**

SupportFlow AI is a production-quality, full-stack customer support agent built to demonstrate real-world AI engineering: RAG, LLM tool/function calling, role-based auth, order management, and admin analytics.

---

## ✨ Features

| Category | Features |
|---|---|
| **AI Chat** | Agentic LLM with tool calling, multi-turn context, typing indicators |
| **RAG** | Knowledge base search with source citations |
| **Orders** | Tracking, cancellation (with confirmation), return requests, refund status |
| **Tickets** | Ticket creation, classification, escalation to human agents |
| **Sentiment** | Automatic sentiment analysis on customer messages |
| **Auth** | JWT authentication, role-based access (customer/admin) |
| **Admin** | Dashboard, analytics, conversation inspection, ticket management |
| **Security** | Backend-enforced authorization, prompt injection resistance |

---

## 🏗️ Architecture

```mermaid
flowchart TB
    subgraph Frontend ["React + Vite + TypeScript"]
        UI[Chat / Orders / Tickets / Admin Pages]
        Auth[AuthContext + JWT]
    end

    subgraph Backend ["FastAPI + Python"]
        API[REST API Endpoints]
        Agent[AI Agent Orchestrator]
        Tools[Business Logic Tools]
        RAG[RAG Pipeline]
    end

    subgraph Data ["Data Layer"]
        PG[(PostgreSQL)]
        VDB[(ChromaDB)]
    end

    subgraph AI ["AI Layer"]
        LLM[LLM Provider\nOpenAI / Anthropic / Gemini]
        Embed[Embedding Model]
    end

    UI --> API
    API --> Agent
    Agent --> LLM
    Agent --> Tools
    Agent --> RAG
    Tools --> PG
    RAG --> VDB
    RAG --> Embed
```

---

## 🤖 How the AI Agent Works

```
User Message → Auth Check → Load Conversation Context
↓
AI Agent (agent.py)
↓
LLM: Determine intent + choose tool
↓
[Tool calls executed server-side]
  ├─ search_knowledge_base()   → ChromaDB → citations
  ├─ track_order()             → PostgreSQL + ownership check
  ├─ cancel_order()            → eligibility + confirmation required
  ├─ create_return_request()   → business logic validation
  ├─ check_refund_status()     → payment record lookup
  └─ create_support_ticket()   → ticket creation
↓
Generate final response with citations
↓
Sentiment + category classification (structured output)
↓
Save messages → Return response
```

**Key principle**: The LLM never directly touches the database. It calls tools; tools enforce all authorization and business logic.

---

## 📚 How RAG Works

```
knowledge_base/*.md
↓
Text extraction + section detection
↓
Chunking (500 tokens, 50 token overlap)
↓
Embedding generation (OpenAI text-embedding-3-small)
↓
ChromaDB persistent vector store
↓
Query → embed → cosine similarity search → top-3 chunks
↓
Context injected into LLM prompt + citations returned to frontend
```

---

## 🔧 Tech Stack

**Frontend**: React 18 · Vite · TypeScript · Tailwind CSS · Lucide React · Recharts · React Router

**Backend**: FastAPI · SQLAlchemy 2.x (async) · Alembic · Pydantic · JWT (python-jose) · bcrypt

**Database**: PostgreSQL 15

**AI**: OpenAI GPT-4o-mini (configurable) · text-embedding-3-small

**Vector DB**: ChromaDB (local, persistent)

**Infrastructure**: Docker · Docker Compose · Nginx

---

## 🔐 Security Model

- **Authentication**: JWT bearer tokens on all protected endpoints
- **Authorization**: Every order/return/ticket tool re-validates `resource.user_id == current_user.id`
- **Prompt injection**: System prompt instructs refusal; backend tools never trust LLM claims about identity
- **No secrets in code**: All configuration via environment variables
- **Error handling**: Internal errors logged server-side, never exposed to clients
- **Admin routes**: Separate middleware checks `role == "admin"` before any admin endpoint

---

## 🗄️ Database Schema

```
users
  ├── orders ──── order_items ──── products
  │          └── payments
  ├── conversations ──── messages
  ├── support_tickets
  └── return_requests ──── orders
```

---

## 🚀 Local Installation

### Prerequisites
- Node.js 20+
- Python 3.11+
- PostgreSQL 15+

### 1. Clone and set up

```bash
git clone https://github.com/youruser/supportflow-ai
cd supportflow-ai
```

### 2. Backend setup

```bash
cd backend
cp .env.example .env
# Edit .env with your API key and database URL

pip install -r requirements.txt

# Create database tables
python -m app.db.seed

# Ingest knowledge base
python -m app.rag.ingestion ./knowledge_base

# Start backend
uvicorn app.main:app --reload
```

### 3. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

### 4. Access

| URL | Service |
|---|---|
| http://localhost:5173 | Frontend |
| http://localhost:8000/api/docs | API Documentation |

---

## 🐳 Docker Setup

```bash
# Copy and configure environment
cp backend/.env.example backend/.env
# Set LLM_API_KEY and JWT_SECRET in backend/.env

# Start all services
docker compose up --build

# Access at http://localhost:3000
```

---

## 🔑 Environment Variables

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `JWT_SECRET` | JWT signing secret (min 32 chars) |
| `JWT_ALGORITHM` | JWT algorithm (HS256) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token expiry (default: 60) |
| `LLM_PROVIDER` | `openai` \| `anthropic` \| `gemini` |
| `LLM_API_KEY` | API key for LLM provider |
| `LLM_MODEL` | Model name (e.g., `gpt-4o-mini`) |
| `EMBEDDING_PROVIDER` | `openai` \| `sentence-transformers` |
| `EMBEDDING_MODEL` | Embedding model name |
| `CHROMA_PATH` | Path to ChromaDB storage |
| `FRONTEND_URL` | Frontend URL for CORS |

---

## 👤 Demo Accounts

| Role | Email | Password |
|---|---|---|
| Customer | demo@supportflow.ai | Demo1234! |
| Admin | admin@supportflow.ai | Admin1234! |

> ⚠️ Development-only credentials. The seed script will not run in production unless explicitly invoked.

---

## 🧪 Testing

```bash
cd backend
pip install aiosqlite pytest pytest-asyncio
pytest tests/ -v
```

Tests cover:
- Auth (register, login, invalid credentials, JWT)
- Order ownership enforcement (User A cannot access User B's orders)
- Cancellation eligibility (status checks)
- Return eligibility (window checks)
- Ticket scoping (customers see only their tickets)
- Admin authorization (customers cannot access admin routes)

---

## 📡 API Documentation

Interactive API docs available at: `http://localhost:8000/api/docs`

Key endpoints:

```
POST /api/auth/register
POST /api/auth/login
GET  /api/auth/me

POST /api/chat/message
GET  /api/chat/conversations
GET  /api/chat/conversations/{id}/messages

GET  /api/orders
GET  /api/orders/{order_number}

GET  /api/tickets
POST /api/tickets

GET  /api/admin/analytics         # Admin only
GET  /api/admin/conversations     # Admin only
GET  /api/admin/tickets           # Admin only
PATCH /api/admin/tickets/{id}/status  # Admin only
```

---

## 📁 Project Structure

```
supportflow-ai/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI route handlers
│   │   ├── models/       # SQLAlchemy models
│   │   ├── schemas/      # Pydantic schemas
│   │   ├── services/     # Auth service & JWT deps
│   │   ├── ai/           # Agent, LLM provider, tools, prompts
│   │   ├── rag/          # Ingestion, embeddings, retriever, vector store
│   │   ├── core/         # Config, security
│   │   └── db/           # Session, seed script
│   ├── knowledge_base/   # Markdown policy documents
│   ├── tests/            # pytest test suite
│   └── alembic/          # Migrations
├── frontend/
│   └── src/
│       ├── components/   # Reusable UI components
│       ├── pages/        # Route-level page components
│       ├── services/     # API service layer
│       ├── context/      # AuthContext
│       ├── types/        # TypeScript type definitions
│       └── utils/        # Formatters and helpers
└── docker-compose.yml
```

---

## 🔮 Future Improvements

- [ ] Real-time streaming responses (SSE)
- [ ] Email notifications for ticket updates
- [ ] Multi-language support
- [ ] PDF document ingestion for RAG
- [ ] Voice input support
- [ ] Webhook integrations (Slack, email)
- [ ] Multi-tenant SaaS mode
- [ ] A/B testing for AI prompts
- [ ] Advanced analytics with time-series data
- [ ] Agent memory with conversation summarization

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.
