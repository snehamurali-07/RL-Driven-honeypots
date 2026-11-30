import docx
from docx.shared import Pt, Inches, RGBColor
import latex2mathml.converter
from lxml import etree
import re

xslt_path = r'C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL'
xslt = etree.parse(xslt_path)
transform = etree.XSLT(xslt)

def latex_to_omml(latex_str):
    s = latex_str.strip()
    s = s.replace(r'\text{', r'\mathrm{')
    s = s.replace(r'\$', '$')
    try:
        mml = latex2mathml.converter.convert(s)
        tree = etree.fromstring(mml)
        omml = transform(tree)
        return omml.getroot()
    except Exception as e:
        print(f"Error converting '{s}': {e}")
        return None

def tokenize_paragraph(text):
    CURRENCY_PLACEHOLDER = "___CURRENCY_DOLLAR___"
    text = re.sub(r'\$(\d+(?:\.\d+)?)', f'{CURRENCY_PLACEHOLDER}\\1', text)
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
            if inner.startswith('$') and inner.endswith('$'):
                tokens.append(('math', inner[1:-1]))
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

def render_formatted_text(p, text):
    tokens = tokenize_paragraph(text)
    for tok_type, val in tokens:
        if tok_type == 'text':
            r = p.add_run(val)
            r.font.name = 'Times New Roman'
        elif tok_type == 'bold':
            r = p.add_run(val)
            r.font.name = 'Times New Roman'
            r.font.bold = True
        elif tok_type == 'code':
            r = p.add_run(val)
            r.font.name = 'Consolas'
            r.font.size = Pt(10)
        elif tok_type == 'math':
            omml = latex_to_omml(val)
            if omml is not None:
                p._p.append(omml)
            else:
                r = p.add_run(val)
                r.font.name = 'Times New Roman'
                r.font.italic = True

doc = docx.Document()
p = doc.add_paragraph()
render_formatted_text(p, "The state vector $s_t \\in [0.0, 1.0]^7$ has action $a_t \\in \\mathcal{A}$ with code `ls -la` and bold text **important metric**.")
doc.save(r'E:\Mini project\scratch\test_mixed_runs.docx')
print('Success saving test_mixed_runs.docx!')
