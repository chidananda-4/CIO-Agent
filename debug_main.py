from crewai import Crew, Process
from tools import scraper, sp500_wiki_tool, enhanced_yfinance_tool, tavily_web_search_tool
from agents import market_outlook_parser, sp500_extractor_aligner, fundamental_analyst, market_news_analyst, storytelling_agent
from tasks import parse_outlook_task, extract_and_align_task, fundamental_analysis_task, news_analysis_task, storytelling_task
from agents import persona_scoring_agent, persona_scoring_task
from dotenv import load_dotenv
import json
import sys

load_dotenv()

def debug_workflow_step_by_step():
    """Run the workflow step by step to debug where it fails"""
    print("🔍 Starting debug workflow...")
    
    # Test each component individually
    print("\n1. Testing Market Outlook Parser...")
    try:
        market_crew = Crew(
            agents=[market_outlook_parser],
            tasks=[parse_outlook_task],
            process=Process.sequential,
            verbose=True
        )
        market_result = market_crew.kickoff(inputs={
            "market_outlook_url": "https://www.sc.com/in/market-outlook/global-market-outlook-26-9-2025/?mvog=1"
        })
        print(f"Market Result: {market_result}")
    except Exception as e:
        print(f"❌ Market outlook failed: {e}")
        return None

    print("\n2. Testing S&P 500 Extractor...")
    try:
        # Use mock overweight sectors for testing
        mock_overweight = {'US': ['Technology', 'Healthcare', 'Financial Services']}
        
        sp500_crew = Crew(
            agents=[sp500_extractor_aligner],
            tasks=[extract_and_align_task],
            process=Process.sequential,
            verbose=True
        )
        sp500_result = sp500_crew.kickoff(inputs={
            "overweight_sectors": mock_overweight
        })
        print(f"S&P 500 Result: {sp500_result}")
        
        # Parse the result to see if we got stocks
        if hasattr(sp500_result, 'raw'):
            stocks_data = json.loads(sp500_result.raw)
            print(f"Found {len(stocks_data) if isinstance(stocks_data, dict) else 'unknown'} stocks")
        else:
            print("No raw data in result")
            
    except Exception as e:
        print(f"❌ S&P 500 extraction failed: {e}")
        return None

    print("\n3. Testing Fundamentals Analysis...")
    try:
        # Use a small test set of stocks
        test_stocks = {
            "AAPL": {"name": "Apple Inc.", "sector": "Technology"},
            "MSFT": {"name": "Microsoft", "sector": "Technology"},
            "JNJ": {"name": "Johnson & Johnson", "sector": "Healthcare"}
        }
        
        fundamental_crew = Crew(
            agents=[fundamental_analyst],
            tasks=[fundamental_analysis_task],
            process=Process.sequential,
            verbose=True
        )
        fundamental_result = fundamental_crew.kickoff(inputs={
            "stocks_json": json.dumps(test_stocks)
        })
        print(f"Fundamentals Result: {fundamental_result}")
        
    except Exception as e:
        print(f"❌ Fundamentals analysis failed: {e}")
        return None

    return "Debug completed"

if __name__ == "__main__":
    result = debug_workflow_step_by_step()
    print(f"\n🎯 Final Debug Result: {result}")