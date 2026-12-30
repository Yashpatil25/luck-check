#!/usr/bin/env python3
"""How good would the best of these variants look if no setting mattered?

    python3 luck_check.py batch.csv [--batches 2]

batch.csv has one row a day and one column a run, each cell that day's return (0.012 is +1.2%). The first
column is the day, the second the control, the rest the variants. All runs must cover the same days.

Leverage and position size: divide them out first. A variant at twice the control's leverage has its daily
returns divided by 2. Without that, twice the leverage looks like twice the skill until a big loss arrives.

If a setting changes nothing, the variant and the control could swap places on any day. So the check swaps
them on random days, the same days for every variant, and sees how far ahead the best one gets by chance.
Swapping whole days keeps variants that move together moving together. Standard library only.
"""
import argparse
import csv
import itertools
import math
import random


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    if not rows or len(rows[0]) < 3:
        raise ValueError("need a day column, a control column and at least one variant")
    names = [c.strip() for c in rows[0][1:]]
    if len(set(names)) != len(names):
        raise ValueError("two runs have the same name")
    days = []
    for n, row in enumerate(rows[1:], 2):
        if len(row) != len(names) + 1:
            raise ValueError(f"line {n}: expected {len(names) + 1} cells, found {len(row)}")
        try:
            values = [float(c) for c in row[1:]]
        except ValueError:
            raise ValueError(f"line {n}: every run needs a number for every day") from None
        if not all(math.isfinite(v) and v >= -1 for v in values):
            raise ValueError(f"line {n}: a daily return must be a number of -1 or more (0.012 is +1.2%)")
        days.append(values)
    if len(days) < 5:
        raise ValueError("need at least 5 days")
    return names, days


def luck(days, batches=1, draws=5000, seed=1):
    """days[t] = [control, variant, ...]. Returns one dict per variant, in the order given."""
    lead = [[v - row[0] for v in row[1:]] for row in days]
    size = [math.sqrt(sum(x * x for x in col)) for col in zip(*lead)]
    # Each lead is scaled by its own size, so a high-leverage variant does not drown out the rest.
    scaled = [[x / s if s > 1e-9 else 0.0 for x, s in zip(row, size)] for row in lead]  # below that it is rounding
    seen = [sum(col) for col in zip(*scaled)]
    if 2 ** len(days) <= draws:
        swaps = itertools.product((1, -1), repeat=len(days))  # few days: try every possible swap
        extra = 0
    else:
        rng = random.Random(seed)
        swaps = ([rng.choice((1, -1)) for _ in days] for _ in range(draws))
        extra = 1  # counts the real result as one of the draws, so no chance is ever reported as zero
    alone, best, total = [extra] * len(seen), [extra] * len(seen), extra
    for signs in swaps:
        fake = [0.0] * len(seen)
        for s, row in zip(signs, scaled):
            fake = [f + x for f, x in zip(fake, row)] if s > 0 else [f - x for f, x in zip(fake, row)]
        top = max(fake)
        total += 1
        for i, x in enumerate(seen):
            alone[i] += fake[i] >= x - 1e-12
            best[i] += top >= x - 1e-12
    grown = [math.prod(1 + v for v in col) - 1 for col in zip(*days)]
    return [{"return": grown[i + 1], "control": grown[0], "alone": alone[i] / total,
             "best_of_all": 1 - (1 - best[i] / total) ** batches} for i in range(len(seen))]


def main():
    p = argparse.ArgumentParser(description="How good would the best variant look if no setting mattered?")
    p.add_argument("csv")
    p.add_argument("--batches", type=int, default=1, help="how many batches you are running in all, each started from the last one's winner; use the same number for every batch")
    a = p.parse_args()
    if a.batches < 1:
        p.error("--batches must be 1 or more")
    try:
        names, days = read(a.csv)
    except (OSError, ValueError) as e:
        p.error(str(e))
    rows = sorted(zip(names[1:], luck(days, a.batches)), key=lambda r: -r[1]["return"])
    tried = f"{len(rows)} variant{'s' * (len(rows) != 1)}" + (f", counting {a.batches} batches" if a.batches > 1 else "")
    print(f"{len(days)} days, {tried}. {names[0]} returned {rows[0][1]['control']:+.1%}.\n")
    print("If no setting mattered, how often would chance alone do this well?")
    width = max(len(n) for n, _ in rows)
    print(f"{'':{width}}  return   this one alone   best of everything tried")
    for name, r in rows:
        print(f"{name:{width}}  {r['return']:+6.1%}   {r['alone']:14.1%}   {r['best_of_all']:24.1%}")


if __name__ == "__main__":
    main()
