import docx

doc = docx.Document(r'E:\Mini project\report.docx')
for idx in [34, 84, 122, 131, 147]:
    if idx < len(doc.paragraphs):
        print(f'P{idx+1}: {repr(doc.paragraphs[idx].text)}')
