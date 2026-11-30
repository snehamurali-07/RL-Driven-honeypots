with open(r'E:\Mini project\COMPLETE_60_PAGE_PROJECT_REPORT.md', 'r', encoding='utf-8') as f:
    lines = f.readlines()

headings = [l.strip() for l in lines if l.startswith('#')]

keys = [
    "1.1.1 Fundamentals",
    "2.2.1 Timing, Syntax",
    "3.1.1 Formal Definition",
    "3.4.2 Deep Q-Network",
    "5.1.1 Threat Model",
    "5.2.1 Tree Structure",
    "7.2.1 Attacker Engagement",
    "7.3.1 MITRE ATT&CK Technique Frequencies",
    "7.4.1 TD Loss Convergence",
    "7.3.1 Cyber Kill Chain Funnel"
]

for k in keys:
    found = [h for h in headings if k in h]
    print(f'Key "{k}": found in {found}')
