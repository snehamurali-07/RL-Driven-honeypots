import os
import docx

doc_path = r'E:\Mini project\report.docx'
file_size_mb = os.path.getsize(doc_path) / (1024 * 1024)
print(f'File size: {file_size_mb:.2f} MB')

doc = docx.Document(doc_path)
print(f'Total paragraphs: {len(doc.paragraphs)}')
print(f'Total tables: {len(doc.tables)}')

# Count OMML math elements
omml_count = 0
for p in doc.paragraphs:
    for elem in p._p.iter():
        if elem.tag.endswith('oMath'):
            omml_count += 1

for t in doc.tables:
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for elem in p._p.iter():
                    if elem.tag.endswith('oMath'):
                        omml_count += 1

print(f'Total native Word OMML (<m:oMath>) Equation elements: {omml_count}')

# Check first 5 paragraphs
print('\nFirst 5 paragraphs:')
for idx, p in enumerate(doc.paragraphs[:5]):
    print(f'  P{idx+1}: {repr(p.text[:80])}')

# Check last 5 paragraphs
print('\nLast 5 paragraphs:')
for idx, p in enumerate(doc.paragraphs[-5:]):
    print(f'  P{len(doc.paragraphs)-4+idx}: {repr(p.text[:80])}')
