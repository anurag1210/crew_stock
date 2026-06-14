# FinStock Agent 📈

> A multi-agent AI system that researches, analyses, and writes institutional-grade stock reports in seconds — powered by CrewAI, live market data, and real-time news.

Ask it about any publicly traded stock and two specialised AI agents collaborate: a **Senior Market Analyst** that gathers live financial data and news, and a **Financial Content Writer** that synthesises everything into a publication-ready report.

---

## What It Does

Enter a stock ticker — **AAPL**, **TCS**, **NVDA**, **TSLA** — and FinStock Agent:

1. **Searches live news** via SerpAPI — latest headlines, sentiment, corporate developments
2. **Fetches real market data** via Yahoo Finance — current price, 1-month trajectory, daily highs/lows
3. **Synthesises a report** — the writer agent combines both into a clean, coherent analyst-style narrative
4. **Delivers a downloadable report** — save as `.txt` for sharing or record-keeping

---

## Sample Output

> *"TCS is currently navigating a complex landscape of partnerships and challenges with significant implications for its financial performance. The company's partnership with Anthropic to bring Claude to regulated industries is expected to drive growth and innovation, with the stock reflecting a 5% increase over the past quarter..."*

Clean, objective, institutional tone — not a chatbot summary.

---

## Architecture

```
User Input (Ticker Symbol)
          │
          ▼
┌─────────────────────────────────────────────┐
│              CrewAI Crew                     │
│                                              │
│  ┌──────────────────────────────────────┐   │
│  │       Agent 1: Market Analyst        │   │
│  │  role: Senior Market Analyst         │   │
│  │  tools: StockNewsSearch              │   │
│  │         YahooFinanceData             │   │
│  │                                      │   │
│  │  Task 1: Fetch latest news           │   │
│  │  Task 2: Fetch price data            │   │
│  └──────────────┬───────────────────────┘   │
│                 │ context passed             │
│                 ▼                            │
│  ┌──────────────────────────────────────┐   │
│  │       Agent 2: Content Writer        │   │
│  │  role: Editor-in-Chief               │   │
│  │  tools: none                         │   │
│  │                                      │   │
│  │  Task 3: Synthesise final report     │   │
│  └──────────────────────────────────────┘   │
└─────────────────────────────────────────────┘
          │
          ▼
  Publication-Ready Report (Streamlit UI + Download)
```

**Key design decision:** The writer agent has no tools — it receives structured context from the analyst's completed tasks and focuses purely on synthesis and narrative. Clean separation of responsibilities mirrors real analyst/editor workflows.

---

## Multi-Agent Pattern

This project demonstrates the **sequential multi-agent pattern** with **task context passing**:

```
news_task  ──────────────────────┐
                                  ├──► context=[news_task, price_task] ──► report_task
price_task ──────────────────────┘
```

The report agent only executes after both upstream tasks complete — it synthesises from evidence, not from hallucination. This is the core value of multi-agent over single-agent: specialist roles producing better outputs than one generalist agent trying to do everything.

---

## Tools

| Tool | Data Source | Purpose |
|---|---|---|
| `StockNewsSearch` | SerpAPI (Google News) | Latest headlines, corporate developments, market sentiment |
| `YahooFinanceData` | Yahoo Finance (yfinance) | Current price, 1-month trajectory, daily high/low |

Both tools are built as **CrewAI `BaseTool` subclasses** with Pydantic input schemas — production-grade tool design compatible with any CrewAI agent.

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Agent Framework | CrewAI | Multi-agent orchestration, task management |
| LLM | Groq (Llama 3.3 70B) | Fast inference for analyst and writer agents |
| News Search | SerpAPI | Real-time Google News results |
| Market Data | yfinance | Live stock prices, historical data |
| Tool Design | Pydantic + BaseTool | Type-safe tool input schemas |
| LLM Abstraction | LiteLLM | Provider-agnostic LLM routing under CrewAI |
| UI | Streamlit | Interactive web interface |

---

## Project Structure

```
finstock-agent/
├── app.py                  # Streamlit UI — main entry point
├── agents.py               # Agent definitions (analyst + writer)
├── tasks.py                # Task definitions and dependencies
├── crew.py                 # Crew assembly and kickoff
├── tools/
│   ├── __init__.py
│   ├── stock_search.py     # StockNewsSearch — SerpAPI integration
│   └── yahoo_finance.py    # YahooFinanceData — yfinance integration
├── config.py               # LLM initialisation, environment setup
├── requirements.txt
└── README.md
```

---

## Getting Started

**Prerequisites:**
- Python 3.10+
- Groq API key (free at [console.groq.com](https://console.groq.com/keys))
- SerpAPI key (free tier at [serpapi.com](https://serpapi.com))

**Installation:**
```bash
git clone https://github.com/anurag1210/finstock-agent
cd finstock-agent
pip install -r requirements.txt
```

**Run:**
```bash
streamlit run app.py
```

Enter your API keys in the sidebar, input a ticker symbol, and click **Analyze Stock**.

---

## Requirements

```txt
crewai
streamlit
yfinance
google-search-results
litellm
pydantic
```

---

## Agents in Detail

**Agent 1 — Senior Market Analyst**
```
Role:      Senior Market Analyst
Goal:      Analyse stocks based on latest news and financial 
           data, provide insights and recommendations
Tools:     StockNewsSearch, YahooFinanceData
Approach:  Data-driven, skeptical of market hype, 
           relies strictly on hard data and factual indicators
```

**Agent 2 — Financial Content Writer**
```
Role:      Editor-in-Chief
Goal:      Transform raw quantitative data and analysis 
           into publication-ready market reports
Tools:     None — synthesis only
Approach:  Bloomberg/FT style — clear, objective, 
           structured narrative without jargon
```

---

## How It Differs from a Single LLM Call

| | Single LLM Call | FinStock Agent |
|---|---|---|
| **Data** | LLM knowledge only (stale) | Live news + live prices |
| **Pattern** | One prompt, one response | Specialist agents, task pipeline |
| **Output quality** | Generic summary | Analyst-style synthesis |
| **Fact grounding** | Hallucination risk | Tool-verified data |
| **Separation of concerns** | None | Research vs writing separated |

---

## Known Limitations

- **SerpAPI free tier** — limited to 100 searches/month; upgrade for production use
- **Report length** — currently fixed at ~300 words; configurable via task description
- **Provider latency** — Groq is fast but Llama 3.3 70B responses vary by load
- **Ticker validation** — invalid tickers fail at yfinance call rather than upfront; input validation planned

---

## Roadmap

- [ ] Modularise into `agents.py`, `tasks.py`, `tools/`, `crew.py`
- [ ] Add ticker validation before crew kickoff
- [ ] Add sentiment score (bullish/bearish/neutral) to report header
- [ ] Add 6-month price chart via `matplotlib` or `plotly`
- [ ] Support multi-ticker comparison (e.g. AAPL vs MSFT)
- [ ] Add PDF export option
- [ ] Replace monkey-patch with proper LiteLLM version pin

---

## What I Learned Building This

- **Multi-agent task context** — passing `context=[task1, task2]` to a downstream task is the CrewAI equivalent of LangGraph's state accumulation — the writer agent receives structured evidence, not raw tool outputs
- **BaseTool design** — Pydantic input schemas enforce type safety on tool inputs before the agent ever calls them — catches malformed inputs early
- **LLM provider abstraction** — CrewAI uses LiteLLM under the hood, so switching providers is a model string change (`groq/...` → `gemini/...`) — experienced this directly when resolving a Groq/LiteLLM cache header incompatibility
- **Agent role prompting** — detailed `backstory` fields are not cosmetic — they constrain the LLM's tone, approach, and output style measurably. The writer's Bloomberg/FT framing produced noticeably more structured output than a generic prompt

---

## Related Projects

**[FinSight RAG](https://github.com/anurag1210/finsight)** — Production RAG system over SEC filings with dual-layer evaluation, LLM-as-judge scoring, guardrails, and Docker deployment.

**[FinSight Agent](https://github.com/anurag1210/finsight-agent)** — LangGraph ReAct agent for autonomous financial research with dynamic tool selection and persistent state.

**[AI Resume Screener](https://github.com/anurag1210/AI_Resume_Scanner)** — Resume vs job description analysis using Gemini embeddings, ChromaDB, and MMR retrieval.

---

## Author

**Anurag Gupta** — Senior Software Engineer (17 years) transitioning into AI Engineering.
Building production AI systems alongside an MSc in Data Science at the University of Exeter.

[LinkedIn](https://linkedin.com/in/anurag-gupta) · [FinSight RAG](https://github.com/anurag1210/finsight) · [FinSight Agent](https://github.com/anurag1210/finsight-agent)