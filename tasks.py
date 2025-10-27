# Define tasks for each agent with risk tolerance consideration
from crewai import Task
from tools import scraper, sp500_wiki_tool, enhanced_yfinance_tool, tavily_web_search_tool
from agents import market_outlook_parser, sp500_extractor_aligner, fundamental_analyst, market_news_analyst, storytelling_agent

# --- Task 1️⃣: Scrape URL for US Overweight Sectors ---------------
parse_outlook_task = Task(
    description=(
        "Go to the given market outlook webpage: {market_outlook_url}. "
        "Identify which sectors are labeled as 'Overweight' for US "
        "Return them as a Python dictionary, e.g. {'US': ['Technology','Healthcare']}."
    ),
    expected_output="A Python dictionary of markets and corresponding sectors marked as 'Overweight'.",
    tools=[scraper],
    agent=market_outlook_parser
)

# --- Task 2️⃣: Identify Stocks in Overweight Sectors (FIXED FORMAT) --------------
extract_and_align_task = Task(
    description=(
        "You are given a list of overweight sectors from the previous task. "
        "Your job is to use the sp500_wiki_tool to fetch the S&P500 company list and sectors, "
        "and identify which of them belong to the overweight sectors for only US market from the previous task.\n\n"
        "👉 IMPORTANT: Your final output MUST be a **valid JSON string of a DICTIONARY** (not a list). "
        "The JSON must map each stock ticker (string) to its information dictionary.\n"
        "Strictly match this format:\n\n"
        "{\n"
        "  \"ABT\": {\n"
        "    \"name\": \"Abbott Laboratories\",\n"
        "    \"sector\": \"Health Care\"\n"
        "  },\n"
        "  \"ACN\": {\n"
        "    \"name\": \"Accenture\",\n"
        "    \"sector\": \"Information Technology\"\n"
        "  }\n"
        "}\n\n"
        "Do NOT return a list format. Do NOT include any explanations, markdown formatting, code fences, or text outside this JSON. "
        "Ensure that the JSON is valid and can be parsed by Python's `json.loads()` without modification."
    ),
    expected_output=(
        "A JSON dictionary mapping stock tickers to their information (name, sector). "
        "Only valid JSON dictionary should be produced — no markdown or text around it."
    ),
    tools=[sp500_wiki_tool],
    agent=sp500_extractor_aligner
)

# --- Task 3️⃣: Analyze and Rank Stocks Fundamentally (ENHANCED) --------------
fundamental_analysis_task = Task(
    description=(
        "You are given a JSON dictionary mapping stock tickers to their information, provided as the `previous_task_output`.\n\n"
        "Your goal is to use the `enhanced_yfinance_tool` to retrieve comprehensive financial fundamentals for every stock ticker listed. "
        "You must query each ticker using the tool and aggregate the results into a single JSON object.\n\n"
        "Each stock dictionary must include the following enhanced metrics:\n"
        "- name\n"
        "- sector\n"
        "- beta\n"
        "- pe_ratio\n"
        "- debt_to_equity\n"
        "- market_cap\n"
        "- dividend_yield\n"
        "- profit_margins\n"
        "- return_on_equity\n"
        "- rev_growth_5y_pct\n"
        "- ebitda_growth_5y_pct\n\n"
        "👉 IMPORTANT:\n"
        "- Your final output MUST be a **valid JSON string of a LIST** of stock dictionaries.\n"
        "- Example:\n"
        "[\n"
        "  {\n"
        "    \"ticker\": \"AAPL\",\n"
        "    \"name\": \"Apple Inc.\",\n"
        "    \"sector\": \"Technology\",\n"
        "    \"beta\": 1.09,\n"
        "    \"pe_ratio\": 39.81,\n"
        "    \"debt_to_equity\": 154.49,\n"
        "    \"market_cap\": 2800000000000,\n"
        "    \"dividend_yield\": 0.55,\n"
        "    \"profit_margins\": 25.31,\n"
        "    \"return_on_equity\": 147.39,\n"
        "    \"rev_growth_5y_pct\": -2.11,\n"
        "    \"ebitda_growth_5y_pct\": 1.07\n"
        "  }\n"
        "]\n\n"
        "Do NOT include any explanations, markdown formatting, code fences, or text outside this JSON. "
        "Ensure that the JSON is valid and can be parsed by Python's `json.loads()` without modification."
    ),
    expected_output=(
        "A JSON list of dictionaries containing comprehensive financial fundamentals for each stock. "
        "Only valid JSON, no extra text."
    ),
    tools=[enhanced_yfinance_tool],
    agent=fundamental_analyst
)

# --- Task 4️⃣: Get Market Sentiments (UPDATED FORMAT) ------------------------
news_analysis_task = Task(
    description=(
        "You are given a JSON list of stock dictionaries with comprehensive financial data, "
        "provided as the `previous_task_output`.\n\n"
        "Your job is to collect and summarize the latest market news for each of these stock tickers.\n\n"
        "You MUST only use the `tavily_web_search_tool`.\n\n"
        "For each stock ticker:\n"
        "- Retrieve the 3–5 most recent and relevant news articles, headlines, or analyst reports.\n"
        "- Summarize the general market sentiment (e.g., positive, neutral, negative).\n"
        "- Identify key themes such as earnings performance, guidance, regulatory updates, or innovation.\n\n"
        "👉 IMPORTANT OUTPUT REQUIREMENTS:\n"
        "- Your final answer MUST be a **valid JSON object only**, no markdown, no code fences, no explanations.\n"
        "- The JSON must map each stock ticker to a dictionary containing the following keys:\n"
        "  * 'recent_headlines' → list of 3–5 concise news headlines\n"
        "  * 'summary' → short paragraph (2–3 sentences) summarizing the news context\n"
        "  * 'sentiment' → one of ['positive', 'neutral', 'negative']\n\n"
        "✅ Example JSON structure:\n"
        "{\n"
        "  \"AAPL\": {\n"
        "    \"recent_headlines\": [\n"
        "      \"Apple announces new Mac lineup powered by M4 chip\",\n"
        "      \"Strong Q3 earnings beat Wall Street expectations\"\n"
        "    ],\n"
        "    \"summary\": \"Apple's latest Mac release and better-than-expected Q3 results boosted investor confidence.\",\n"
        "    \"sentiment\": \"positive\"\n"
        "  }\n"
        "}\n\n"
        "⚠️ DO NOT include any additional commentary, markdown formatting, or text outside of this JSON. "
        "Ensure your JSON is valid and can be parsed directly by Python's `json.loads()`."
    ),
    expected_output=(
        "A valid JSON dictionary mapping each stock ticker to a sub-dictionary containing recent_headlines, "
        "summary, and sentiment fields. No markdown, explanations, or code fences."
    ),
    tools=[tavily_web_search_tool],
    agent=market_news_analyst
)

# --- Task 5️⃣: Create Investment Narrative (UPDATED) ------------------------
storytelling_task = Task(
    description=(
        "You are given persona-based portfolio recommendations with comprehensive stock data.\n\n"
        "Create a detailed investment report covering all investment personas:\n"
        "1. 🛡️ Conservative Income Investor\n"
        "2. 🚀 Growth Seeker\n"
        "3. ⚖️ Balanced Allocator\n"
        "4. 💰 Value Hunter\n\n"
        "For each persona, provide:\n"
        "- Investment philosophy and risk profile\n"
        "- Recommended stocks with portfolio weights\n"
        "- Key financial metrics for each stock\n"
        "- Investment rationale based on fundamentals\n"
        "- Sector allocation analysis\n\n"
        "Structure the report with clear sections and use markdown formatting."
    ),
    expected_output=(
        "A comprehensive markdown investment report covering all four investment personas, "
        "with detailed stock recommendations, metrics, and investment rationales."
    ),
    agent=storytelling_agent,
    async_execution=False,
    output_file="enhanced_investment_report.md"
)

# Add this to the existing tasks.py file
from tools import markdown_reader_tool
from agents import portfolio_extractor_agent

# --- Task 7️⃣: Markdown to JSON Conversion Task (NEW) ------------------------
markdown_processing_task = Task(
    description=(
        "Read the enhanced_investment_report.md file and extract all portfolio recommendations. "
        "Convert the investment report into a structured JSON format that can be used for visualization.\n\n"
        
        "The JSON should have this exact structure:\n"
        "{\n"
        '  "persona_portfolios": {\n'
        '    "conservative_income": [\n'
        '      {\n'
        '        "ticker": "AAPL",\n'
        '        "name": "Apple Inc.",\n'
        '        "sector": "Technology",\n'
        '        "weight": 12.5,\n'
        '        "pe_ratio": 25.0,\n'
        '        "beta": 1.2,\n'
        '        "dividend_yield": 0.6,\n'
        '        "debt_to_equity": 150.0,\n'
        '        "rev_growth_5y_pct": 8.7,\n'
        '        "conservative_income_score": 75\n'
        '      }\n'
        '    ],\n'
        '    "growth_seeker": [...],\n'
        '    "balanced_allocator": [...],\n'
        '    "value_hunter": [...]\n'
        '  }\n'
        "}\n\n"
        
        "Key requirements:\n"
        "1. Extract ALL recommended stocks from each portfolio section\n"
        "2. Include all available financial metrics (P/E, Beta, Dividend Yield, etc.)\n"
        "3. Calculate portfolio weights that sum to 100% for each persona\n"
        "4. Assign persona scores based on how well each stock fits the investment style\n"
        "5. If metrics are missing, use reasonable defaults based on the stock's sector\n"
        "6. Ensure the output is valid JSON that can be parsed by Python's json.loads()\n\n"
        
        "Focus on these portfolio sections:\n"
        "- 🛡️ Conservative Income Portfolio\n"
        "- 🚀 Growth Seeker Portfolio  \n"
        "- ⚖️ Balanced Allocator Portfolio\n"
        "- 💰 Value Hunter Portfolio\n"
    ),
    expected_output="A valid JSON string containing structured portfolio data for all investment personas",
    agent=portfolio_extractor_agent,
    tools=[markdown_reader_tool],
    async_execution=False
)