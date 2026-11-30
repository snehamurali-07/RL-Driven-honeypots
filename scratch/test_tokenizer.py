import re

def tokenize_paragraph(text):
    """
    Tokenizes text into a sequence of:
    ('bold', content)
    ('code', content)
    ('math', content)
    ('text', content)
    """
    # First protect currency like $4.88
    # We can replace $ with a temporary placeholder for currency
    CURRENCY_PLACEHOLDER = "___CURRENCY_DOLLAR___"
    text = re.sub(r'\$(\d+(?:\.\d+)?)', f'{CURRENCY_PLACEHOLDER}\\1', text)
    
    # Regex to capture:
    # 1. Bold: \*\*(.+?)\*\*
    # 2. Code: `([^`]+)`
    # 3. Math: \$([^\$]+?)\$
    pattern = re.compile(r'(\*\*.*?\*\*|`[^`]+`|\$[^\$]+?\$)')
    
    tokens = []
    last_end = 0
    for match in pattern.finditer(text):
        start, end = match.span()
        if start > last_end:
            t = text[last_end:start].replace(CURRENCY_PLACEHOLDER, '$')
            if t:
                tokens.append(('text', t))
        
        chunk = match.group(0)
        if chunk.startswith('**') and chunk.endswith('**'):
            inner = chunk[2:-2].replace(CURRENCY_PLACEHOLDER, '$')
            # Check if inner has math
            if '$' in inner:
                # e.g. **$s_0$**
                m_sub = re.match(r'^\$(.*)\$$', inner)
                if m_sub:
                    tokens.append(('math', m_sub.group(1)))
                else:
                    tokens.append(('bold', inner))
            else:
                tokens.append(('bold', inner))
        elif chunk.startswith('`') and chunk.endswith('`'):
            inner = chunk[1:-1].replace(CURRENCY_PLACEHOLDER, '$')
            tokens.append(('code', inner))
        elif chunk.startswith('$') and chunk.endswith('$'):
            inner = chunk[1:-1].replace(CURRENCY_PLACEHOLDER, '$')
            tokens.append(('math', inner))
        
        last_end = end
        
    if last_end < len(text):
        t = text[last_end:].replace(CURRENCY_PLACEHOLDER, '$')
        if t:
            tokens.append(('text', t))
            
    return tokens

# Test with various strings
samples = [
    "According to the report, cost escalated to **$4.88 million** in 2024.",
    "The observation vector is $s_t \\in [0.0, 1.0]^7$ where $a_0$ is default.",
    "Look at `$USER` and `${PATH}` parameters.",
    "**Table 3.1:** Summary of parameters ($t = 4.469, p < 0.001$).",
    "Bold text **important note** and code `rm -rf /` and math $Q(s, a; \\theta)$."
]

for s in samples:
    print('Input:', s)
    tokens = tokenize_paragraph(s)
    for tok_type, val in tokens:
        print(f'   {tok_type}: {repr(val)}')
    print()
