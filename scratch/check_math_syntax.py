import re

with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    text = f.read()

# Check for $$
block_math = re.findall(r'\$\$(.*?)\$\$', text, re.DOTALL)
print(f'Block math ($$...$$): {len(block_math)}')
for idx, b in enumerate(block_math[:5]):
    print(f'Block {idx}: {repr(b.strip())}')

# Check for single $ math
inline_math = re.findall(r'(?<!\$)\$(?!\$)(.*?)(?<!\$)\$(?!\$)', text)
print(f'Inline math ($...$): {len(inline_math)}')
for idx, m in enumerate(inline_math[:10]):
    print(f'Inline {idx}: {repr(m)}')
