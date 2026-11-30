with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('Seven Discrete Deception Operators')
print(text[idx:idx+400])
