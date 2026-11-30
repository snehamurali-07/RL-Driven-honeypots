def parse_ascii_table_grouped(lines):
    stripped = [l.strip() for l in lines if l.strip()]
    
    # Identify divider lines (+---+) vs data lines (| ... |)
    blocks = []
    current_block = []
    
    for l in stripped:
        if l.startswith('+') and l.endswith('+'):
            if current_block:
                blocks.append(current_block)
                current_block = []
        elif l.startswith('|') and l.endswith('|'):
            parts = [p.strip() for p in l.strip('|').split('|')]
            current_block.append(parts)
            
    if current_block:
        blocks.append(current_block)
        
    # Now for each block, merge multi-line entries
    table_rows = []
    for b in blocks:
        if not b: continue
        num_cols = max(len(row) for row in b)
        merged_row = [''] * num_cols
        for row in b:
            for c_idx, val in enumerate(row):
                if val:
                    if merged_row[c_idx]:
                        merged_row[c_idx] += ' ' + val
                    else:
                        merged_row[c_idx] = val
        table_rows.append(merged_row)
        
    return table_rows

sample = """
+----------------+-----------+----------------------------------------------------------+
| Sprint / Phase | Duration  | Core Deliverables & Milestones                           |
+----------------+-----------+----------------------------------------------------------+
| Sprint 1:      | Weeks 1-3 | Threat modeling; formalizing 7D MDP state-action space;  |
| Foundations    |           | defining 4 threat personas; initial POSIX VFS design.    |
+----------------+-----------+----------------------------------------------------------+
| Sprint 2:      | Weeks 4-7 | In-memory VFS copy-on-write implementation; Paramiko     |
| Core Systems   |           | SSH daemon on port 2222; Gymnasium environment setup;    |
|                |           | initial regex MITRE ATT&CK classification engine.        |
+----------------+-----------+----------------------------------------------------------+
"""

rows = parse_ascii_table_grouped(sample.strip().split('\n'))
for r in rows:
    print(r)
