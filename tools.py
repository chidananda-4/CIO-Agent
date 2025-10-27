# Define tools as classes inheriting from BaseTool
from crewai.tools import BaseTool
import pandas as pd, numpy as np
import requests, json, os
from io import StringIO
import yfinance as yf
from datetime import datetime, timedelta
from crewai_tools import SerperDevTool, ScrapeWebsiteTool

class SP500WikiTool(BaseTool):
    name: str = "Stocks Extractor"
    description: str = "Fetches list of Stocks from S&P500 along with sector information"

    def _run(self):
        """Use the tool."""
        try:
            # Scrape S&P 500 list from Wikipedia (official source)
            url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
            response = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
            tables = pd.read_html(StringIO(response.text))
            sp500_df = tables[0][["Symbol", "Security", "GICS Sector"]]
            sp500_df.columns = ["ticker", "name", "sector"]
            return sp500_df.to_dict(orient="records")

        except Exception as e:
            return f"Error fetching S&P500 data: {str(e)}"

# Enhanced Fundamentals Tool - FIXED VERSION
class EnhancedGetFundamentals(BaseTool):
    name: str = "Enhanced Get Fundamentals of Stocks"
    description: str = "Fetches comprehensive fundamentals including dividend yield, market cap, and profitability metrics"

    def _run(self, stocks_json: str):
        # Handle both list and dictionary formats
        if isinstance(stocks_json, str):
            try:
                stocks_data = json.loads(stocks_json)
            except json.JSONDecodeError:
                return "Error: stocks_json must be a valid JSON string."
        else:
            stocks_data = stocks_json
        
        # Convert list to dictionary format if needed
        if isinstance(stocks_data, list):
            stocks_dict = {}
            for stock in stocks_data:
                if isinstance(stock, dict) and 'ticker' in stock:
                    stocks_dict[stock['ticker']] = {
                        'name': stock.get('name', ''),
                        'sector': stock.get('sector', '')
                    }
            stocks_data = stocks_dict
        elif not isinstance(stocks_data, dict):
            return "Error: stocks_json must be a dict or list of stock data."

        results = []
        
        for ticker, stock_info in stocks_data.items():
            try:
                stock = yf.Ticker(ticker)
                info = stock.info

                # Core Metrics
                beta = info.get("beta", np.nan)
                pe_ratio = info.get("trailingPE", np.nan)
                debt_to_equity = info.get("debtToEquity", np.nan)
                market_cap = info.get("marketCap", np.nan)
                dividend_yield = info.get("dividendYield", np.nan)
                profit_margins = info.get("profitMargins", np.nan)
                return_on_equity = info.get("returnOnEquity", np.nan)

                # Historical Data for Growth Calculations
                hist = stock.history(period="5y", interval="3mo")
                if hist.empty:
                    continue

                financials = stock.financials
                if financials is None or financials.empty:
                    continue

                # Compute 5-year average growths
                revenue = financials.loc["Total Revenue"].dropna() if "Total Revenue" in financials.index else pd.Series()
                ebitda = financials.loc["Ebitda"].dropna() if "Ebitda" in financials.index else pd.Series()

                def avg_growth(series):
                    if len(series) < 2:
                        return np.nan
                    growth_rates = series.pct_change().dropna()
                    return growth_rates.mean() * 100

                rev_growth_5y = avg_growth(revenue)
                ebitda_growth_5y = avg_growth(ebitda)

                data = {
                    "ticker": ticker,
                    "name": stock_info.get('name', ''),
                    "sector": info.get("sector", stock_info.get('sector', 'Unknown')),
                    "beta": round(beta, 2) if not np.isnan(beta) else None,
                    "pe_ratio": round(pe_ratio, 2) if not np.isnan(pe_ratio) else None,
                    "debt_to_equity": round(debt_to_equity, 2) if not np.isnan(debt_to_equity) else None,
                    "market_cap": market_cap,
                    "dividend_yield": round(dividend_yield * 100, 2) if dividend_yield else 0,
                    "profit_margins": round(profit_margins * 100, 2) if profit_margins else None,
                    "return_on_equity": round(return_on_equity * 100, 2) if return_on_equity else None,
                    "rev_growth_5y_pct": round(rev_growth_5y, 2) if not np.isnan(rev_growth_5y) else None,
                    "ebitda_growth_5y_pct": round(ebitda_growth_5y, 2) if not np.isnan(ebitda_growth_5y) else None
                }

                results.append(data)

            except Exception as e:
                print(f"⚠️ Error fetching enhanced data for {ticker}: {e}")
                continue

        return pd.DataFrame(results).to_json(orient="records") if results else "[]"

class WebSearchTool(BaseTool):
    name: str = "Get Latest Market News of Stocks"
    description: str = "Performs a web search using the Tavily Search API."

    def _run(self, stocks_json: str):
        api_key = os.getenv("TAVILY_API_KEY")
        if not api_key:
            return json.dumps({"error": "Missing TAVILY_API_KEY environment variable."})

        try:
            # Handle both list and dictionary formats
            if isinstance(stocks_json, str):
                stocks_data = json.loads(stocks_json)
            else:
                stocks_data = stocks_json
            
            # Convert list to dictionary if needed
            if isinstance(stocks_data, list):
                stocks_dict = {}
                for stock in stocks_data:
                    if isinstance(stock, dict) and 'ticker' in stock:
                        stocks_dict[stock['ticker']] = stock
                stocks_data = stocks_dict
            elif not isinstance(stocks_data, dict):
                return json.dumps({"error": "Input must be a JSON dictionary or list of stock data."})

            url = "https://api.tavily.com/search"
            headers = {"Content-Type": "application/json"}

            news_results = {}

            # Loop over each stock ticker
            for ticker, details in stocks_data.items():
                company_name = details.get("name") or ticker
                query = f"latest news about {company_name} stock"

                payload = {
                    "api_key": api_key,
                    "query": query,
                    "max_results": 5,
                    "include_answer": False
                }

                response = requests.post(url, headers=headers, json=payload, timeout=15)

                if response.status_code != 200:
                    news_results[ticker] = [{
                        "error": f"Request failed ({response.status_code})",
                        "details": response.text
                    }]
                    continue

                data = response.json()
                items = data.get("results", [])

                # Extract clean, structured data
                simplified = []
                for item in items:
                    simplified.append({
                        "title": item.get("title"),
                        "url": item.get("url"),
                        "snippet": item.get("snippet", "")
                    })

                news_results[ticker] = simplified

            # Return all results as formatted JSON string
            return json.dumps(news_results, indent=2)

        except json.JSONDecodeError:
            return json.dumps({"error": "Invalid JSON input provided."})
        except Exception as e:
            return json.dumps({"error": f"Unexpected error: {str(e)}"})
        
# Add this to the existing tools.py file

class MarkdownReaderTool(BaseTool):
    name: str = "Markdown File Reader"
    description: str = "Reads and extracts content from markdown files"

    def _run(self, file_path: str) -> str:
        """Read markdown file content"""
        try:
            if not os.path.exists(file_path):
                return f"Error: File {file_path} not found"
            
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            
            return content
        except Exception as e:
            return f"Error reading file: {str(e)}"


# Initialize instances of the tools
sp500_wiki_tool = SP500WikiTool()
enhanced_yfinance_tool = EnhancedGetFundamentals()  # Use enhanced version
scraper = ScrapeWebsiteTool()
tavily_web_search_tool = WebSearchTool()
# Initialize the tool at the bottom of tools.py
markdown_reader_tool = MarkdownReaderTool()
