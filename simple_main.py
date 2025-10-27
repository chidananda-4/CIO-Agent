from crewai import Crew, Process
from tools import sp500_wiki_tool, enhanced_yfinance_tool
from agents import sp500_extractor_aligner, fundamental_analyst, persona_scoring_agent
from tasks import extract_and_align_task, fundamental_analysis_task
from agents import persona_scoring_task
from dotenv import load_dotenv
import json

load_dotenv()

def run_simple_analysis():
    """Run a simplified version that's more likely to work"""
    print("🚀 Starting simplified analysis...")
    
    # Step 1: Get S&P 500 stocks (bypass market outlook for now)
    print("1. Fetching S&P 500 stocks...")
    try:
        sp500_stocks = sp500_wiki_tool._run()
        print(f"✅ Found {len(sp500_stocks)} S&P 500 stocks")
        
        # Convert to the expected format
        stocks_dict = {}
        for stock in sp500_stocks[:20]:  # Limit to 20 for testing
            if isinstance(stock, dict) and 'ticker' in stock:
                stocks_dict[stock['ticker']] = {
                    'name': stock.get('name', ''),
                    'sector': stock.get('sector', '')
                }
        
        print(f"📊 Sample stocks: {list(stocks_dict.keys())[:5]}")
        
    except Exception as e:
        print(f"❌ Failed to get S&P 500 stocks: {e}")
        return {}

    # Step 2: Get fundamentals
    print("2. Analyzing fundamentals...")
    try:
        fundamentals_result = enhanced_yfinance_tool._run(json.dumps(stocks_dict))
        print(f"✅ Fundamentals analysis completed")
        
        # Parse the results
        if fundamentals_result and fundamentals_result != "[]":
            stocks_data = json.loads(fundamentals_result)
            print(f"📈 Got fundamentals for {len(stocks_data)} stocks")
        else:
            print("❌ No fundamentals data returned")
            return {}
            
    except Exception as e:
        print(f"❌ Fundamentals analysis failed: {e}")
        return {}

    # Step 3: Persona scoring (simplified)
    print("3. Scoring for personas...")
    try:
        # Create simple persona portfolios based on metrics
        portfolios = create_simple_portfolios(stocks_data)
        print(f"✅ Created portfolios for {len(portfolios)} personas")
        return portfolios
        
    except Exception as e:
        print(f"❌ Persona scoring failed: {e}")
        return {}

def create_simple_portfolios(stocks_data):
    """Create simple portfolios based on basic criteria"""
    from agents import score_conservative_income, score_growth_seeker, score_balanced_allocator, score_value_hunter
    
    portfolios = {
        "conservative_income": [],
        "growth_seeker": [],
        "balanced_allocator": [],
        "value_hunter": []
    }
    
    for stock in stocks_data:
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
    
    # Assign simple equal weights
    for persona, stocks in portfolios.items():
        if stocks:
            weight = 100.0 / len(stocks)
            for stock in stocks:
                stock["weight"] = round(weight, 2)
    
    return portfolios

if __name__ == "__main__":
    portfolios = run_simple_analysis()
    print(f"\n🎯 Final Portfolios:")
    for persona, stocks in portfolios.items():
        print(f"  {persona}: {len(stocks)} stocks")