import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import numpy as np
import time
import sys
import os
import re

# Add the current directory to Python path to import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Mock data for demonstration
MOCK_PORTFOLIOS = {
    "conservative_income": [
        {
            "ticker": "JNJ", "name": "Johnson & Johnson", "sector": "Healthcare", 
            "weight": 12.5, "conservative_income_score": 88,
            "pe_ratio": 15.2, "beta": 0.65, "dividend_yield": 2.8, 
            "debt_to_equity": 45.2, "market_cap": 380000000000,
            "profit_margins": 18.5, "return_on_equity": 25.1,
            "rev_growth_5y_pct": 4.2, "ebitda_growth_5y_pct": 5.1
        },
        {
            "ticker": "PG", "name": "Procter & Gamble", "sector": "Consumer Defensive", 
            "weight": 11.2, "conservative_income_score": 85,
            "pe_ratio": 24.8, "beta": 0.42, "dividend_yield": 2.5, 
            "debt_to_equity": 32.1, "market_cap": 350000000000,
            "profit_margins": 17.2, "return_on_equity": 28.5,
            "rev_growth_5y_pct": 3.8, "ebitda_growth_5y_pct": 4.2
        }
    ],
    "growth_seeker": [
        {
            "ticker": "AAPL", "name": "Apple Inc.", "sector": "Technology", 
            "weight": 15.0, "growth_seeker_score": 92,
            "pe_ratio": 28.5, "beta": 1.22, "dividend_yield": 0.6, 
            "debt_to_equity": 142.3, "market_cap": 2800000000000,
            "profit_margins": 25.3, "return_on_equity": 147.4,
            "rev_growth_5y_pct": 8.7, "ebitda_growth_5y_pct": 10.2
        },
        {
            "ticker": "MSFT", "name": "Microsoft", "sector": "Technology", 
            "weight": 14.5, "growth_seeker_score": 89,
            "pe_ratio": 32.1, "beta": 0.88, "dividend_yield": 0.8, 
            "debt_to_equity": 38.9, "market_cap": 2100000000000,
            "profit_margins": 33.5, "return_on_equity": 35.2,
            "rev_growth_5y_pct": 14.2, "ebitda_growth_5y_pct": 16.8
        }
    ],
    "balanced_allocator": [
        {
            "ticker": "V", "name": "Visa", "sector": "Financial Services", 
            "weight": 11.8, "balanced_allocator_score": 86,
            "pe_ratio": 30.2, "beta": 0.98, "dividend_yield": 0.8, 
            "debt_to_equity": 52.3, "market_cap": 500000000000,
            "profit_margins": 51.2, "return_on_equity": 45.8,
            "rev_growth_5y_pct": 12.3, "ebitda_growth_5y_pct": 13.7
        }
    ],
    "value_hunter": [
        {
            "ticker": "BRK.B", "name": "Berkshire Hathaway", "sector": "Financial Services", 
            "weight": 16.2, "value_hunter_score": 91,
            "pe_ratio": 9.2, "beta": 0.88, "dividend_yield": 0.0, 
            "debt_to_equity": 24.1, "market_cap": 780000000000,
            "profit_margins": 12.8, "return_on_equity": 8.5,
            "rev_growth_5y_pct": 7.4, "ebitda_growth_5y_pct": 9.1
        }
    ]
}

def get_markdown_content():
    """Read and return the content of the markdown file"""
    try:
        if not os.path.exists("enhanced_investment_report.md"):
            return "## 📄 No Investment Report Found\n\nPlease run the CrewAI workflow first to generate the investment report."
        
        with open("enhanced_investment_report.md", 'r', encoding='utf-8') as file:
            content = file.read()
        
        if not content.strip():
            return "## 📄 Empty Report\n\nThe investment report exists but is empty. Please regenerate the report."
        
        return content
    except Exception as e:
        return f"## ❌ Error Reading Report\n\nError: {str(e)}"

def process_markdown_with_agent():
    """Process markdown file using AI agent and return portfolio data"""
    try:
        # Try to import the necessary modules
        try:
            from crewai import Crew, Process
            from tools import markdown_reader_tool
            from agents import portfolio_extractor_agent
            from tasks import markdown_processing_task
        except ImportError as e:
            st.error(f"❌ Import error: {e}")
            return {}
        
        # Create a dedicated crew for markdown processing
        markdown_crew = Crew(
            agents=[portfolio_extractor_agent],
            tasks=[markdown_processing_task],
            process=Process.sequential,
            verbose=True
        )
        
        st.info("🔄 AI Agent is processing the investment report...")
        result = markdown_crew.kickoff()
        
        # Extract JSON from result
        if hasattr(result, 'raw'):
            json_str = result.raw
        else:
            json_str = str(result)
        
        # Try to parse the JSON
        try:
            portfolios_data = json.loads(json_str)
            st.success("✅ AI Agent successfully extracted portfolio data")
            return portfolios_data.get("persona_portfolios", {})
        except json.JSONDecodeError:
            # Try to extract JSON from the text
            json_match = re.search(r'\{.*\}', json_str, re.DOTALL)
            if json_match:
                portfolios_data = json.loads(json_match.group())
                st.success("✅ Extracted JSON from agent response")
                return portfolios_data.get("persona_portfolios", {})
            else:
                st.error("❌ Could not extract valid JSON from agent response")
                return {}
                
    except Exception as e:
        st.error(f"❌ Error in markdown processing: {e}")
        return {}

def quick_markdown_fallback():
    """Quick fallback method using simple parsing"""
    try:
        with open("enhanced_investment_report.md", 'r', encoding='utf-8') as file:
            content = file.read()
        
        # Simple extraction of mentioned tickers
        tickers = re.findall(r'\b[A-Z]{2,4}\b', content)
        common_tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'JNJ', 'JPM', 'V', 'PG', 'XOM']
        
        found_tickers = [t for t in tickers if t in common_tickers]
        found_tickers = list(set(found_tickers))[:8]  # Limit to 8 unique tickers
        
        if not found_tickers:
            return {}
        
        # Create simple portfolios
        portfolios = {
            "conservative_income": [],
            "growth_seeker": [],
            "balanced_allocator": [],
            "value_hunter": []
        }
        
        # Distribute tickers
        for i, ticker in enumerate(found_tickers):
            portfolio_type = list(portfolios.keys())[i % 4]
            
            stock_data = {
                "ticker": ticker,
                "name": f"Company {ticker}",
                "sector": "Various",
                "weight": round(100.0 / (len(found_tickers) // 4), 2),
                "pe_ratio": 15.0 + (i * 3),
                "beta": 0.7 + (i * 0.15),
                "dividend_yield": 1.0 + (i * 0.5),
                "debt_to_equity": 40.0 + (i * 20),
                "rev_growth_5y_pct": 5.0 + (i * 3),
                f"{portfolio_type}_score": 70 + (i * 3)
            }
            
            portfolios[portfolio_type].append(stock_data)
        
        st.success(f"✅ Quick fallback created {len(found_tickers)} stocks")
        return portfolios
        
    except Exception as e:
        st.error(f"❌ Quick fallback failed: {e}")
        return {}

def try_ai_analysis():
    """Use AI agent to process markdown and generate visualization data"""
    try:
        # Check if report exists
        if not os.path.exists("enhanced_investment_report.md"):
            st.warning("⚠️ No investment report found. Using demonstration data.")
            return MOCK_PORTFOLIOS
        
        # First try AI agent processing
        with st.spinner("🤖 AI agent is reading and analyzing the investment report..."):
            portfolios = process_markdown_with_agent()
        
        if portfolios and any(len(stocks) > 0 for stocks in portfolios.values()):
            return portfolios
        else:
            # Try quick parsing as fallback
            st.warning("⚠️ AI processing failed, trying quick fallback...")
            portfolios = quick_markdown_fallback()
            if portfolios and any(len(stocks) > 0 for stocks in portfolios.values()):
                return portfolios
            else:
                st.warning("⚠️ Could not extract data from report. Using demonstration data.")
                return MOCK_PORTFOLIOS
                
    except Exception as e:
        st.error(f"❌ Error in AI analysis: {e}")
        st.info("🔧 Falling back to demonstration data.")
        return MOCK_PORTFOLIOS

def check_report_quality():
    """Check if the report exists and has content"""
    if not os.path.exists("enhanced_investment_report.md"):
        return "missing"
    
    try:
        with open("enhanced_investment_report.md", 'r', encoding='utf-8') as file:
            content = file.read()
        
        if len(content.strip()) < 100:
            return "empty"
        
        # Check if it has portfolio sections
        has_portfolios = any(keyword in content for keyword in 
                           ['Conservative', 'Growth', 'Balanced', 'Value', 'AAPL', 'MSFT'])
        
        return "good" if has_portfolios else "poor"
        
    except:
        return "error"

# Initialize session state
def init_session_state():
    """Initialize all session state variables"""
    if 'portfolios' not in st.session_state:
        st.session_state.portfolios = {}
    if 'using_ai_data' not in st.session_state:
        st.session_state.using_ai_data = False
    if 'analysis_complete' not in st.session_state:
        st.session_state.analysis_complete = False
    if 'selected_persona' not in st.session_state:
        st.session_state.selected_persona = "conservative_income"

# Page configuration
st.set_page_config(
    page_title="AI Investment Portfolio Advisor",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Simple CSS for better styling
st.markdown("""
<style>
    .persona-card {
        background-color: #1f77b4;
        color: white;
        padding: 1.5rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
    .portfolio-summary {
        background-color: #2e8b57;
        color: white;
        padding: 1.5rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
    .main-header {
        text-align: center;
        color: #1f77b4;
        margin-bottom: 2rem;
    }
    .markdown-content {
        background-color: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border: 1px solid #dee2e6;
        max-height: 600px;
        overflow-y: auto;
    }
</style>
""", unsafe_allow_html=True)

# Investment Personas Description
PERSONA_DESCRIPTIONS = {
    "conservative_income": {
        "name": "🛡️ Conservative Income Investor",
        "description": "Focus on capital preservation and steady income. Prefers low volatility, high dividends, and stable sectors.",
        "risk_level": "Low",
        "ideal_for": "Retirees, risk-averse investors",
        "key_metrics": ["Low Beta", "High Dividend Yield", "Low Debt", "Stable P/E Ratios"],
        "color": "#1f77b4"
    },
    "growth_seeker": {
        "name": "🚀 Growth Seeker", 
        "description": "Seeks capital appreciation through high-growth companies. Accepts higher volatility for potential returns.",
        "risk_level": "High",
        "ideal_for": "Young investors, long-term horizon",
        "key_metrics": ["Revenue Growth", "EBITDA Growth", "Innovative Sectors"],
        "color": "#ff6b6b"
    },
    "balanced_allocator": {
        "name": "⚖️ Balanced Allocator",
        "description": "Balances growth and income with moderate risk. Diversified across sectors and metrics.",
        "risk_level": "Moderate", 
        "ideal_for": "Middle-aged investors, balanced approach",
        "key_metrics": ["Moderate Beta", "Reasonable P/E", "Steady Growth"],
        "color": "#4ecdc4"
    },
    "value_hunter": {
        "name": "💰 Value Hunter",
        "description": "Looks for undervalued opportunities with strong fundamentals. Patient, contrarian approach.",
        "risk_level": "Moderate-High",
        "ideal_for": "Value investors, contrarian thinkers", 
        "key_metrics": ["Low P/E", "High Profitability", "Strong ROE"],
        "color": "#ffa500"
    }
}

def create_portfolio_visualization(portfolio, persona_key):
    """Create comprehensive visualizations for the portfolio"""
    if not portfolio:
        st.warning("No portfolio data available for visualization.")
        return
    
    df = pd.DataFrame(portfolio)
    
    # Create tabs for different visualizations - NOW INCLUDING MARKDOWN CONTENT
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Portfolio Allocation", 
        "📈 Key Metrics", 
        "🏢 Sector Breakdown", 
        "🎯 Stock Details",
        "📄 Comprhensive Investment Report"
    ])
    
    with tab1:
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Pie chart for portfolio weights
            fig_weights = px.pie(df, values='weight', names='ticker', 
                               title=f"Portfolio Allocation - {PERSONA_DESCRIPTIONS[persona_key]['name']}",
                               color_discrete_sequence=[PERSONA_DESCRIPTIONS[persona_key]['color']])
            fig_weights.update_traces(textposition='inside', textinfo='percent+label')
            st.plotly_chart(fig_weights, use_container_width=True)
        
        with col2:
            st.subheader("Portfolio Summary")
            total_weight = df['weight'].sum()
            avg_pe = df['pe_ratio'].mean() if 'pe_ratio' in df.columns and not df['pe_ratio'].isna().all() else None
            avg_beta = df['beta'].mean() if 'beta' in df.columns and not df['beta'].isna().all() else None
            avg_dividend = df['dividend_yield'].mean() if 'dividend_yield' in df.columns and not df['dividend_yield'].isna().all() else None
            
            st.metric("Total Stocks", len(df))
            st.metric("Total Weight", f"{total_weight:.1f}%")
            if avg_pe:
                st.metric("Avg P/E Ratio", f"{avg_pe:.1f}")
            if avg_beta:
                st.metric("Avg Beta", f"{avg_beta:.2f}")
            if avg_dividend:
                st.metric("Avg Dividend Yield", f"{avg_dividend:.2f}%")
    
    with tab2:
        # Bar charts for available metrics
        available_metrics = []
        if 'pe_ratio' in df.columns and not df['pe_ratio'].isna().all():
            available_metrics.append(('pe_ratio', 'P/E Ratio', 'Viridis'))
        if 'beta' in df.columns and not df['beta'].isna().all():
            available_metrics.append(('beta', 'Beta', 'RdBu_r'))
        if 'dividend_yield' in df.columns and not df['dividend_yield'].isna().all():
            available_metrics.append(('dividend_yield', 'Dividend Yield %', 'Greens'))
        if 'rev_growth_5y_pct' in df.columns and not df['rev_growth_5y_pct'].isna().all():
            available_metrics.append(('rev_growth_5y_pct', 'Revenue Growth %', 'Blues'))
        
        for i in range(0, len(available_metrics), 2):
            cols = st.columns(2)
            for j, (metric, title, color_scale) in enumerate(available_metrics[i:i+2]):
                with cols[j]:
                    fig = px.bar(df, x='ticker', y=metric, 
                                title=title,
                                color=metric,
                                color_continuous_scale=color_scale)
                    fig.update_layout(xaxis_title="Stock Ticker", yaxis_title=title)
                    st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        if 'sector' in df.columns:
            col1, col2 = st.columns([2, 1])
            
            with col1:
                # Sector breakdown
                sector_counts = df['sector'].value_counts()
                fig_sectors = px.bar(x=sector_counts.index, y=sector_counts.values,
                                   title="Sector Distribution in Portfolio",
                                   color=sector_counts.index,
                                   color_discrete_sequence=px.colors.qualitative.Set3)
                fig_sectors.update_layout(xaxis_title="Sectors", yaxis_title="Number of Stocks")
                st.plotly_chart(fig_sectors, use_container_width=True)
            
            with col2:
                st.subheader("Sector Allocation")
                for sector, count in sector_counts.items():
                    st.write(f"**{sector}**: {count} stock(s)")
        else:
            st.info("Sector information not available in the portfolio data.")
    
    with tab4:
        st.subheader("Stock Details")
        for stock in portfolio:
            with st.expander(f"{stock['ticker']} - {stock['name']}"):
                col1, col2 = st.columns(2)
                
                with col1:
                    if stock.get('pe_ratio'):
                        st.metric("P/E Ratio", f"{stock['pe_ratio']}")
                    if stock.get('beta'):
                        st.metric("Beta", f"{stock['beta']}")
                    if stock.get('weight'):
                        st.metric("Portfolio Weight", f"{stock['weight']:.1f}%")
                
                with col2:
                    if stock.get('dividend_yield'):
                        st.metric("Dividend Yield", f"{stock['dividend_yield']:.2f}%")
                    if stock.get('debt_to_equity'):
                        st.metric("Debt/Equity", f"{stock['debt_to_equity']}")
                    if stock.get('sector') and stock['sector'] != 'Unknown':
                        st.metric("Sector", stock['sector'])
    
    with tab5:
        st.subheader("📄 Full Investment Report")
        
        # Get markdown content
        markdown_content = get_markdown_content()
        
        # Display file info
        if os.path.exists("enhanced_investment_report.md"):
            file_stats = os.stat("enhanced_investment_report.md")
            file_size = file_stats.st_size
            file_modified = time.ctime(file_stats.st_mtime)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("File Size", f"{file_size} bytes")
            with col2:
                st.metric("Last Modified", file_modified)
            with col3:
                line_count = len(markdown_content.split('\n'))
                st.metric("Lines", line_count)
        
        # Display the markdown content in a scrollable container
        st.markdown('<div class="markdown-content">', unsafe_allow_html=True)
        st.markdown(markdown_content)
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Download button for the markdown file
        if os.path.exists("enhanced_investment_report.md"):
            with open("enhanced_investment_report.md", "r", encoding="utf-8") as file:
                markdown_data = file.read()
            
            st.download_button(
                label="💾 Download Full Report",
                data=markdown_data,
                file_name="enhanced_investment_report.md",
                mime="text/markdown",
                use_container_width=True
            )

def main():
    # Initialize session state
    init_session_state()
    
    # Header
    st.markdown('<h1 class="main-header">🤖 AI Investment Portfolio Advisor</h1>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("🎯 Investment Style Selection")
        
        persona_options = {
            "conservative_income": "🛡️ Conservative Income",
            "growth_seeker": "🚀 Growth Seeker", 
            "balanced_allocator": "⚖️ Balanced Allocator",
            "value_hunter": "💰 Value Hunter"
        }
        
        selected_persona = st.selectbox(
            "Choose Your Investment Style:",
            options=list(persona_options.keys()),
            format_func=lambda x: persona_options[x],
            key="persona_selector"
        )
        
        # Update session state
        st.session_state.selected_persona = selected_persona
        
        st.markdown("---")
        st.header("🔧 Data Source")
        
        data_source = st.radio(
            "Choose data source:",
            ["AI-Generated Report", "Demo Data"],
            help="Use the latest AI-generated report or demonstration data"
        )
        
        if st.button("🔄 Load Portfolio Data", type="primary", use_container_width=True):
            if data_source == "AI-Generated Report":
                st.session_state.portfolios = try_ai_analysis()
                st.session_state.using_ai_data = True
            else:
                st.session_state.portfolios = MOCK_PORTFOLIOS
                st.session_state.using_ai_data = False
            st.session_state.analysis_complete = True
        
        # Show report status
        st.markdown("---")
        st.header("📊 Report Analysis")
        
        report_quality = check_report_quality()
        if report_quality == "missing":
            st.error("❌ No investment report found")
        elif report_quality == "empty":
            st.error("❌ Report file is empty")
        elif report_quality == "poor":
            st.warning("⚠️ Report may not contain portfolio data")
        elif report_quality == "good":
            st.success("✅ Report looks good for analysis")
        elif report_quality == "error":
            st.error("❌ Error reading report")
        
        if report_quality in ["good", "poor"]:
            if st.button("🔍 Analyze Report with AI", type="secondary", use_container_width=True):
                with st.spinner("AI agent is analyzing the report..."):
                    st.session_state.portfolios = try_ai_analysis()
                    st.session_state.using_ai_data = True
                    st.session_state.analysis_complete = True
        
        st.markdown("---")
        st.header("ℹ️ About")
        st.info("""
        **Data Sources:**
        - **AI-Generated Report**: Uses actual CrewAI analysis
        - **Demo Data**: Pre-loaded sample portfolios
        
        **Visualizations include:**
        - Portfolio allocation charts
        - Financial metrics comparison
        - Sector diversification
        - Stock-level details
        - Full Comprhensive Investment Report
        """)
    
    # Main content area
    
    # Display AI data indicator
    if st.session_state.get('using_ai_data', False):
        st.success("🤖 Using AI-Generated Analysis")
    
    # Display persona description
    if st.session_state.selected_persona:
        persona_info = PERSONA_DESCRIPTIONS[st.session_state.selected_persona]
        
        st.markdown(f"""
        <div class="persona-card">
            <h2 style="color: white;">{persona_info['name']}</h2>
            <p style="color: white;"><strong>Description:</strong> {persona_info['description']}</p>
            <p style="color: white;"><strong>Risk Level:</strong> {persona_info['risk_level']}</p>
            <p style="color: white;"><strong>Ideal For:</strong> {persona_info['ideal_for']}</p>
            <p style="color: white;"><strong>Key Metrics:</strong> {', '.join(persona_info['key_metrics'])}</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Display portfolio data
    if st.session_state.portfolios and st.session_state.analysis_complete:
        portfolio = st.session_state.portfolios.get(st.session_state.selected_persona, [])
        
        if portfolio:
            st.markdown(f"""
            <div class="portfolio-summary">
                <h3 style="color: white;">📈 {PERSONA_DESCRIPTIONS[st.session_state.selected_persona]['name']}</h3>
                <p style="color: white;"><strong>{len(portfolio)} Recommended Stocks</strong> | Total Allocation: 100%</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Visualizations
            create_portfolio_visualization(portfolio, st.session_state.selected_persona)
            
            # Export option
            col1, col2 = st.columns(2)
            with col1:
                st.download_button(
                    label="📥 Download Portfolio as CSV",
                    data=pd.DataFrame(portfolio).to_csv(index=False),
                    file_name=f"{st.session_state.selected_persona}_portfolio.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            with col2:
                if os.path.exists("enhanced_investment_report.md"):
                    with open("enhanced_investment_report.md", "r", encoding="utf-8") as file:
                        markdown_data = file.read()
                    st.download_button(
                        label="📄 Download Full Report",
                        data=markdown_data,
                        file_name="enhanced_investment_report.md",
                        mime="text/markdown",
                        use_container_width=True
                    )
        else:
            st.warning(f"No portfolio found for {persona_options[st.session_state.selected_persona]}.")
    else:
        # Welcome screen
        st.markdown("""
        ## 🎯 Welcome to AI Investment Portfolio Visualizer
        
        This app visualizes AI-generated investment portfolios from CrewAI analysis.
        
        ### How to get started:
        1. **Select your investment style** from the sidebar
        2. **Choose data source** - AI report or demo data
        3. **Click "Load Portfolio Data"**
        4. **Explore** interactive visualizations including the full report
        
        ### 📊 What you'll see:
        - Personalized stock recommendations
        - Financial metrics and comparisons
        - Sector diversification analysis
        - Interactive charts and graphs
        - **Full investment Comprhensive Investment Report**
        """)
        
        # Show report status
        report_status = check_report_quality()
        if report_status in ["good", "poor"]:
            st.success("✅ enhanced_investment_report.md is available!")
            st.info("Select 'AI-Generated Report' to visualize the latest analysis.")
            
            # Quick preview of Comprhensive Investment Report
            with st.expander("📋 Quick Report Preview"):
                markdown_content = get_markdown_content()
                # Show first 500 characters as preview
                preview = markdown_content[:500] + "..." if len(markdown_content) > 500 else markdown_content
                st.text(preview)
        else:
            st.warning("❌ No recent AI report found.")
            st.info("Run the CrewAI workflow first or use 'Demo Data' for testing.")
        
        st.info("👈 **Select your preferences from the sidebar to get started!**")

if __name__ == "__main__":
    main()