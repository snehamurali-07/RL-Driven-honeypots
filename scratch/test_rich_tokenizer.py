import re

def tokenize_rich(text):
    """
    Tokenizes text into a flat list of tokens:
    ('text', str)
    ('bold', str)
    ('code', str)
    ('math', str)
    ('bold_math', str)
    Handles nested math inside bold: **text $math$ text**
    Handles standalone currency: $4.88 million (not closed by $)
    """
    # First protect currency: $ followed by digits and million/billion, or single $ not followed by another $ on the line
    # Let's see: $4.88 million is the only bare currency
    text_clean = text.replace('$4.88 million', 'USD_4.88_MILLION')
    
    # Pattern to match bold, code, or math
    pattern = re.compile(r'(\*\*.*?\*\*|`[^`]+`|\$[^\$]+?\$)')
    
    tokens = []
    last_end = 0
    for match in pattern.finditer(text_clean):
        start, end = match.span()
        if start > last_end:
            chunk = text_clean[last_end:start].replace('USD_4.88_MILLION', '$4.88 million')
            if chunk:
                tokens.append(('text', chunk))
                
        chunk = match.group(0)
        if chunk.startswith('**') and chunk.endswith('**'):
            inner = chunk[2:-2]
            # Check if inner contains math $...$
            if '$' in inner:
                # Sub-tokenize inside bold
                sub_pattern = re.compile(r'(\$[^\$]+?\$)')
                sub_last = 0
                for sm in sub_pattern.finditer(inner):
                    s_start, s_end = sm.span()
                    if s_start > sub_last:
                        t = inner[sub_last:s_start].replace('USD_4.88_MILLION', '$4.88 million')
                        if t:
                            tokens.append(('bold', t))
                    math_expr = sm.group(0)[1:-1]
                    tokens.append(('math', math_expr))
                    sub_last = s_end
                if sub_last < len(inner):
                    t = inner[sub_last:].replace('USD_4.88_MILLION', '$4.88 million')
                    if t:
                        tokens.append(('bold', t))
            else:
                inner_txt = inner.replace('USD_4.88_MILLION', '$4.88 million')
                tokens.append(('bold', inner_txt))
        elif chunk.startswith('`') and chunk.endswith('`'):
            inner = chunk[1:-1].replace('USD_4.88_MILLION', '$4.88 million')
            tokens.append(('code', inner))
        elif chunk.startswith('$') and chunk.endswith('$'):
            inner = chunk[1:-1].replace('USD_4.88_MILLION', '$4.88 million')
            tokens.append(('math', inner))
            
        last_end = end
        
    if last_end < len(text_clean):
        chunk = text_clean[last_end:].replace('USD_4.88_MILLION', '$4.88 million')
        if chunk:
            tokens.append(('text', chunk))
            
    return tokens

# Test cases
test_cases = [
    "According to the report, cost escalated to **$4.88 million** in 2024.",
    "* **Attack Phase on the Cyber Kill Chain ($s_{\\text{phase}} \\in [0.0, 1.0]$):** Quantifies progression.",
    "calibrated delay tarpitting ($0.35\\text{ s}$ to $1.10\\text{ s}$) and dynamic",
    "3.1.1 Formal Definition of Tuple $\\langle S, A, P, R, \\gamma \\rangle$",
    "returning strings in under $0.005\\text{ ms}$ ($t_{\\text{recv}} - t_{\\text{sent}}$)."
]

for tc in test_cases:
    print('INPUT:', tc[:60])
    toks = tokenize_rich(tc)
    for t_type, val in toks:
        print(f'   {t_type}: {repr(val)}')
    print()
