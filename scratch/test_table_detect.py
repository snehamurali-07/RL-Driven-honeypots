with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    text = f.read()

import re
code_blocks = re.findall(r'```(.*?)```', text, re.DOTALL)

def is_strict_ascii_table(lines):
    # Strip each line
    stripped = [l.strip() for l in lines if l.strip()]
    if not stripped: return False
    
    # Must have header separator like +---+---+
    border_lines = [l for l in stripped if l.startswith('+') and l.endswith('+') and '-' in l]
    data_lines = [l for l in stripped if l.startswith('|') and l.endswith('|')]
    
    if len(border_lines) < 2 or len(data_lines) < 2:
        return False
        
    # Check that data lines have consistent column counts
    col_counts = [len(l.strip('|').split('|')) for l in data_lines]
    if len(set(col_counts)) > 1:
        # Not consistent columns
        return False
        
    # Check for arrow chars
    if any(any(ch in l for ch in ['▼', '▲', '►', '◄', '──']) for l in stripped):
        return False
        
    return True

for idx, cb in enumerate(code_blocks):
    lines = cb.strip().split('\n')
    is_tbl = is_strict_ascii_table(lines)
    print(f'CB {idx:2d}: is_table={is_tbl:<5} | {lines[0][:60]}')
