# Retail AI Assistant

A production-ready, agentic AI system that simulates two distinct retail roles: a **Personal Shopper** and a **Customer Support Assistant**. Powered by **Groq (Llama 3.3 70B)** and orchestrated with **LangGraph**.

---

## 🚀 Key Features

| Feature | Description |
|---|---|
| **Dual-Role Intelligence** | Personal Shopper (product discovery, style recommendations) + Customer Support (returns, refunds, policy) |
| **Strict Role Isolation** | Dynamic tool binding — Shopper sees only inventory tools, Support sees only order/policy tools |
| **Multi-Currency** | Accepts prices in USD and Indian Rupees (₹, INR, Rs) — auto-converts to USD |
| **Error Recovery** | XML salvage parser for Llama 3.3's formatting quirks + retry with exponential backoff |
| **Streaming Output** | Real-time response display with `[searching...]` indicator during tool calls |
| **Rate Limit Handling** | Automatic 429 retry with exponential backoff (2s → 4s → 8s) |

---

## 🛠️ Prerequisites

- **Python 3.10+** (tested with 3.13)
- **[uv](https://docs.astral.sh/uv/)** (recommended) or `pip`
- **Groq API Key** — Get one free at [console.groq.com](https://console.groq.com)

---

## ⚡ Quick Start

### 1. Clone the repository

```bash
git clone <repo-url>
mkdir project
cd project
```

### 2. Create the environment file

Create a `.env` file in the project root:

```env
GROQ_API_KEY=gsk_your_api_key_here
MODEL_NAME=llama-3.3-70b-versatile
```

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | ✅ Yes | — | Your Groq API key (starts with `gsk_`) |
| `MODEL_NAME` | No | `llama-3.3-70b-versatile` | Groq model to use |

### 3. Install dependencies

**Using `uv` (recommended):**
```bash
uv sync
```

** Initialize the project:**
```bash
uv init
```

**Using `pip`:**
```bash
pip install -r requirements.txt
```

** install new dependencies:**
```bash
uv add <package-name>
```

### 4. Run the assistant

```bash
uv run main.py
```

Or with pip:
```bash
python main.py
```

---

## 💻 Usage

### Mode Selection
On startup, you'll be asked to select a mode:

| Mode | Description |
|---|---|
| `1` — Personal Shopper | Only product search and recommendations |
| `2` — Customer Support | Only order lookups and return evaluations |
| `3` — Auto-Detect (AI) | AI classifies your intent automatically |

### CLI Commands

| Command | Action |
|---|---|
| `1`–`4` | Run a pre-defined demo query |
| `clear` | Reset conversation history and switch modes |
| `quit` / `exit` | Close the application |

### Example Queries

**Shopping:**
```
I need a modest evening gown under $300 in size 8.
Show me formal dresses under ₹15000 in size 10.
```

**Support:**
```
Can I return order O0022?
Order O0100 — status/return evaluation.
```

---

## 🏗️ Architecture

The system uses a **LangGraph StateGraph** with a ReAct-style reasoning loop:

```
┌───────┐     ┌────────┐     ┌───────┐     ┌───────┐
│ START │────▶│ Router │────▶│ Agent │────▶│ Tools │
└───────┘     └────────┘     └───┬───┘     └───┬───┘
                                 │             │
                                 │◀────────────┘
                                 │
                              ┌──▼──┐
                              │ END │
                              └─────┘
```

1. **Router Node** — Classifies intent (`shopping` or `support`) via keyword matching
2. **Agent Node** — LLM reasoning with role-specific tools and system prompt
3. **Tool Node** — Executes deterministic tools and returns results to the agent

### Tools

| Tool | Role | Description |
|---|---|---|
| `search_products` | Shopper | Multi-filter inventory search (size, price, tags, sale) |
| `get_product` | Shopper | Detailed product lookup by ID |
| `get_order` | Support | Order lookup by order ID |
| `evaluate_return` | Support | Automated return policy evaluation |

### Project Structure

```
project/
├── main.py                    # CLI entry point (streaming)
├── .env                       # API key configuration
├── requirements.txt           # Python dependencies
├── pyproject.toml             # Project metadata
├── architecture.md            # Detailed architecture document
├── app/
│   ├── agent/
│   │   ├── graph.py           # LangGraph state machine + error recovery
│   │   ├── prompts.py         # System prompt with strict tool-call rules
│   │   ├── router.py          # Intent classification (keyword-based)
│   │   └── state.py           # AgentState TypedDict
│   ├── models/
│   │   ├── schemas.py         # Pydantic tool input schemas
│   │   ├── product.py         # Product data model
│   │   └── order.py           # Order data model
│   ├── services/
│   │   ├── inventory_service.py  # Product search + ranking
│   │   ├── order_service.py      # Order lookup
│   │   └── policy_service.py     # Return policy engine
│   ├── tools/
│   │   └── agent_tools.py     # Tool definitions + parameter coercion
│   ├── utils/
│   │   ├── logger.py          # Colored console + rotating file logger
│   │   └── ranking.py         # Product ranking algorithm
│   ├── data/
│   │   ├── product_inventory.csv  # 64 products with sizes, prices, tags
│   │   ├── orders.csv             # Customer order history
│   │   └── policy.txt             # Return/refund policy document
│   └── config.py              # Pydantic settings (env vars + defaults)
└── app.log                    # Runtime log file (auto-generated)
```

---

## 🔧 Configuration

All settings are in `app/config.py` and can be overridden via `.env`:

| Setting | Default | Description |
|---|---|---|
| `GROQ_API_KEY` | (required) | Groq API key |
| `MODEL_NAME` | `llama-3.3-70b-versatile` | LLM model |
| `TEMPERATURE` | `0.0` | LLM temperature (0 = deterministic) |
| `DEFAULT_RETURN_WINDOW` | `14` days | Standard return window |
| `SALE_RETURN_WINDOW` | `7` days | Sale item return window |
| `NOCTURNE_RETURN_WINDOW` | `21` days | Extended window for Nocturne brand |

---

## 🛡️ Error Handling

The system handles three categories of errors:

| Error | Handling |
|---|---|
| **400 — Malformed tool call** | XML salvage parser extracts valid JSON from Llama 3.3's `<function>` tags |
| **429 — Rate limit** | Exponential backoff: 2s → 4s → 8s (3 retries) |
| **Tool parameter mismatch** | Defensive coercion for price (string→float, INR→USD), tags (string→list), and booleans |

---

## 📝 Logging

- **Console**: Color-coded output via `colorama` (green=info, yellow=warning, red=error)
- **File**: `app.log` — rotated at 1MB, keeps 3 backups
- **Format**: `timestamp - module - level - [file:line] - message`

---

## 📄 License

Internal Production Release v1.0
