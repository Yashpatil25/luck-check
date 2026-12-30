"""Checks every number in the text against results.json and example.csv, then writes docs/index.html."""
import json
from luck_check import luck, read

r = json.load(open("results.json"))
pct = lambda x: f"{100 * x:.0f}%"
f = r["false"]
# Claims in template.html
assert [pct(r["best"][d]["typical"]) for d in ("7", "14", "30")] == ["15%", "22%", "33%"]
assert all(0.33 < x["alone"] < 0.37 for x in f["shared"].values())
assert all(0.24 < x["alone"] < 0.27 for x in f["families"].values())
assert all(0.04 < x["checked"] < 0.056 for k in ("separate", "shared", "families") for x in f[k].values())
assert all(x["checked"] < 0.05 for x in f["jumpy"].values())
assert pct(f["leverage"]["14"]["checked"]) == "41%" and all(x["checked"] > 0.25 for x in f["leverage"].values())
assert [pct(r["found"][d]) for d in ("30", "90", "365")] == ["3%", "10%", "63%"]
s = r["second"]
assert pct(s["winner_lead_in_batch_one"]) == "11%" and abs(s["same_winner_lead_in_batch_two"]) < 0.001 and pct(s["still_ahead"]) == "50%"
assert pct(s["either_batch_alone"]) == "59%" and pct(s["either_batch_checked"]) == "9%" and 0.04 < s["either_batch_counted"] < 0.06

names, days = read("example.csv")
res = dict(zip(names[1:], luck(days)))
win = max(res, key=lambda n: res[n]["return"])
assert (win, f"{res[win]['return']:.1%}", f"{res[win]['alone']:.1%}", f"{res[win]['best_of_all']:.0%}", f"{res[win]['control']:.1%}") == ("v19", "16.5%", "1.8%", "13%", "-2.1%")

# The example batch as lines of growth from day 0
paths = {n: [0.0] for n in names}
for n, col in zip(names, zip(*days)):
    g = 1.0
    for v in col:
        g *= 1 + v
        paths[n].append(g - 1)
lo, hi = min(map(min, paths.values())), max(map(max, paths.values()))
X, Y = lambda i: 46 + i * 610 / len(days), lambda v: 16 + (hi - v) * 268 / (hi - lo)
line = lambda n, c: f'<polyline class="{c}" points="' + " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(paths[n])) + '"/>'
ticks = [t / 100 for t in range(-30, 41, 10) if lo <= t / 100 <= hi]
svg = "".join(f'<line class="grid" x1="46" x2="656" y1="{Y(t):.1f}" y2="{Y(t):.1f}"/><text x="38" y="{Y(t) + 4:.1f}" text-anchor="end">{t:+.0%}</text>' for t in ticks).replace("+0%", "0%")
svg += "".join(line(n, "other") for n in names[1:] if n != win) + line("control", "control") + line(win, "win")
svg += f'<text class="lwin" x="662" y="{Y(paths[win][-1]) + 4:.1f}">Best, {paths[win][-1]:+.1%}</text><text class="lcon" x="662" y="{Y(paths["control"][-1]) + 4:.1f}">Control, {paths["control"][-1]:+.1%}</text>'
svg += "".join(f'<text x="{X(d):.1f}" y="306" text-anchor="{"start" if d == 0 else "middle"}">Day {d}</text>' for d in (0, 7, 14))

best = "\n".join(f'<tr><th scope="row">{d} days</th><td class="n">+{pct(v["typical"])}</td><td class="n">+{pct(v["one_in_ten"])}</td></tr>' for d, v in r["best"].items())
label = {"separate": "20 fully separate tests", "shared": "20 variants against one control", "families": "The same, and variants of one setting move together", "jumpy": "Many small wins and a few big losses", "leverage": "The same, with leverage from half to double and not divided out"}
false = "\n".join(f'<tr><th scope="row">{label[k]}</th><td class="n">{pct(f[k]["14"]["alone"])}</td><td class="n{" bad" if k == "leverage" else ""}">{pct(f[k]["14"]["checked"])}</td></tr>' for k in label)
html = open("template.html", encoding="utf-8").read()
for k, v in {"SVG": svg, "BEST": best, "FALSE": false}.items():
    assert html.count("{{" + k + "}}") == 1, k
    html = html.replace("{{" + k + "}}", v)
open("docs/index.html", "w", encoding="utf-8", newline="\n").write(html)
print("ok")
