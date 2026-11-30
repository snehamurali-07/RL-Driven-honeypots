with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('### 7.3.1')
print(text[idx:idx+2500])
