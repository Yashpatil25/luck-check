# luck-check

You ran a control and 20 variants. How often would the best one look this good if no setting mattered? Explained here: https://yashpatil25.github.io/luck-check/

```
python3 luck_check.py example.csv

# planning two batches, the second started from the winner: use --batches 2 on both
python3 luck_check.py batch-one.csv --batches 2
python3 luck_check.py batch-two.csv --batches 2
```

The CSV has one row a day: the day, the control's return, then each variant's (`0.012` is +1.2%). Divide out leverage and position size first: halve the daily returns of a variant at twice the control's leverage. No packages needed.

| File | What it does |
|---|---|
| `luck_check.py` | The check |
| `test_luck_check.py` | Tests. Run with `python3 -m pytest` |
| `simulate.py` | Batches where no setting matters, to see how often the check is fooled. Needs numpy. Its price simulator is from [Maze](https://github.com/Yashpatil25/Maze) |
| `results.json`, `example.csv` | What `simulate.py` wrote |
| `build.py` | Checks each number in the page's text, then builds it |

Simulated data only. Not financial advice.
