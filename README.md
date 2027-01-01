<div align="center">

# ⚡ AgentBridge AI

### Intelligent Multi-Agent Orchestration & Business Analytics Platform

**Agentic AI • Model Context Protocol • LLM Integration • Business Intelligence**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-Protocol-121212?style=for-the-badge)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![IBM](https://img.shields.io/badge/IBM-watsonx.ai-052FAD?style=for-the-badge)
![Plotly](https://img.shields.io/badge/Plotly-Visualization-3F4F75?style=for-the-badge&logo=plotly)

</div>

---

## 📌 Project Overview

AgentBridge AI is a modular AI engineering platform that integrates multi-agent orchestration, intelligent tool selection, structured data analytics and response verification through the Model Context Protocol (MCP).

The platform enables specialized AI agents to coordinate tasks, interact with multiple tool servers, retrieve business information and validate generated insights against database evidence.

It also provides an interactive business intelligence dashboard for exploring sales performance, agent activity, execution reliability and AI evaluation results.

---

## 🎯 Project Objectives

- Develop a modular multi-agent architecture.
- Integrate multiple MCP servers through a unified client.
- Enable natural-language interaction with structured data.
- Implement intelligent tool selection and task delegation.
- Validate AI-generated insights using database evidence.
- Maintain conversational context across interactions.
- Improve execution reliability through error handling.
- Visualize business and agent performance metrics.

---

## 🖥️ Dashboard Preview

![AgentBridge AI Dashboard](docs/dashboard.png)

The dashboard provides five dedicated analytical workspaces.

| Module | Functionality |
|--------|---------------|
| Intelligence Overview | Business KPIs and revenue trends |
| Business Analytics | Regional, category and product analysis |
| Agent Monitor | Agent activity and execution metrics |
| AI Evaluation | Grounding and reliability evaluation |
| Reports | Execution reports and analytical summaries |

---

## 🏗️ System Architecture

![System Architecture](docs/architecture.png)

### Multi-Agent Workflow

```mermaid
flowchart TD
    A[User Query] --> B[Supervisor Agent]
    B --> C[LLM and Tool Router]

    C --> D[Business Analytics Agent]
    C --> E[Restaurant Discovery Agent]

    D --> F[MCP Client]
    E --> F

    F --> G[SQL MCP Server]
    F --> H[Restaurant MCP Server]

    G --> I[(SQLite Database)]
    H --> J[(Structured JSON Data)]

    I --> K[Verification Agent]
    J --> L[Reporting Agent]
    K --> L

    L --> M[Final Response]

    N[Saved Evaluation Reports] --> O[Streamlit Dashboard]
    I --> O
```

---

## 🚀 Key Features

### 1. Multi-Agent Orchestration

A supervisor coordinates specialized agents to execute domain-specific tasks.

| Agent | Responsibility |
|-------|----------------|
| Supervisor Agent | Task coordination and delegation |
| Business Analytics Agent | SQL-based business intelligence |
| Restaurant Discovery Agent | Restaurant search and recommendations |
| Verification Agent | Evidence-based response validation |
| Reporting Agent | Consolidated analytical responses |

### 2. Model Context Protocol Integration

- Multi-server connectivity
- Dynamic tool discovery
- Structured tool execution
- Asynchronous communication
- Standard input/output transport
- Independent server management

### 3. Intelligent Tool Routing

Routes user requests to appropriate tools based on query intent and available capabilities.

- Intent identification
- Tool selection
- Multi-tool execution
- Structured response processing
- LLM-based routing support

### 4. Conversational Memory

- Session-based memory
- Conversation history management
- Context preservation
- Follow-up query support

### 5. Grounded Response Evaluation

Validates supported AI-generated business claims against independently retrieved database evidence.

- Numerical claim verification
- Database evidence retrieval
- Grounding evaluation
- Inconsistency detection
- Evaluation report generation

### 6. Reliability and Resilience

- Retry mechanisms
- Timeout handling
- Temporary failure recovery
- Exception management
- Execution performance monitoring

### 7. Interactive Business Intelligence

- Revenue trend analysis
- Product performance analysis
- Customer analytics
- Regional sales distribution
- Category-based revenue analysis
- Interactive filters and visualizations

---

## 🛠️ Technology Stack

| Category | Technology |
|----------|------------|
| Programming Language | Python |
| AI Architecture | Multi-Agent Systems |
| Generative AI | IBM watsonx.ai (Optional) |
| Communication Protocol | Model Context Protocol |
| Database | SQLite |
| Data Processing | Pandas |
| Data Visualization | Plotly |
| Dashboard | Streamlit |
| Asynchronous Programming | Asyncio |
| HTTP Communication | HTTPX |
| Data Storage | JSON |
| Evaluation | Custom Python Evaluation Framework |
| Version Control | Git & GitHub |

---

## 📊 Dataset Overview

The business analytics module uses a reproducible synthetic sales dataset.

| Attribute | Value |
|-----------|-------|
| Total Transactions | 1,000 |
| Registered Customers | 200 |
| Active Customers | 199 |
| Products | 10 |
| Units Sold | 3,027 |
| Total Revenue | ₹4,46,36,300 |
| Average Transaction Value | ₹44,636.30 |
| Dataset Period | January – December 2025 |
| Database | SQLite |
| Random Seed | 42 |

The restaurant discovery module uses structured restaurant information and augmented customer reviews.

---

## 📈 Performance Evaluation

The following results were obtained from local verification runs.

| Evaluation Metric | Result | Status |
|-------------------|--------|--------|
| Dashboard Rendering | 5/5 Pages | ✅ Passed |
| MCP Server Connectivity | 2/2 Servers | ✅ Passed |
| Tool Discovery | 10 Tools | ✅ Passed |
| SQL Integration | 7 Checks | ✅ Passed |
| Grounding Evaluation | 10/10 | ✅ Passed |
| Resilience Testing | 12/12 | ✅ Passed |
| Database Integrity | Valid | ✅ Passed |
| Foreign Key Errors | 0 | ✅ Passed |
| Invalid Transactions | 0 | ✅ Passed |
| Live Watsonx Integration | Pending verification | ⏳ Pending |

These results represent the included test scenarios. Generalization to unseen queries requires additional evaluation.

---

## 📂 Project Structure

```text
AgentBridge-AI/
│
├── agents/
│   ├── conversational_agent.py
│   ├── multi_tool_agent.py
│   ├── orchestrator.py
│   └── resilient_client.py
│
├── analytics/
│   └── performance.py
│
├── clients/
│   └── mcp_client.py
│
├── config/
│   └── settings.py
│
├── dashboard/
│   ├── components/
│   ├── services/
│   ├── views/
│   ├── interface.py
│   └── overview.py
│
├── data/
│   ├── structured-restaurant-data.json
│   └── augmented-user-review.json
│
├── database/
│   └── setup_database.py
│
├── docs/
│   ├── architecture.png
│   └── dashboard.png
│
├── evaluation/
│   └── grounding.py
│
├── intelligence/
│   ├── llm_provider.py
│   ├── llm_router.py
│   ├── sql_router.py
│   └── tool_router.py
│
├── memory/
│   ├── conversation_store.py
│   └── session_memory.py
│
├── reports/
│   └── samples/
│
├── servers/
│   ├── restaurant_server.py
│   ├── sales_server.py
│   └── sql_server.py
│
├── tests/
│   ├── check_dashboard.py
│   └── verify_mcp.py
│
├── app.py
├── start.sh
├── requirements.txt
├── requirements-dashboard.txt
├── .gitignore
└── README.md
```

---

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.10–3.13
- Git
- pip
- Bash for the startup script

Python 3.12 is recommended.

### Step 1 — Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/AgentBridge-AI.git

cd AgentBridge-AI
```

### Step 2 — Create a Virtual Environment

```bash
python3.12 -m venv .venv

source .venv/bin/activate
```

### Step 3 — Install Dependencies

```bash
python -m pip install --upgrade pip

pip install -r requirements.txt
```

### Step 4 — Initialize the Database

```bash
python database/setup_database.py
```

### Step 5 — Launch the Dashboard

```bash
bash start.sh
```

Open the dashboard in your browser.

http://127.0.0.1:8501

### Step 6 — Run the MCP Client

```bash
python app.py
```

The default demonstration discovers available tools and executes sales analytics and restaurant discovery requests without cloud credentials.

---

## 🤖 Optional LLM Integration

AgentBridge AI supports IBM watsonx.ai for natural-language query processing.

Configure the following environment variables.

```bash
export WATSONX_APIKEY="your_api_key"
export WATSONX_PROJECT_ID="your_project_id"
```

Execute a natural-language query.

```bash
python app.py "What is the total sales revenue?"
```

Live LLM requests require valid credentials and may incur usage charges.

Never commit API keys or private credentials to GitHub.

---

## 💬 Example Queries

### Business Intelligence

- What is the total sales revenue?
- Which product generated the highest revenue?
- Show monthly revenue trends.
- Identify the top-performing customers.
- Compare sales across different regions.

### Restaurant Discovery

- Recommend restaurants with a bohemian atmosphere.
- Find restaurants based on customer preferences.
- Retrieve relevant restaurant information.

### Multi-Agent Reasoning

- Identify the highest-performing product and verify its revenue.
- Analyze sales performance and summarize the key findings.

These examples illustrate intended interactions. Live natural-language processing depends on the configured LLM provider.

---

## 🧪 Testing and Validation

Run individual verification modules from the project root.

### Dashboard Testing

```bash
python tests/check_dashboard.py
```

### MCP Connectivity Testing

```bash
python tests/verify_mcp.py
```

### SQL Integration Testing

```bash
python test_sql_integration.py
```

### Grounding Evaluation

```bash
python test_grounding.py
```

### Resilience Testing

```bash
python test_resilience.py
```

---

## 🔬 AI Engineering Contributions

The project explores several important challenges in agentic AI engineering.

- Coordination between specialized AI agents
- Standardized communication through MCP
- Evidence-based verification of numerical responses
- Separation of reasoning and deterministic computation
- Fault-tolerant tool execution
- Conversational context management
- Reproducible agent evaluation
- Integration of AI evaluation with business intelligence

---

## 🔮 Future Enhancements

- [ ] Local LLM integration using Ollama
- [ ] Retrieval-Augmented Generation (RAG)
- [ ] Vector database integration
- [ ] Real-time agent execution tracing
- [ ] Advanced hallucination detection
- [ ] LLM benchmarking and comparative evaluation
- [ ] FastAPI-based REST services
- [ ] Role-based access control
- [ ] Docker containerization
- [ ] Automated CI/CD pipelines
- [ ] Predictive sales forecasting

---

## 📚 Acknowledgements

- IBM Skills Network
- IBM watsonx.ai
- Model Context Protocol
- Python Open Source Community
- Streamlit
- Plotly

The restaurant discovery component incorporates learning materials from the Skills Network California Culinary Map exercise. Applicable attribution and redistribution requirements should be reviewed before public distribution.

---

## 👩‍💻 Author

**Anuksha K**

M.Tech – Data Science

**Areas of Interest**

- Artificial Intelligence
- Data Science
- Agentic AI Engineering
- Generative AI
- Machine Learning
- Data Analytics
- AI Systems Engineering

---

<div align="center">

### AgentBridge AI

*Connecting intelligent agents, structured data and verifiable insights.*

</div>
