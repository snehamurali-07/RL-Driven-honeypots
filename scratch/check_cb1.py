with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    text = f.read()

import re
code_blocks = re.findall(r'```(.*?)```', text, re.DOTALL)
print('Code block 1:')
print(code_blocks[1])
