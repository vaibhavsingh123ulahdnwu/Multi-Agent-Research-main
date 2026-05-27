# Multi-Agent Research & Report Writing Workflow

A premium Python application demonstrating cooperative AI agents executing an online research and writing loop. The system features a **Researcher Agent** and a **Writer Agent** collaborating to search the web, crawl references, organize fact sheets, and compile publication-grade Markdown briefs.

## Architecture

```
User Input ➔ Streamlit Dashboard 
                 │
                 ▼
          Agent Orchestrator
                 │
    ┌────────────┴────────────┐
    ▼                         ▼
Researcher Agent          Writer Agent
 (ReAct Pattern)          (Synthesizer)
    │                         │
    ├─► web_search()          ├─► Reads Fact Sheet
    ├─► scrape_webpage()      ├─► Cites references
    ▼                         ▼
Fact Sheet Output ───────► report.md
```

1. **Researcher Agent**: Formulates queries, crawls web search results using DuckDuckGo, extracts text bodies using BeautifulSoup, and compiles a referenced fact sheet of critical findings.
2. **Writer Agent**: Consumes the Researcher's fact sheet, builds a structured technical briefing (Introduction, Key Findings, Critical Analysis), and creates inline Markdown citation hyperlinks (e.g. `[1](URL)`) mapping back to primary sources.
3. **Agent Orchestrator**: Handles execution flow, prompting limits, and yields status logs to the user interface in real-time.

---

## Setup & Running Guide

### 1. Prerequisites
Ensure you have Node.js/Python 3.8+ installed.

### 2. Installation
Navigate to the project folder and install python dependencies:
```bash
cd multi_agent_workflow
pip install -r requirements.txt
```

### 3. API Key Setup
The project uses the **Gemini API** for text analysis and generation. You can configure it in one of two ways:
- **Option A (Recommended)**: Create a `.env` file in the project folder and add your key:
  ```env
  GEMINI_API_KEY=your_gemini_api_key_here
  ```
- **Option B**: Enter your API key directly in the credentials text field in the Streamlit sidebar.

### 4. Running the Application
Launch the Streamlit dashboard:
```bash
streamlit run app.py
```

The application will launch in your browser (typically at `http://localhost:8501`). Enter a topic and click **Start Research Cycle** to watch the agents execute!
