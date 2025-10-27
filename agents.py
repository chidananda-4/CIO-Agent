# Define the agents with role prompting as described in the paper
from crewai import Agent
from tools import scraper, sp500_wiki_tool, enhanced_yfinance_tool, tavily_web_search_tool

# --- Agent 1️⃣: Web Scraper Agent --------------------------------
market_outlook_parser = Agent(
    role="Market Outlook Parser",
    goal="Identify which sectors are marked as 'Overweight' for US on the given market outlook webpage.",
    backstory=(
        "You are a financial analyst who interprets market outlook reports and can parse text or HTML to identify which sectors have a overweight rating "
        "in the US and their ratings."
    ),
    verbose=True,
    tools=[scraper]
)

# --- Agent 2️⃣: Stock Parser Agent -------------------------------
sp500_extractor_aligner = Agent(
    role="S&P500 Extractor and Sector Aligner",
    goal="Fetch S&P500 tickers from Wikipedia and filter them to only overweight sectors for US provided by market_outlook_parser.",
    backstory=(
        "You are a quantitative analyst skilled in data extraction and alignment of stock universes based on sector outlooks."
    ),
    verbose=True,
    tools=[sp500_wiki_tool]
)

# --- Agent 3️⃣: Fundamental Analyst Agent (UPDATED) ------------------------
fundamental_analyst = Agent(
    role="Fundamental Analyst",
    goal="Retrieve and summarize comprehensive financial fundamentals for each selected stock using enhanced yfinance API.",
    backstory=(
        "A CFA-style fundamental research expert who screens stocks for quality, valuation, profitability, and risk-adjusted return potential."
    ),
    verbose=True,
    tools=[enhanced_yfinance_tool]  # Updated to enhanced tool
)

# --- Agent 4️⃣: Sentiment Analyst Agent ------------------------
market_news_analyst = Agent(
    role="Market News Analyst",
    goal="Fetch and summarize the latest relevant market news for each selected stock name provided by fundamental_analyst.",
    backstory=(
        "You are a financial journalist-analyst hybrid. You specialize in synthesizing recent company developments "
        "and investor sentiment into concise, actionable summaries for the portfolio management team."
    ),
    verbose=True,
    tools=[tavily_web_search_tool]
)

# --- Agent 5️⃣: Storytelling Agent --------------------------------------
storytelling_agent = Agent(
    role="Investment Storytelling Strategist",
    goal="Translate fundamental analysis and persona-based portfolios into actionable, data-backed investment stories "
         "tailored for Relationship Managers.",
    backstory=(
        "You are a senior investment strategist who crafts narratives that help RMs explain investment decisions "
        "to clients. You blend macro insights, quantitative evidence, and client relevance in your stories."
    ),
    verbose=True
)
from crewai import Agent, Task
import json
import pandas as pd

# Persona Scoring Agent
persona_scoring_agent = Agent(
    role="Investment Persona Scoring Specialist",
    goal="Score stocks against different investment personas and create optimized portfolios for each style",
    backstory=(
        "You are a quantitative portfolio manager specializing in behavioral finance and personalized investing. "
        "You excel at matching stocks to investor profiles based on risk tolerance, goals, and investment style preferences."
    ),
    verbose=True,
    allow_delegation=False
)

def safe_compare(value, threshold, default=0):
    """Safely compare values that might be None"""
    if value is None:
        return default
    return value > threshold

def safe_get(stock, key, default=0):
    """Safely get value from stock dictionary with default"""
    return stock.get(key, default) or default

def score_conservative_income(stock):
    score = 0
    
    # Beta scoring (lower = better)
    beta = safe_get(stock, 'beta', 1.0)
    if beta <= 0.6:
        score += 25
    elif beta <= 0.8:
        score += 20
    elif beta <= 1.0:
        score += 10
    
    # Dividend scoring
    dividend_yield = safe_get(stock, 'dividend_yield', 0)
    if dividend_yield > 4.0:
        score += 30
    elif dividend_yield > 2.0:
        score += 20
    elif dividend_yield > 0:
        score += 10
    
    # Debt-to-Equity scoring
    debt_to_equity = safe_get(stock, 'debt_to_equity', 100)
    if debt_to_equity <= 30:
        score += 20
    elif debt_to_equity <= 50:
        score += 15
    elif debt_to_equity <= 80:
        score += 5
    
    # P/E Ratio scoring
    pe_ratio = safe_get(stock, 'pe_ratio', 25)
    if 8 <= pe_ratio <= 15:
        score += 15
    elif 15 < pe_ratio <= 25:
        score += 10
    elif pe_ratio <= 8:
        score += 5
    
    # Sector safety scoring
    conservative_sectors = ['Utilities', 'Consumer Defensive', 'Healthcare', 'Real Estate', 'Consumer Staples']
    sector = safe_get(stock, 'sector', '')
    if sector in conservative_sectors:
        score += 10
    
    return min(score, 100)

def score_growth_seeker(stock):
    score = 0
    
    # Revenue growth scoring
    rev_growth = safe_get(stock, 'rev_growth_5y_pct', 0)
    if rev_growth > 20:
        score += 35
    elif rev_growth > 15:
        score += 30
    elif rev_growth > 10:
        score += 20
    elif rev_growth > 5:
        score += 10
    
    # EBITDA growth scoring
    ebitda_growth = safe_get(stock, 'ebitda_growth_5y_pct', 0)
    if ebitda_growth > 15:
        score += 25
    elif ebitda_growth > 10:
        score += 20
    elif ebitda_growth > 5:
        score += 10
    
    # Growth sector bonus
    growth_sectors = ['Technology', 'Healthcare', 'Consumer Cyclical', 'Communication Services', 'Information Technology']
    sector = safe_get(stock, 'sector', '')
    if sector in growth_sectors:
        score += 20
    
    # P/E tolerance (higher P/E accepted for growth)
    pe_ratio = safe_get(stock, 'pe_ratio', 20)
    if pe_ratio > 25:
        score += 10
    elif pe_ratio > 15:
        score += 8
    
    # Beta acceptance (higher beta = more volatility = more growth potential)
    beta = safe_get(stock, 'beta', 1.0)
    if beta > 1.2:
        score += 10
    elif beta > 1.0:
        score += 8
    
    return min(score, 100)

def score_balanced_allocator(stock):
    score = 0
    
    # Moderate beta preference
    beta = safe_get(stock, 'beta', 1.0)
    if 0.8 <= beta <= 1.2:
        score += 25
    elif 0.6 <= beta <= 1.4:
        score += 15
    else:
        score += 5
    
    # Reasonable P/E range
    pe_ratio = safe_get(stock, 'pe_ratio', 20)
    if 10 <= pe_ratio <= 25:
        score += 25
    elif 8 <= pe_ratio <= 30:
        score += 15
    else:
        score += 5
    
    # Moderate growth expectation
    rev_growth = safe_get(stock, 'rev_growth_5y_pct', 0)
    if 5 <= rev_growth <= 15:
        score += 20
    elif 3 <= rev_growth <= 20:
        score += 15
    else:
        score += 5
    
    # Reasonable debt levels
    debt_to_equity = safe_get(stock, 'debt_to_equity', 100)
    if debt_to_equity <= 60:
        score += 20
    elif debt_to_equity <= 100:
        score += 10
    else:
        score += 0
    
    # Balanced sectors
    balanced_sectors = ['Industrials', 'Financial Services', 'Healthcare', 'Consumer Defensive', 'Financials']
    sector = safe_get(stock, 'sector', '')
    if sector in balanced_sectors:
        score += 10
    
    return min(score, 100)

def score_value_hunter(stock):
    score = 0
    
    # Low P/E preference
    pe_ratio = safe_get(stock, 'pe_ratio', 20)
    if pe_ratio < 12:
        score += 30
    elif pe_ratio < 15:
        score += 20
    elif pe_ratio < 20:
        score += 10
    
    # Profitability
    profit_margins = safe_get(stock, 'profit_margins', 0)
    if profit_margins > 15:
        score += 25
    elif profit_margins > 10:
        score += 20
    elif profit_margins > 5:
        score += 10
    
    # ROE
    return_on_equity = safe_get(stock, 'return_on_equity', 0)
    if return_on_equity > 15:
        score += 20
    elif return_on_equity > 10:
        score += 15
    elif return_on_equity > 5:
        score += 10
    
    # Reasonable debt
    debt_to_equity = safe_get(stock, 'debt_to_equity', 100)
    if debt_to_equity < 50:
        score += 15
    elif debt_to_equity < 80:
        score += 10
    
    # Value sectors
    value_sectors = ['Energy', 'Financial Services', 'Basic Materials', 'Financials', 'Energy']
    sector = safe_get(stock, 'sector', '')
    if sector in value_sectors:
        score += 10
    
    return min(score, 100)

def create_simple_portfolios(stocks_data):
    """Create simple portfolios based on basic criteria with proper error handling"""
    portfolios = {
        "conservative_income": [],
        "growth_seeker": [],
        "balanced_allocator": [],
        "value_hunter": []
    }
    
    if not stocks_data:
        print("❌ No stocks data provided for portfolio creation")
        return portfolios
    
    print(f"📊 Creating portfolios from {len(stocks_data)} stocks...")
    
    valid_stocks = 0
    for stock in stocks_data:
        try:
            # Skip stocks with missing essential data
            if not stock.get('ticker') or not stock.get('sector'):
                continue
                
            # Calculate scores for each persona
            conservative_score = score_conservative_income(stock)
            growth_score = score_growth_seeker(stock)
            balanced_score = score_balanced_allocator(stock)
            value_score = score_value_hunter(stock)
            
            # Add scores to stock data
            stock["conservative_income_score"] = conservative_score
            stock["growth_seeker_score"] = growth_score
            stock["balanced_allocator_score"] = balanced_score
            stock["value_hunter_score"] = value_score
            
            # Add to portfolios if score is good enough
            if conservative_score > 60:
                portfolios["conservative_income"].append(stock)
            if growth_score > 60:
                portfolios["growth_seeker"].append(stock)
            if balanced_score > 60:
                portfolios["balanced_allocator"].append(stock)
            if value_score > 60:
                portfolios["value_hunter"].append(stock)
                
            valid_stocks += 1
            
        except Exception as e:
            print(f"⚠️ Error scoring stock {stock.get('ticker', 'unknown')}: {e}")
            continue
    
    print(f"✅ Successfully scored {valid_stocks} stocks")
    
    # Assign simple equal weights
    for persona, stocks in portfolios.items():
        if stocks:
            weight = 100.0 / len(stocks)
            for stock in stocks:
                stock["weight"] = round(weight, 2)
            print(f"  {persona}: {len(stocks)} stocks")
        else:
            print(f"  {persona}: 0 stocks (no suitable matches)")
    
    return portfolios

# Persona Scoring Task
persona_scoring_task = Task(
    description=(
        "You are given comprehensive fundamental data for stocks in JSON format (as a list of stock dictionaries).\n\n"
        "Score each stock against these 4 investment personas:\n\n"
        "1. CONSERVATIVE INCOME: Focus on low beta, high dividends, low debt, stable sectors\n"
        "2. GROWTH SEEKER: Focus on high revenue growth, EBITDA growth, growth sectors\n"
        "3. BALANCED ALLOCATOR: Balanced across beta, P/E, growth, and debt metrics\n"
        "4. VALUE HUNTER: Focus on low P/E, high profitability, strong ROE\n\n"
        "IMPORTANT: Handle missing data gracefully. If a metric is missing, assume a reasonable default value.\n\n"
        "For each stock, calculate a score (0-100) for each persona.\n"
        "Then create optimized portfolios of 8-12 stocks for each persona with sector diversification.\n"
        "Assign portfolio weights that sum to 100% for each portfolio.\n\n"
        "Return a JSON with this structure:\n"
        "{\n"
        "  \"persona_portfolios\": {\n"
        "    \"conservative_income\": [\n"
        "      {\"ticker\": \"AAPL\", \"name\": \"Apple Inc.\", \"sector\": \"Technology\", \"weight\": 12.5, \"conservative_income_score\": 85, ...},\n"
        "      ...\n"
        "    ],\n"
        "    \"growth_seeker\": [...],\n"
        "    \"balanced_allocator\": [...],\n"
        "    \"value_hunter\": [...]\n"
        "  },\n"
        "  \"scoring_methodology\": \"brief explanation of scoring criteria\"\n"
        "}"
    ),
    expected_output="JSON with optimized portfolios for each investment persona",
    agent=persona_scoring_agent,
    async_execution=False
)

# Add this to the existing agents.py file

# --- Agent 6️⃣: Portfolio Data Extractor Agent (NEW) ------------------------
portfolio_extractor_agent = Agent(
    role="Portfolio Data Extractor",
    goal="Extract structured portfolio data from investment reports and convert it to JSON format for visualization",
    backstory=(
        "You are a financial data analyst specialized in extracting structured information "
        "from investment reports. You can read markdown files, identify portfolio recommendations, "
        "and convert them into clean JSON format that can be used for data visualization."
    ),
    verbose=True,
    allow_delegation=False
)