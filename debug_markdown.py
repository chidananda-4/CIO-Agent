import os

def debug_markdown_format():
    """Debug the actual format of the investment report"""
    if not os.path.exists("enhanced_investment_report.md"):
        print("❌ enhanced_investment_report.md not found")
        return
    
    with open("enhanced_investment_report.md", 'r', encoding='utf-8') as file:
        content = file.read()
    
    print("=== MARKDOWN CONTENT ===")
    print(content[:2000])  # First 2000 chars
    print("...\n")
    
    # Find portfolio sections
    lines = content.split('\n')
    print("=== PORTFOLIO SECTIONS ===")
    for i, line in enumerate(lines):
        if any(keyword in line for keyword in ['Conservative', 'Growth', 'Balanced', 'Value', '###']):
            print(f"Line {i}: {line}")
            
    # Find stock entries
    print("\n=== STOCK ENTRIES ===")
    for i, line in enumerate(lines):
        if line.strip().startswith('- **') and '**' in line:
            print(f"Line {i}: {line}")
            # Show next few lines for context
            for j in range(i+1, min(i+6, len(lines))):
                if lines[j].strip() and not lines[j].strip().startswith('- **'):
                    print(f"Line {j}: {lines[j]}")
                else:
                    break
            print()

if __name__ == "__main__":
    debug_markdown_format()