import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import latex2mathml.converter
from lxml import etree

xslt_path = r'C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL'
xslt = etree.parse(xslt_path)
transform = etree.XSLT(xslt)

def latex_to_omml(latex_str):
    s = latex_str.strip()
    s = s.replace(r'\text{', r'\mathrm{')
    s = s.replace(r'\$', '$')
    mml = latex2mathml.converter.convert(s)
    tree = etree.fromstring(mml)
    omml = transform(tree)
    return omml.getroot()

doc = docx.Document()

# 1. Test block math
p_block = doc.add_paragraph()
p_block.alignment = WD_ALIGN_PARAGRAPH.CENTER
omml_block = latex_to_omml(r'\mathcal{M} = \langle S, A, P, R, \gamma \rangle')
p_block._p.append(omml_block)

# 2. Test inline math in a sentence
p_inline = doc.add_paragraph('The state observation vector is defined as ')
omml_inline = latex_to_omml(r's_t \in [0.0, 1.0]^7')
p_inline._p.append(omml_inline)
p_inline.add_run(', where each component is bounded.')

# 3. Test table cell math
tbl = doc.add_table(rows=2, cols=2)
cell = tbl.cell(0, 0)
p_cell = cell.paragraphs[0]
p_cell.add_run('Value: ')
omml_tbl = latex_to_omml(r'Q(s, a; \theta)')
p_cell._p.append(omml_tbl)

doc.save(r'E:\Mini project\scratch\test_output.docx')
print('Successfully saved test_output.docx')
