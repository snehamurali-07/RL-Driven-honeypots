with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(35, 52):
    print(f'{i+1}: {repr(lines[i])}')
