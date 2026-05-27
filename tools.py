import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
import time

def web_search(query: str, max_results: int = 4):
    """
    Search the web using DuckDuckGo search API.
    Returns a list of dictionaries with title, href (URL), and body (snippet).
    """
    print(f"[Tool] Searching web for: '{query}'")
    try:
        # Prevent quick repeated search requests to avoid rate limits
        time.sleep(1)
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
            if not results:
                return "No search results found."
            
            formatted_results = []
            for r in results:
                formatted_results.append({
                    "title": r.get("title", "No Title"),
                    "href": r.get("href", "#"),
                    "body": r.get("body", "")
                })
            return formatted_results
    except Exception as e:
        return f"Error executing search tool: {str(e)}"

def scrape_webpage(url: str):
    """
    Scrape a webpage and return its clean text content.
    Extracts headers and paragraphs, filtering out navigation, footers, scripts, and styling.
    """
    print(f"[Tool] Scraping content from: {url}")
    try:
        # Using a standard browser agent header to prevent blocking
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=8)
        if response.status_code != 200:
            return f"Failed to retrieve page. HTTP Status Code: {response.status_code}"
            
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Strip script, style, head, nav, footer, and form elements
        for element in soup(["script", "style", "head", "title", "meta", "nav", "footer", "form"]):
            element.decompose()
            
        # Extract paragraph and header text
        text_blocks = []
        for elem in soup.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'li']):
            text = elem.get_text().strip()
            if text and len(text) > 10:  # ignore short navigation/button text
                text_blocks.append(text)
                
        if not text_blocks:
            # Fallback to general text extraction if no standard elements found
            body_text = soup.get_text(separator=' ')
            lines = (line.strip() for line in body_text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            cleaned_text = '\n'.join(chunk for chunk in chunks if chunk)
            return cleaned_text[:3500]
            
        full_text = "\n\n".join(text_blocks)
        # Trim text length to fit model prompt limits comfortably
        return full_text[:3500]
        
    except Exception as e:
        return f"Scrape error: {str(e)}"
