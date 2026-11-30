import docx
import re

doc = docx.Document(r'E:\Mini project\report.docx')

latex_keywords = [r'\\mathcal', r'\\frac', r'\\gamma', r'\\tau', r'\\Delta', r'\\text\{', r'\\mathrm\{']
leaks = []

for i, p in enumerate(doc.paragraphs):
    text = p.text
    for kw in latex_keywords:
        if re.search(kw, text):
            leaks.append((f'P{i+1}', kw, text[:100]))

for t_idx, t in enumerate(doc.tables):
    for r_idx, r in enumerate(t.rows):
        for c_idx, c in enumerate(r.cells):
            text = c.text
            for kw in latex_keywords:
                if re.search(kw, text):
                    leaks.append((f'T{t_idx+1} R{r_idx} C{c_idx}', kw, text[:100]))

print(f'Total unrendered LaTeX leaks: {len(leaks)}')
for l in leaks[:10]:
    print(l)
