import re

with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    text = f.read()

# First replace block math with placeholder so we don't confuse inline with block
block_equations = []
def replace_block(match):
    idx = len(block_equations)
    block_equations.append(match.group(1).strip())
    return f'___BLOCK_MATH_{idx}___'

text_no_block = re.sub(r'\$\$(.*?)\$\$', replace_block, text, flags=re.DOTALL)

# Now find all inline math
inline_matches = list(re.finditer(r'\$(.*?)\$', text_no_block))
print(f'Total inline occurrences: {len(inline_matches)}')

for i, m in enumerate(inline_matches):
    content = m.group(1)
    if any(char in content for char in ['`', '\n']):
        start = max(0, m.start() - 40)
        end = min(len(text_no_block), m.end() + 40)
        print(f'Suspect {i}: {repr(content)}')
        print('Context:', repr(text_no_block[start:end]))
