import os
import json
import google.generativeai as genai
from tools import web_search, scrape_webpage

class BaseAgent:
    def __init__(self, api_key: str = None, model_name: str = "gemini-1.5-flash", temperature: float = 0.5):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model_name = model_name
        self.temperature = temperature
        
        if self.api_key:
            genai.configure(api_key=self.api_key)
            
    def get_model(self, system_instruction: str = None):
        if not self.api_key:
            raise ValueError("Gemini API key is not configured. Please set it in the sidebar or env file.")
            
        generation_config = {
            "temperature": self.temperature,
            "top_p": 0.95,
            "max_output_tokens": 4000,
        }
        
        return genai.GenerativeModel(
            model_name=self.model_name,
            generation_config=generation_config,
            system_instruction=system_instruction
        )

class ResearcherAgent(BaseAgent):
    def __init__(self, api_key: str = None, model_name: str = "gemini-1.5-flash", temperature: float = 0.4):
        super().__init__(api_key, model_name, temperature)
        self.system_prompt = (
            "You are an expert AI Research Specialist. Your job is to extract highly accurate, factual, "
            "and relevant information from search outputs and scraped web pages. You compile fact sheets "
            "that list raw facts, numbers, dates, source URLs, and key quotes. You avoid editorializing or "
            "making stylistic drafts; focus purely on structural, dense, and referenced information."
        )

    def formulate_queries(self, topic: str) -> list:
        """Asks Gemini to create 2 distinct search queries for the given topic."""
        model = self.get_model(
            system_instruction="You formulate optimized search engine queries. Respond ONLY with a JSON list of 2 string queries."
        )
        prompt = f"Topic to research: '{topic}'. Generate 2 search queries to get the most recent, factual, and technical insights."
        
        try:
            response = model.generate_content(prompt)
            # Simple fallback parser for JSON list
            text = response.text.strip()
            # Handle markdown code block wrappers if model outputs them
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].strip()
                
            queries = json.loads(text)
            if isinstance(queries, list):
                return queries[:2]
        except Exception as e:
            print(f"Error parsing search queries JSON: {e}")
            
        # Fallback queries
        return [topic, f"{topic} latest technical details"]

    def select_urls_to_scrape(self, topic: str, search_snippets: str) -> list:
        """Asks Gemini to select the 2 most promising URLs from search snippets to browse deeper."""
        model = self.get_model(
            system_instruction="You are a link analyzer. Respond ONLY with a JSON list of 2 string URLs selected from the search snippets."
        )
        prompt = (
            f"Topic: '{topic}'.\n"
            f"Here are the search snippets and URLs:\n{search_snippets}\n\n"
            "Select the 2 URLs that are most likely to contain primary sources, full documentation, or highly detailed articles. "
            "Ensure the URLs exist in the search snippets above."
        )
        
        try:
            response = model.generate_content(prompt)
            text = response.text.strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].strip()
            urls = json.loads(text)
            if isinstance(urls, list):
                return urls[:2]
        except Exception as e:
            print(f"Error parsing URL selection JSON: {e}")
            
        return []

    def compile_fact_sheet(self, topic: str, raw_data: str) -> str:
        """Compiles scraped facts and snippets into a high-density, categorized fact sheet with citations."""
        model = self.get_model(system_instruction=self.system_prompt)
        prompt = (
            f"Research Topic: '{topic}'\n\n"
            f"Gathered Information Logs:\n{raw_data}\n\n"
            "Create a structured Fact Sheet of key findings. Organize it into:\n"
            "1. Core Concepts & Definitions\n"
            "2. Critical Technical Details & Numbers\n"
            "3. Recent Updates / Timeline\n"
            "4. Source Links (List the reference URLs that support these facts)\n\n"
            "Be dense and highly factual. Retain source URLs next to facts as inline references."
        )
        response = model.generate_content(prompt)
        return response.text

class WriterAgent(BaseAgent):
    def __init__(self, api_key: str = None, model_name: str = "gemini-1.5-flash", temperature: float = 0.6):
        super().__init__(api_key, model_name, temperature)
        self.system_prompt = (
            "You are a Senior Technical Writer. Your task is to write clean, professional, and well-structured "
            "technical reports in Markdown. You write with a direct, objective, and authoritative tone. "
            "You MUST ground your writing strictly on the fact sheet provided. Cite your sources using inline "
            "numbered brackets linked to the source URLs (e.g. [1](URL))."
        )

    def write_report(self, topic: str, fact_sheet: str) -> str:
        """Drafts a comprehensive markdown report using the provided fact sheet."""
        model = self.get_model(system_instruction=self.system_prompt)
        prompt = (
            f"Write a research report in Markdown about: '{topic}'.\n\n"
            f"Fact Sheet Context (strictly stick to these facts):\n{fact_sheet}\n\n"
            "The report must include:\n"
            "- # [Title]\n"
            "- ## Executive Summary (High-level summary)\n"
            "- ## Key Technical Findings (Detailed breakdown, using lists and bold markers)\n"
            "- ## Critical Analysis (Outlook, challenges, or comparative notes based on facts)\n"
            "- ## References (Numbered list of URLs linked to their respective sources)\n\n"
            "Use inline markdown links [1](url) throughout the body to reference sources."
        )
        response = model.generate_content(prompt)
        return response.text

class AgentOrchestrator:
    def __init__(self, api_key: str = None, temperature: float = 0.5):
        self.api_key = api_key
        self.temperature = temperature
        self.researcher = ResearcherAgent(api_key=api_key, temperature=max(0.1, temperature - 0.1))
        self.writer = WriterAgent(api_key=api_key, temperature=temperature)

    def run_workflow(self, topic: str):
        """
        Runs the multi-agent workflow sequentially, yielding step-by-step state logs
        so that Streamlit can display live reasoning traces.
        """
        # Step 1: Formulate search queries
        yield {"step": "queries", "message": "Researcher: Formulating search queries...", "data": None}
        queries = self.researcher.formulate_queries(topic)
        yield {"step": "queries_done", "message": f"Researcher: Formulated queries: {queries}", "data": queries}

        # Step 2: Search web
        all_snippets = []
        snippets_text_log = ""
        for idx, q in enumerate(queries):
            yield {"step": "search", "message": f"Researcher: Executing web search for '{q}'...", "data": q}
            results = web_search(q, max_results=3)
            
            if isinstance(results, list):
                q_log = f"--- Search results for '{q}' ---\n"
                for r in results:
                    q_log += f"Title: {r['title']}\nURL: {r['href']}\nSnippet: {r['body']}\n\n"
                    all_snippets.append(r)
                snippets_text_log += q_log
            else:
                snippets_text_log += f"Search '{q}' failed: {results}\n\n"
                
        yield {"step": "search_done", "message": "Researcher: Completed web search.", "data": all_snippets}

        # Step 3: Analyze snippets and select top URLs to browse
        yield {"step": "select_urls", "message": "Researcher: Analyzing search links to browse deeper...", "data": None}
        urls_to_scrape = self.researcher.select_urls_to_scrape(topic, snippets_text_log)
        
        # If model returned no urls, fallback to the top URLs from results
        if not urls_to_scrape and all_snippets:
            urls_to_scrape = [all_snippets[i]["href"] for i in range(min(2, len(all_snippets)))]
            
        yield {"step": "urls_selected", "message": f"Researcher: Selected links to scrape: {urls_to_scrape}", "data": urls_to_scrape}

        # Step 4: Scrape page content
        scraped_content_log = ""
        for url in urls_to_scrape:
            yield {"step": "scrape", "message": f"Researcher: Crawling and scraping: {url}...", "data": url}
            content = scrape_webpage(url)
            scraped_content_log += f"=== Content from URL: {url} ===\n{content}\n\n"

        # Combine all research inputs
        full_research_log = snippets_text_log + "\n" + scraped_content_log

        # Step 5: Compile Fact Sheet
        yield {"step": "fact_sheet", "message": "Researcher: Compiling factual research fact sheet...", "data": None}
        fact_sheet = self.researcher.compile_fact_sheet(topic, full_research_log)
        yield {"step": "fact_sheet_done", "message": "Researcher: Fact Sheet compiled.", "data": fact_sheet}

        # Step 6: Write markdown report
        yield {"step": "writing", "message": "Writer: Synthesizing facts and drafting markdown report...", "data": None}
        report = self.writer.write_report(topic, fact_sheet)
        
        # Save locally in workspace
        try:
            with open("report.md", "w", encoding="utf-8") as f:
                f.write(report)
        except Exception as e:
            print(f"Error saving report.md: {e}")
            
        yield {"step": "done", "message": "Writer: Technical report generation complete.", "data": {"report": report, "fact_sheet": fact_sheet}}
