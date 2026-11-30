import re
import latex2mathml.converter
from lxml import etree

xslt_path = r'C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL'
xslt = etree.parse(xslt_path)
transform = etree.XSLT(xslt)

with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace code blocks
code_blocks = []
def save_code_block(m):
    idx = len(code_blocks)
    code_blocks.append(m.group(0))
    return f'___CODE_BLOCK_{idx}___'

text_clean = re.sub(r'```.*?```', save_code_block, text, flags=re.DOTALL)

# Replace inline code spans
code_spans = []
def save_code_span(m):
    idx = len(code_spans)
    code_spans.append(m.group(0))
    return f'___CODE_SPAN_{idx}___'

text_clean = re.sub(r'`[^`]+`', save_code_span, text_clean)

# Replace currency like $4.88
text_clean = re.sub(r'\$(\d+(?:\.\d+)?)', r'USD_\1', text_clean)

# Extract block math ($$...$$)
block_math = re.findall(r'\$\$(.*?)\$\$', text_clean, flags=re.DOTALL)
print(f'Found {len(block_math)} block math formulas')

# Replace block math with placeholder so we can find inline math
text_clean = re.sub(r'\$\$(.*?)\$\$', '___BLOCK_MATH___', text_clean, flags=re.DOTALL)

# Extract inline math ($...$)
inline_math = re.findall(r'\$(.*?)\$', text_clean)
print(f'Found {len(inline_math)} inline math formulas')

def test_convert(latex_str, label):
    # Pre-clean latex
    s = latex_str.strip()
    s = s.replace(r'\text{', r'\mathrm{')
    s = s.replace(r'\$', '$')  # literal dollar inside math
    try:
        mml = latex2mathml.converter.convert(s)
        tree = etree.fromstring(mml)
        omml = transform(tree)
        root = omml.getroot()
        return True, None
    except Exception as e:
        return False, str(e)

block_errors = 0
for i, bm in enumerate(block_math):
    ok, err = test_convert(bm, f'block {i}')
    if not ok:
        block_errors += 1
        print(f'Block Err {i}: {repr(bm)} -> {err}')

inline_errors = 0
for i, im in enumerate(inline_math):
    ok, err = test_convert(im, f'inline {i}')
    if not ok:
        inline_errors += 1
        print(f'Inline Err {i}: {repr(im)} -> {err}')

print(f'Summary: Block errors: {block_errors}/{len(block_math)}, Inline errors: {inline_errors}/{len(inline_math)}')
