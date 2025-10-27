import re
import os
import pandas as pd

def parse_universal_investment_report(md_file_path="enhanced_investment_report.md"):
    """Universal parser that handles various markdown formats"""
    
    if not os.path.exists(md_file_path):
        print(f"❌ File not found: {md_file_path}")
        return None
    
    try:
        with open(md_file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        print(f"📄 Parsing {md_file_path}...")
        
        portfolios = {
            "conservative_income": [],
            "growth_seeker": [],
            "balanced_allocator": [],
            "value_hunter": []
        }
        
        # Map section headers to portfolio types
        section_map = {
            'conservative': 'conservative_income',
            'growth': 'growth_seeker', 
            'balanced': 'balanced_allocator',
            'value': 'value_hunter'
        }
        
        current_section = None
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            line = line.strip()
            
            # Detect section headers
            if any(keyword in line.lower() for keyword in ['conservative income', '🛡️']):
                current_section = 'conservative_income'
                print(f"📍 Found Conservative section")
            elif any(keyword in line.lower() for keyword in ['growth seeker', '🚀']):
                current_section = 'growth_seeker'
                print(f"📍 Found Growth section")
            elif any(keyword in line.lower() for keyword in ['balanced allocator', '⚖️']):
                current_section = 'balanced_allocator' 
                print(f"📍 Found Balanced section")
            elif any(keyword in line.lower() for keyword in ['value hunter', '💰']):
                current_section = 'value_hunter'
                print(f"📍 Found Value section")
            
            # Parse stock entries - handle multiple formats
            if current_section and line.startswith(('- **', '* **', '• **')):
                stock_data = parse_stock_entry(lines, i, current_section)
                if stock_data and stock_data.get('ticker'):
                    portfolios[current_section].append(stock_data)
                    print(f"  ✅ Added {stock_data['ticker']} to {current_section}")
        
        # Calculate weights
        total_stocks = 0
        for portfolio_name, stocks in portfolios.items():
            if stocks:
                weight = 100.0 / len(stocks)
                for stock in stocks:
                    stock["weight"] = round(weight, 2)
                total_stocks += len(stocks)
                print(f"📊 {portfolio_name}: {len(stocks)} stocks")
        
        print(f"🎯 Total stocks parsed: {total_stocks}")
        return portfolios if total_stocks > 0 else None
        
    except Exception as e:
        print(f"❌ Error parsing markdown: {e}")
        return None

def parse_stock_entry(lines, start_idx, portfolio_type):
    """Parse a stock entry with multiple format support"""
    try:
        line = lines[start_idx].strip()
        
        # Extract ticker and name - multiple pattern support
        patterns = [
            r'\*\*([A-Z]{1,5})\s*[-–]\s*([^*]+)\*\*',  # **AAPL - Apple Inc.**
            r'\*\*([A-Z]{1,5}):\s*([^*]+)\*\*',        # **AAPL: Apple Inc.**
            r'\*\*([A-Z]{1,5})\s*\*\*',                # **AAPL** Apple Inc.
            r'-\s*([A-Z]{1,5})\s*[-–]\s*([^-]+)',      # - AAPL - Apple Inc.
        ]
        
        ticker, name = None, None
        for pattern in patterns:
            match = re.search(pattern, line)
            if match:
                if len(match.groups()) == 2:
                    ticker, name = match.groups()
                else:
                    ticker = match.group(1)
                    # Try to get name from context
                    name = extract_name_from_context(lines, start_idx)
                break
        
        if not ticker:
            print(f"  ⚠️ Could not parse ticker from: {line}")
            return None
        
        stock_data = {
            "ticker": ticker.strip(),
            "name": (name or "Unknown Company").strip(),
            "sector": "Unknown",
            "weight": 10.0,
            "pe_ratio": None,
            "beta": None, 
            "dividend_yield": None,
            "debt_to_equity": None,
            "rev_growth_5y_pct": None,
            f"{portfolio_type}_score": 75
        }
        
        # Extract metrics from subsequent lines
        stock_data = extract_metrics_from_context(lines, start_idx, stock_data)
        
        return stock_data
        
    except Exception as e:
        print(f"  ⚠️ Error parsing stock entry: {e}")
        return None

def extract_name_from_context(lines, start_idx):
    """Extract company name from context lines"""
    for i in range(start_idx + 1, min(start_idx + 3, len(lines))):
        context_line = lines[i].strip()
        if context_line and not context_line.startswith(('-', '*', '•')):
            # Remove common prefixes and clean up
            clean_name = re.sub(r'^(name|company|stock):?\s*', '', context_line, flags=re.IGNORECASE)
            if clean_name and len(clean_name) > 3:
                return clean_name.strip()
    return "Unknown Company"

def extract_metrics_from_context(lines, start_idx, stock_data):
    """Extract financial metrics from context lines"""
    metrics_found = 0
    
    for i in range(start_idx + 1, min(start_idx + 10, len(lines))):
        line = lines[i].strip()
        
        # Stop if we hit next stock or section
        if line.startswith(('- **', '* **', '• **', '##', '###')) and i > start_idx + 2:
            break
            
        # Extract various metric patterns
        metric_patterns = {
            'pe_ratio': [
                r'P/E\s*(?:Ratio)?:?\s*([\d.-]+)',
                r'PE:?\s*([\d.-]+)',
                r'Price.to.Earnings:?\s*([\d.-]+)'
            ],
            'beta': [
                r'Beta:?\s*([\d.-]+)',
                r'Volatility:?\s*([\d.-]+)'
            ],
            'dividend_yield': [
                r'Dividend\s*Yield:?\s*([\d.-]+)%?',
                r'Yield:?\s*([\d.-]+)%?',
                r'Div:?\s*([\d.-]+)%?'
            ],
            'debt_to_equity': [
                r'Debt[-\s]to[-\s]Equity:?\s*([\d.-]+)',
                r'D/E:?\s*([\d.-]+)',
                r'Debt.*Equity:?\s*([\d.-]+)'
            ],
            'rev_growth_5y_pct': [
                r'Revenue\s*Growth:?\s*([\d.-]+)%?',
                r'Rev\s*Growth:?\s*([\d.-]+)%?',
                r'Sales\s*Growth:?\s*([\d.-]+)%?'
            ],
            'sector': [
                r'Sector:?\s*([^\n,]+)',
                r'Industry:?\s*([^\n,]+)'
            ]
        }
        
        for metric, patterns in metric_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    try:
                        value = match.group(1)
                        if metric == 'sector':
                            stock_data[metric] = value.strip()
                        else:
                            stock_data[metric] = float(value)
                        metrics_found += 1
                        break
                    except ValueError:
                        pass
    
    print(f"    📈 Found {metrics_found} metrics for {stock_data['ticker']}")
    return stock_data

def create_fallback_from_report():
    """Create a basic fallback if detailed parsing fails"""
    if not os.path.exists("enhanced_investment_report.md"):
        return None
    
    try:
        with open("enhanced_investment_report.md", 'r', encoding='utf-8') as file:
            content = file.read()
        
        portfolios = {
            "conservative_income": [],
            "growth_seeker": [],
            "balanced_allocator": [],
            "value_hunter": []
        }
        
        # Simple extraction - just get tickers mentioned in the report
        tickers = re.findall(r'\b[A-Z]{1,5}\b', content)
        unique_tickers = list(set([t for t in tickers if len(t) >= 2 and t not in ['AI', 'US', 'CEO', 'CFO', 'IPO']]))
        
        # Distribute tickers among portfolios
        for i, ticker in enumerate(unique_tickers[:16]):  # Limit to 16 stocks
            portfolio_type = list(portfolios.keys())[i % 4]
            portfolios[portfolio_type].append({
                "ticker": ticker,
                "name": f"Company {ticker}",
                "sector": "Various",
                "weight": 25.0 if len(portfolios[portfolio_type]) < 4 else 100.0 / len(portfolios[portfolio_type]),
                "pe_ratio": 15.0 + (i * 2),
                "beta": 0.8 + (i * 0.1),
                "dividend_yield": 1.5 + (i * 0.5),
                "debt_to_equity": 30.0 + (i * 10),
                "rev_growth_5y_pct": 5.0 + (i * 2),
                f"{portfolio_type}_score": 70 + (i * 2)
            })
        
        # Recalculate weights
        for portfolio_name, stocks in portfolios.items():
            if stocks:
                weight = 100.0 / len(stocks)
                for stock in stocks:
                    stock["weight"] = round(weight, 2)
        
        print(f"🔄 Created fallback with {sum(len(stocks) for stocks in portfolios.values())} stocks")
        return portfolios
        
    except Exception as e:
        print(f"❌ Fallback creation failed: {e}")
        return None