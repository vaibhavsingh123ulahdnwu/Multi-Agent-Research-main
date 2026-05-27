import streamlit as st
import os
import time
from dotenv import load_dotenv
from agents import AgentOrchestrator

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="Multi-Agent Research Engine",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Refined UI styles - clean developer-style theme
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&family=Outfit:wght@400;500;600;700&display=swap');

    .stApp {
        background-color: #09090b !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        color: #fafafa !important;
    }
    
    /* Top Header design */
    .header-box {
        padding: 2rem 1.5rem;
        background-color: #18181b;
        border: 1px solid #27272a;
        border-radius: 12px;
        margin-bottom: 2rem;
    }
    
    .header-title {
        font-family: 'Outfit', sans-serif;
        font-weight: 600;
        font-size: 2rem;
        color: #fafafa;
        margin-bottom: 0.25rem;
        letter-spacing: -0.02em;
    }
    
    .header-desc {
        color: #a1a1aa;
        font-size: 0.95rem;
    }
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #0c0c0e !important;
        border-right: 1px solid #27272a !important;
    }
    
    /* Clean Panel System */
    .agent-log-card {
        background-color: #18181b;
        border: 1px solid #27272a;
        border-radius: 8px;
        padding: 1rem;
        margin-bottom: 1rem;
    }
    
    .agent-header {
        font-size: 0.8rem;
        text-transform: uppercase;
        color: #71717a;
        font-weight: 600;
        letter-spacing: 0.05em;
        margin-bottom: 0.5rem;
    }
    
    .agent-body {
        font-size: 0.9rem;
        color: #e4e4e7;
        line-height: 1.5;
    }
    
    .status-badge {
        background-color: rgba(63, 81, 181, 0.1);
        border: 1px solid rgba(63, 81, 181, 0.2);
        color: #c7d2fe;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 500;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- CREDENTIALS MANAGER -----------------

# Check default key
default_api_key = os.getenv("GEMINI_API_KEY", "")

with st.sidebar:
    st.markdown("<div style='font-family: \"Outfit\", sans-serif; font-size: 1.25rem; font-weight:600; margin-bottom: 1rem; color:#fafafa;'>Control Panel</div>", unsafe_allow_html=True)
    st.info("💡 **Multi-Agent Setup**\nThis workflow runs a **Researcher** agent and a **Writer** agent cooperating sequentially.")
    
    # Input API Key if not present in env
    api_key_input = st.text_input(
        "Gemini API Key", 
        type="password",
        value=default_api_key,
        help="Paste your Google AI Studio API key here. It stays local to your session."
    )
    
    # Check credentials status
    api_key = api_key_input if api_key_input else default_api_key
    if api_key:
        st.success("API key loaded successfully.")
    else:
        st.warning("Please enter a Gemini API Key to enable agent execution.")
        
    st.markdown("### Settings")
    
    temperature = st.slider(
        "Creativity (Temperature)",
        min_value=0.1,
        max_value=1.0,
        value=0.5,
        step=0.05,
        help="Higher values allow more creative and stylistic report drafts."
    )
    
    st.markdown("---")
    st.markdown("<div style='text-align: center; color: #71717a; font-size: 0.75rem;'>Model: gemini-1.5-flash</div>", unsafe_allow_html=True)

# ----------------- MAIN UI -----------------

st.markdown("""
<div class="header-box">
    <div class="header-title">🧠 Multi-Agent Research System</div>
    <div class="header-desc">
        Specialized AI agents research facts online and collaborate to synthesize structured markdown reports.
    </div>
</div>
""", unsafe_allow_html=True)

# User inputs
topic = st.text_input(
    "Enter Research Topic:", 
    placeholder="e.g. 'Recent progress in solid-state batteries' or 'Comparison of Zig vs Rust language features'",
    help="Define the technical subject you want the agents to research."
)

col_run, _ = st.columns([1, 4])
with col_run:
    run_btn = st.button("Start Research Cycle", use_container_width=True, disabled=not api_key)

# Main work area
if run_btn:
    if not topic.strip():
        st.warning("Please enter a research topic to start!")
    else:
        st.markdown("### ⚙️ Live Agent Execution Trace")
        
        # Setup status logging area
        status_box = st.status("Initializing agents...", expanded=True)
        log_area = st.empty()
        
        try:
            orchestrator = AgentOrchestrator(api_key=api_key, temperature=temperature)
            
            trace_logs = []
            final_report = ""
            final_fact_sheet = ""
            
            # Run generator loop
            for event in orchestrator.run_workflow(topic):
                step = event["step"]
                msg = event["message"]
                data = event["data"]
                
                # Update header status
                status_box.update(label=msg)
                
                # Format custom logs dynamically
                if step == "queries":
                    trace_logs.append(f"🤖 **Researcher Agent** is formulating optimized search queries...")
                elif step == "queries_done":
                    trace_logs.append(f"🔍 **Researcher Agent** generated search terms:\n" + "\n".join([f"- `{q}`" for q in data]))
                elif step == "search":
                    trace_logs.append(f"🌐 **Researcher Agent** querying DuckDuckGo for: *\"{data}\"*")
                elif step == "select_urls":
                    trace_logs.append(f"🧠 **Researcher Agent** analyzing search results to select deeper links to scrape...")
                elif step == "urls_selected":
                    trace_logs.append(f"🔗 **Researcher Agent** selected top reference pages:\n" + "\n".join([f"- [{url}]({url})" for url in data]))
                elif step == "scrape":
                    trace_logs.append(f"📥 **Researcher Agent** scraping page body from: *{data}*")
                elif step == "fact_sheet":
                    trace_logs.append(f"📋 **Researcher Agent** synthesizing scraped data into a structured fact sheet...")
                elif step == "fact_sheet_done":
                    trace_logs.append("✅ **Researcher Agent** compiled the fact sheet.")
                    final_fact_sheet = data
                elif step == "writing":
                    trace_logs.append(f"📝 **Writer Agent** is drafting the final Markdown report, citing fact sheet references...")
                elif step == "done":
                    trace_logs.append("🏁 **Writer Agent** completed the technical brief draft.")
                    final_report = data["report"]
                    final_fact_sheet = data["fact_sheet"]
                
                # Render accumulated logs to UI
                with log_area.container():
                    for log in trace_logs:
                        st.markdown(log)
                    st.markdown("---")
            
            # Close/success header
            status_box.update(label="Research cycles completed successfully!", state="complete", expanded=False)
            
            # Display results tabs
            st.markdown("### 📄 Research Deliverables")
            tab_report, tab_facts = st.tabs(["📑 Completed Technical Report", "📊 Researcher Fact Sheet"])
            
            with tab_report:
                st.markdown(final_report)
                
                st.markdown("<br>", unsafe_allow_html=True)
                st.download_button(
                    label="💾 Download Technical Report (report.md)",
                    data=final_report,
                    file_name="report.md",
                    mime="text/markdown",
                    use_container_width=True
                )
                
            with tab_facts:
                st.markdown(final_fact_sheet)
                
        except Exception as e:
            status_box.update(label="Workflow halted with an error", state="error")
            st.error(f"Execution Error: {str(e)}")
            st.info("Check that your Gemini API Key is valid and that you have active internet connection to download Hugging Face tools.")

else:
    # Humanized dashboard guide
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("### 📋 Agent Workflow Operations")
    
    col_r, col_w = st.columns(2)
    
    with col_r:
        st.markdown("""
        <div class="agent-log-card">
            <div class="agent-header">Agent 1: Factual Researcher</div>
            <div class="agent-body">
                Formulates optimized search queries based on the topic. Searches live websites, extracts clean body paragraph texts, identifies high-density fact items, and compiles a referenced Fact Sheet listing sources.
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    with col_w:
        st.markdown("""
        <div class="agent-log-card">
            <div class="agent-header">Agent 2: Technical Writer</div>
            <div class="agent-body">
                Consumes the compiled Fact Sheet. Builds a logically structured markdown document containing summaries, key findings, and analyses, grounding every statement using numbered hyperlinked bracket references.
            </div>
        </div>
        """, unsafe_allow_html=True)
