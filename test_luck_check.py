import math
import subprocess
import sys

import pytest

from luck_check import luck, read


def run(*columns, **kw):
    return luck([list(row) for row in zip(*columns)], **kw)


def test_ahead_every_day_by_the_same_amount():
    [r] = run([0.0] * 6, [0.01] * 6)
    assert r["alone"] == r["best_of_all"] == 1 / 64      # only one of the 2^6 swaps does as well
    assert r["return"] == pytest.approx(1.01 ** 6 - 1)


def test_two_variants_that_share_nothing_cost_more_than_one():
    a, b = run([0.0] * 6, [0.03, 0, 0.03, 0, 0.03, 0], [0, 0.03, 0, 0.03, 0, 0.03])
    assert a["alone"] == b["alone"] == 1 / 8
    assert a["best_of_all"] == b["best_of_all"] == 1 - (7 / 8) ** 2


def test_a_copy_of_a_variant_costs_nothing():
    v = [0.02, -0.01, 0.03, 0.01, -0.02, 0.02]
    one = run([0.0] * 6, v)[0]
    assert [r["best_of_all"] for r in run([0.0] * 6, v, v)] == [one["best_of_all"]] * 2


def test_a_variant_equal_to_the_control_is_never_a_winner():
    v = [0.02, -0.01, 0.03, 0.01, -0.02]
    assert run(v, v)[0]["best_of_all"] == 1
    assert run(v, [x * 3 / 3 + 1e-17 for x in v])[0]["best_of_all"] == 1      # rounding is not a lead


def test_later_batches_count_the_earlier_ones():
    assert run([0.0] * 6, [0.01] * 6, batches=2)[0]["best_of_all"] == pytest.approx(1 - (63 / 64) ** 2)


def test_random_swaps_agree_with_trying_them_all():
    v, w = [0.03, -0.01, 0.02, 0.01, -0.02, 0.04, 0.01, 0.02] * 2, [0.01, 0.02, -0.03, 0.02] * 4
    exact, drawn = run([0.0] * 16, v, w, draws=2 ** 16), run([0.0] * 16, v, w, draws=20000)
    for e, d in zip(exact, drawn):
        assert d["best_of_all"] == pytest.approx(e["best_of_all"], abs=0.015)


@pytest.mark.parametrize("text", ["", "day,control\n1,0.1\n", "day,c,v\n1,0.1,\n", "day,c,v\n1,0.1\n", "day,c,v\n1,0.1,nan\n",
                                  "day,c,v\n1,0.1,-1.5\n", "day,c,v,v\n1,0,0,0\n", "day,c,v\n1,0,0\n"])
def test_a_file_it_cannot_judge_is_refused(tmp_path, text):
    f = tmp_path / "b.csv"
    f.write_text(text)
    with pytest.raises(ValueError):
        read(f)
    done = subprocess.run([sys.executable, "luck_check.py", str(f)], capture_output=True, text=True)
    assert done.returncode == 2 and "Traceback" not in done.stderr


def test_the_example_prints_every_variant_best_first():
    out = subprocess.run([sys.executable, "luck_check.py", "example.csv"], capture_output=True, text=True, check=True).stdout
    rows = [line.split() for line in out.splitlines() if line.startswith("v")]
    assert len(rows) == 20
    returns = [float(r[1].strip("%")) for r in rows]
    assert returns == sorted(returns, reverse=True) and not any(math.isnan(x) for x in returns)
