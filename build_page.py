"""Build index.html, the live results page, from the files in results/."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
R = ROOT / "results"
read = lambda n: pd.read_csv(R / f"{n}.csv")


def table(head, rows):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="scroll"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


o, trucks, suburbs = read("overview").iloc[0], read("trucks"), read("suburbs")
q = json.loads((R / "quantum.json").read_text())
top = trucks.cargo_at_risk_aud.max()
bars = "".join(
    f'<div class="row" title="{t.truck_id}: {t.breaches} breaches in {t.deliveries} deliveries">'
    f'<span>{t.truck_id}</span><span class="track"><span class="bar{" pick" if t.truck_id in q["chosen_trucks"] else ""}" '
    f'style="width:{100 * t.cargo_at_risk_aud / top:.1f}%"></span></span><span>${t.cargo_at_risk_aud:,.0f}</span></div>'
    for t in trucks.itertuples())

page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sydney cold-chain pipeline | Nithish Kannan</title><style>
:root{{--bg:#fff;--card:#f6f7f9;--ink:#14171c;--mute:#5a6270;--line:#e3e6ea;--a:#2a78d6;--b:#eb6834}}
@media (prefers-color-scheme:dark){{:root{{--bg:#191919;--card:#222325;--ink:#f1f2f4;--mute:#a7adb8;--line:#34363a;--a:#3987e5;--b:#d95926}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,Segoe UI,Arial,sans-serif}}
main{{max-width:860px;margin:0 auto;padding:40px 20px 60px}}h1{{font-size:2rem;line-height:1.2;margin:0 0 8px}}h2{{font-size:1.2rem;margin:40px 0 8px}}
p{{max-width:68ch}}.mute{{color:var(--mute)}}a{{color:var(--a)}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}}.tile{{background:var(--card);border-radius:10px;padding:16px}}.big{{font-size:2rem;font-weight:650}}
.row{{display:grid;grid-template-columns:70px 1fr 80px;gap:10px;align-items:center;margin:6px 0;font-size:.9rem}}.row>span:last-child{{text-align:right}}
.track{{display:block;height:16px}}.bar{{display:block;height:100%;background:var(--a);border-radius:0 4px 4px 0}}.bar.pick{{background:var(--b)}}
.key{{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px}}
.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:.9rem}}th,td{{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line)}}
</style></head><body><main>
<h1>Sydney cold-chain pipeline</h1>
<p><strong>Which refrigerated trucks should be fixed first?</strong> Scanner logs are cleaned, loaded into a star-schema warehouse and queried with SQL.</p>
<p class="mute">All delivery data here is simulated. Two trucks were given weak cooling on purpose, to check that the pipeline finds them.</p>
<div class="tiles">
<div class="tile"><div>Clean deliveries</div><div class="big">{int(o.deliveries)}</div></div>
<div class="tile"><div>Temperature breaches</div><div class="big">{int(o.breaches)}</div><div class="mute">{o.breach_rate_pct}% above 5.0&deg;C</div></div>
<div class="tile"><div>Cargo at risk</div><div class="big">${o.cargo_at_risk_aud:,.0f}</div><div class="mute">over 30 simulated days</div></div></div>
<h2>Cargo at risk by truck</h2>
<p class="mute"><span class="key" style="background:var(--b)"></span>The 3 trucks to fix first &nbsp; <span class="key" style="background:var(--a)"></span>Other trucks</p>
{bars}
<p>The 3 chosen trucks carry {q["share_of_all_cargo_at_risk_pct"]}% of all cargo at risk.</p>
<h2>By suburb</h2>
{table(["Suburb", "Deliveries", "Breaches", "Breach rate", "Average trip"], [(s.suburb_name, s.deliveries, s.breaches, f"{s.breach_rate_pct}%", f"{s.avg_trip_mins:.0f} min") for s in suburbs.itertuples()])}
<h2>Quantum experiment</h2>
<p>The same choice was written as a QUBO and solved with QAOA on a simulator. A random guess finds the best set of trucks {q["random_guess_chance_of_best_pct"]}% of the time.</p>
{table(["Circuit layers", "Chance of the best set", "Chance of picking exactly 3", "Best set is the likeliest"], [(r["layers"], f'{r["chance_of_best_pct"]}%', f'{r["chance_of_valid_choice_pct"]}%', "Yes" if r["best_is_most_likely"] else "No") for r in q["qaoa"]])}
<p><strong>Honest conclusion:</strong> sorting the trucks by cargo at risk solves this instantly and exactly. The quantum method is a learning experiment here, not an improvement.</p>
<h2>Limits</h2>
<p class="mute">Simulated data, one month, and an assumption that fixing a truck would have saved all the cargo it put at risk. The published run does not include live weather.</p>
<p><a href="https://github.com/Nk-211/sydney-cold-chain-etl-pipeline">Code on GitHub</a></p>
<p class="mute">By Nithish Kannan. <a href="https://nk-211.github.io">Portfolio</a></p>
</main></body></html>"""
(ROOT / "index.html").write_text(page, encoding="utf-8")
print("index.html written")
