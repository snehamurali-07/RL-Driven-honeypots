import re

with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    lines = f.readlines()

in_code_block = False
code_spans = []

for line_idx, line in enumerate(lines):
    l_str = line.strip()
    if l_str.startswith('```'):
        in_code_block = not in_code_block
        continue
    if in_code_block:
        continue
    
    # check for backticks in line
    # replace backtick spans with placeholder
    line_no_backticks = re.sub(r'`[^`]+`', '`CODE`', line)
    
    # find all $ in line_no_backticks
    dollars = [m.start() for m in re.finditer(r'\$', line_no_backticks)]
    if dollars:
        # print line and dollars count
        # also print if odd number of dollars (might indicate unclosed or shell var)
        if len(dollars) % 2 != 0:
            print(f'Line {line_idx+1} has ODD ({len(dollars)}) dollars:')
            print('  ', repr(line.strip()))
