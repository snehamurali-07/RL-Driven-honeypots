with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if '|' in line and not line.strip().startswith('$$'):
        # print line number and snippet
        if i < 500:
            print(f'Line {i+1}: {repr(line.strip()[:80])}')
