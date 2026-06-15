# 🏪 Retail Demand & Fulfillment Intelligence Platform — Chatbot

An AI-powered chatbot that answers natural language questions about products,
inventory, orders, and shipments by querying a PostgreSQL Data Warehouse.

## 🏗 Project Structure

```
retail_chatbot/
│
├── main.py                    ← FastAPI app entry point (run this)
├── requirements.txt           ← Python dependencies
├── .env.example               ← Template for environment variables
├── .env                       ← Your actual secrets (never commit!)
├── schema.sql                 ← PostgreSQL table definitions
├── test_agent.py              ← Quick test script (run before server)
├── examples.py                ← Example API requests
│
└── app/
    ├── __init__.py
    ├── config.py              ← Settings loaded from .env
    ├── database.py            ← PostgreSQL + LangChain SQLDatabase
    ├── agent.py               ← LangChain SQL Agent (core AI logic)
    ├── models.py              ← Pydantic request/response models
    │
    └── routes/
        ├── __init__.py
        └── chat.py            ← FastAPI routes: /chat, /health, /examples
```

## ⚡ Quick Start

### 1. Clone / Create Project Folder
```bash
mkdir retail_chatbot && cd retail_chatbot
```

### 2. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables
```bash
cp .env.example .env
# Edit .env with your PostgreSQL credentials and OpenAI API key
```

### 5. Create Database Tables
```bash
psql -U postgres -d retail_dw -f schema.sql
```

### 6. Test Everything Works
```bash
python test_agent.py
```

### 7. Start the Server
```bash
uvicorn main:app --reload --port 8000
```

### 8. Open API Docs
Visit: http://localhost:8000/docs

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat` | Send a question, get an AI answer |
| GET | `/api/health` | Check DB and agent status |
| GET | `/api/examples` | Get example questions |
| GET | `/docs` | Interactive API documentation |

---

## 💬 Example Questions

**Inventory:**
- "Is product SKU-123 available?"
- "How many units of product XYZ are in stock?"
- "Show all products below their reorder point"
- "Show inventory by warehouse"

**Orders & Shipments:**
- "What is the status of order ORD-456?"
- "When will order ORD-789 arrive?"
- "Show all delayed orders"

**Sales Analytics:**
- "Show top 10 best-selling products"
- "Which category generates the most revenue?"

---

## 🔌 React Frontend Integration

```javascript
// In your React component:
const askChatbot = async (question) => {
  const response = await fetch('http://localhost:8000/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message: question,
      session_id: 'user-' + userId,  // unique per user
    }),
  });
  const data = await response.json();
  return data.answer;
};
```

---

## 🧠 How It Works

```
User Question
    ↓
FastAPI POST /api/chat
    ↓
LangChain SQL Agent
    ↓
  [Reads DB schema]
  [Generates SQL with GPT-4o]
  [Executes SQL on PostgreSQL]
  [Formats result in plain English]
    ↓
JSON Response → Frontend
```

---

## 🛠 Troubleshooting

| Problem | Solution |
|---------|----------|
| `Connection refused` | Is PostgreSQL running? Check DB_HOST/PORT in .env |
| `Authentication failed` | Check DB_USER/DB_PASSWORD in .env |
| `OpenAI API error` | Check OPENAI_API_KEY in .env |
| `Table not found` | Run schema.sql first |
| `Slow first response` | Normal — agent loads schema on first run |

---

## 📝 Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key | `sk-...` |
| `DB_HOST` | PostgreSQL host | `localhost` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `DB_NAME` | Database name | `retail_dw` |
| `DB_USER` | DB username | `postgres` |
| `DB_PASSWORD` | DB password | `secret` |
| `LLM_MODEL` | OpenAI model | `gpt-4o` |
| `LLM_TEMPERATURE` | 0=deterministic | `0` |
