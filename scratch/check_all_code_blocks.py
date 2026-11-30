with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    text = f.read()

import re

code_blocks = re.findall(r'```(.*?)```', text, re.DOTALL)
print(f'Total code blocks: {len(code_blocks)}')

def is_ascii_table(lines):
    plus_lines = [l for l in lines if l.strip().startswith('+') and l.strip().endswith('+')]
    pipe_lines = [l for l in lines if l.strip().startswith('|') and l.strip().endswith('|')]
    return len(plus_lines) >= 2 and len(pipe_lines) >= 1

ascii_count = 0
for idx, cb in enumerate(code_blocks):
    lines = [l for l in cb.strip().split('\n') if l.strip()]
    if is_ascii_table(lines):
        ascii_count += 1
        print(f'Code block {idx}: ASCII TABLE ({len(lines)} lines), first row: {lines[1][:50]}')
    else:
        print(f'Code block {idx}: Code listing ({len(lines)} lines), first row: {lines[0][:50]}')

print(f'\nTotal ASCII tables: {ascii_count}')
