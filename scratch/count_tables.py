with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    text = f.read()

lines = text.split('\n')
pipe_tables = 0
ascii_tables = 0
in_code = False
code_lines = []

i = 0
while i < len(lines):
    l = lines[i].strip()
    if l.startswith('```'):
        if in_code:
            in_code = False
            # check ascii table
            plus = [x for x in code_lines if x.strip().startswith('+') and x.strip().endswith('+')]
            pipes = [x for x in code_lines if x.strip().startswith('|') and x.strip().endswith('|')]
            if len(plus) >= 2 and len(pipes) >= 2:
                ascii_tables += 1
            code_lines = []
        else:
            in_code = True
            code_lines = []
        i += 1
        continue
    if in_code:
        code_lines.append(lines[i])
        i += 1
        continue
    if l.startswith('|') and l.endswith('|'):
        pipe_tables += 1
        while i < len(lines) and lines[i].strip().startswith('|') and lines[i].strip().endswith('|'):
            i += 1
        continue
    i += 1

print(f'Total Pipe Tables: {pipe_tables}')
print(f'Total ASCII Tables in code blocks: {ascii_tables}')
print(f'Total Tables: {pipe_tables + ascii_tables}')
