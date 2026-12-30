"""Batches where no setting matters: how good the winner looks, and whether luck_check holds. Needs numpy. Writes results.json."""
import json
import numpy as np
from luck_check import luck

SIGMA, N = 0.03, 20   # 3% a day, as in Senpi's own overfitting guide
rng = np.random.default_rng(20261230)


def simulate_paths(last_price, mu, sigma, horizon, n_sims):
    """From Maze (scenario_engine/monte_carlo.py), with a fixed random seed."""
    shocks = rng.normal(loc=mu, scale=sigma, size=(n_sims, horizon))
    return last_price * np.exp(np.cumsum(shocks, axis=1))


# 1. The best of 20 strategies that make nothing on average.
B = 20000
growth = simulate_paths(1.0, -SIGMA ** 2 / 2, SIGMA, 30, B * N).reshape(B, N, 30) - 1
out = {"best": {}}
for d in (7, 14, 30):
    top = growth[:, :, d - 1].max(axis=1)
    out["best"][d] = {"typical": float(np.median(top)), "one_in_ten": float(np.quantile(top, 0.9)), "average_strategy": float(growth[:, :, d - 1].mean())}


# 2. How often some variant passes a 5% test, before and after the correction. Shape: batch, day, run (0 is the control).
def market(b, t):
    return SIGMA * rng.standard_normal((b, t, 1))


def noise(b, t, n, s=0.015):
    return s * rng.standard_normal((b, t, n))


def shared(b, t):      # every run trades the same market and adds its own noise
    return market(b, t) + noise(b, t, N + 1)


def families(b, t):    # and variants of the same lever move together: 4 levers, 5 variants each
    x = shared(b, t)
    x[:, :, 1:] += np.repeat(noise(b, t, 4, 0.03), 5, axis=2)
    x[:, :, :1] += noise(b, t, 1, 0.03)
    return x


def jumpy(b, t):       # nine small wins for each big loss
    return np.where(rng.random((b, t, N + 1)) < 0.1, -0.09, 0.01) + market(b, t) / 3


def leverage(b, t):    # the same, with variants at half to double the control's leverage and nobody dividing it out
    x = jumpy(b, t)
    x[:, :, 1:] *= np.linspace(0.5, 2, N)
    return x


def separate(b, t):    # 20 comparisons that share nothing: each lead over the control is its own noise
    return np.concatenate([np.zeros((b, t, 1)), noise(b, t, N)], axis=2)


def rates(make, t, b=4000, draws=999, edge=0.0):
    x = make(b, t)
    x[:, :, 1] += edge
    lead = x[:, :, 1:] - x[:, :, :1]
    size = np.sqrt((lead ** 2).sum(axis=1, keepdims=True))
    z = np.divide(lead, size, out=np.zeros_like(lead), where=size > 1e-9)
    seen = z.sum(axis=1)
    signs = rng.choice((-1.0, 1.0), size=(draws, t))
    alone, best = np.empty((b, N)), np.empty((b, N))
    for i in range(b):
        fake = signs @ z[i]
        alone[i] = (1 + (fake >= seen[i] - 1e-12).sum(axis=0)) / (draws + 1)
        best[i] = (1 + (fake.max(axis=1)[:, None] >= seen[i] - 1e-12).sum(axis=0)) / (draws + 1)
    return x, alone, best


out["false"] = {}
for name, make in {"separate": separate, "shared": shared, "families": families, "jumpy": jumpy, "leverage": leverage}.items():
    out["false"][name] = {}
    for t in (7, 14, 30):
        x, alone, best = rates(make, t)
        out["false"][name][t] = {"alone": float((alone.min(axis=1) <= 0.05).mean()), "checked": float((best.min(axis=1) <= 0.05).mean()),
                               "checked_two_batches": float((1 - (1 - best.min(axis=1)) ** 2 <= 0.05).mean())}
        if t == 14:   # the fast version here and luck_check.py must agree
            r = luck(x[0].tolist())
            assert max(abs(r[i]["best_of_all"] - best[0, i]) for i in range(N)) < 0.06, name
            assert max(abs(r[i]["alone"] - alone[0, i]) for i in range(N)) < 0.06, name

# 3. A real edge: variant 1 truly beats the control by an annual Sharpe of 3 on the lead. How often is it found?
edge = 3 / np.sqrt(365) * 0.015 * np.sqrt(2)
out["found"] = {t: float((rates(shared, t, b=2000, edge=edge)[2][:, 0] <= 0.05).mean()) for t in (7, 14, 30, 90, 365)}

# 4. Batch one's winner becomes batch two's control. No setting matters in either.
b, t = 20000, 14
one = np.prod(1 + shared(b, t), axis=1) - 1
two = np.prod(1 + shared(b, t), axis=1) - 1     # run 0 is batch one's winner, on new days; run 1 is the original control
lead_one = one[:, 1:].max(axis=1) - one[:, 0]
out["second"] = {"winner_lead_in_batch_one": float(np.median(lead_one)), "same_winner_lead_in_batch_two": float(np.median(two[:, 0] - two[:, 1])), "still_ahead": float((two[:, 0] > two[:, 1]).mean())}
f = out["false"]["shared"][14]
out["second"]["either_batch_alone"], out["second"]["either_batch_checked"] = 1 - (1 - f["alone"]) ** 2, 1 - (1 - f["checked"]) ** 2

# 5. One batch to look at: the first one drawn, not a chosen one.
rng = np.random.default_rng(1)
with open("example.csv", "w", newline="\n") as fh:
    fh.write("day,control," + ",".join(f"v{i}" for i in range(1, N + 1)) + "\n")
    for d, row in enumerate(shared(1, 14)[0], 1):
        fh.write(f"{d}," + ",".join(f"{v:.5f}" for v in row) + "\n")

out["second"]["either_batch_counted"] = 1 - (1 - f["checked_two_batches"]) ** 2
json.dump(out, open("results.json", "w"), indent=1)
print(json.dumps(out, indent=1))
