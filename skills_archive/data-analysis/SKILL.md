---
name: data-analysis
description: CSV/JSON/Excel data analysis, statistics, visualization
metadata: { "openclaw": { "emoji": "📊" } }
---

# Data Analysis

Process and visualize data files.

## Commands

    python3 /root/workspace/skills/data-analysis/da.py info --file data.csv
    python3 /root/workspace/skills/data-analysis/da.py head --file data.csv -n 10
    python3 /root/workspace/skills/data-analysis/da.py stats --file data.csv
    python3 /root/workspace/skills/data-analysis/da.py query --file data.csv --sql "SELECT * FROM df WHERE col > 100"
    python3 /root/workspace/skills/data-analysis/da.py plot --file data.csv --x col1 --y col2 --type line --output chart.png
    python3 /root/workspace/skills/data-analysis/da.py convert --input data.csv --output data.json
    python3 /root/workspace/skills/data-analysis/da.py merge --files a.csv b.csv --output merged.csv --on id
    python3 /root/workspace/skills/data-analysis/da.py pivot --file data.csv --index date --columns category --values amount
    python3 /root/workspace/skills/data-analysis/da.py describe --file data.csv --column sales
