"""The words and small graphics on the website that depend on this week's numbers.

The page is rebuilt every day with nobody checking it, so every sentence here is chosen by a
fixed rule and has to stay true for injections, withdrawals, near-normal weeks and an empty log.

One definition of "right" is used everywhere: EIA's number landed inside the range published
beforehand. Being closer than the 5-year average or the analysts is a separate score.
"""
from __future__ import annotations

import html
import math

import numpy as np
import pandas as pd

from . import config

ET = "America/New_York"
TARGET = 0.8                   # the published range is built to hold 8 in 10 results
MINUS = "−"


def sgn(v, d=0) -> str:
    """Signed number with a real minus sign; halves round away from zero, as readers expect."""
    if pd.isna(v):
        return "–"
    q = math.floor(abs(float(v)) * 10 ** d + 0.5) / 10 ** d
    return ("" if q == 0 else "+" if v > 0 else MINUS) + f"{q:,.{d}f}"


def whole(v) -> int:
    """The whole number the page shows for v."""
    return int(math.copysign(math.floor(abs(float(v)) + 0.5), v))


def num(v, d=0) -> str:
    return "–" if pd.isna(v) else sgn(abs(v), d).lstrip("+")


def moved(v, d=0) -> str:
    """A storage change in words: "74 taken out", "20 added", "0"."""
    n = num(v, d)
    return n if sgn(v, d)[0] not in "+−" else f"{n} {'added' if v > 0 else 'taken out'}"


def moved_range(lower, upper, d=0) -> str:
    """A range in words, smaller amount first; both directions are named when it crosses zero."""
    a, b = sgn(lower, d)[0], sgn(upper, d)[0]
    if a == MINUS and b == "+":
        return f"{moved(lower, d)} to {moved(upper, d)}"
    if a == MINUS:
        return f"{num(upper, d)} to {moved(lower, d)}"
    return f"{num(lower, d)} to {moved(upper, d)}"


def pair(pred, actual) -> str:
    """Forecast and result side by side; the direction is said once when both went the same way."""
    a, b = moved(pred, 1), moved(actual)
    (x, _, xw), (y, _, yw) = a.partition(" "), b.partition(" ")
    first = "" if xw == yw else f" {xw}"
    return f"Forecast <b>{x}</b>{first} <span class=nb>EIA <b>{y}</b> {yw}</span>"


def _near_edge(r) -> bool:
    return min(abs(r["actual"] - r["lower"]), abs(r["actual"] - r["upper"])) < 1


# ---- this week -----------------------------------------------------------------

def headline(pred, avg5, lower, upper) -> str:
    """The answer in one line. The first rule that fits wins."""
    out, normal_out = pred < 0, avg5 < 0
    kind = "withdrawal" if out else "injection"
    if abs(pred) < 5:
        return "Gas storage expected to barely change"
    if lower <= avg5 <= upper:
        return f"Near-normal gas {kind} expected"
    if out != normal_out:
        return ("Gas expected to leave storage in a week it usually enters" if out else
                "Gas expected to enter storage in a week it usually leaves")
    ratio = abs(pred) / max(abs(avg5), 1)
    much = "much " if abs(pred - avg5) >= 20 and (ratio < 0.67 or ratio > 1.5) else ""
    return f"Expect a {much}{'smaller' if ratio < 1 else 'bigger'} gas {kind} than normal"


def versus_normal(pred, avg5) -> str:
    """How the forecast compares with the 5-year average, using the rounded numbers on the page."""
    p, a = whole(pred), whole(avg5)
    gap = abs(p - a)
    if gap == 0:
        return "The same as the 5-year average"
    if (p < 0) != (a < 0) and a != 0 and p != 0:
        return f"The 5-year average is {abs(a)} Bcf {'taken out' if a < 0 else 'added'}"
    if p < 0 or (p == 0 and a < 0):
        return f"{gap} Bcf {'less' if abs(p) < abs(a) else 'more'} gas taken out than the 5-year average"
    return f"{gap} Bcf {'less' if abs(p) < abs(a) else 'more'} gas added than the 5-year average"


def weather_line(row, forecast_days=0) -> str:
    """This week's weather against normal, from the same degree days the model uses."""
    if row is None:
        return ""
    h, hn, c, cn = (float(row.get(k, float("nan"))) for k in ("hdd", "hdd_normal", "cdd", "cdd_normal"))
    if hn >= 70:
        gap, words = h / hn - 1, ("Mild week", "Cold week", "heating need")
    elif cn >= 20:
        gap, words = c / cn - 1, ("Cooler week", "Hot week", "air-conditioning need")
    else:
        return ""
    if abs(gap) < 0.05:
        text = "Weather close to normal"
    else:
        text = f"{words[0] if gap < 0 else words[1]}: {words[2]} {abs(gap) * 100:.0f}% {'below' if gap < 0 else 'above'} its {config.NORMAL_YEARS}-year average"
    if forecast_days:
        text += f" ({forecast_days} of 7 days use a weather forecast)"
    return text + "."


# ---- the live record -----------------------------------------------------------

def luck(k: int, n: int) -> str:
    """What k right out of n says about a range built to be right 8 times in 10."""
    if n == 0:
        return ""
    if n < 5:
        return "Too few to judge yet."
    if k / n >= TARGET:
        return "On target so far."
    p = sum(math.comb(n, i) * TARGET ** i * (1 - TARGET) ** (n - i) for i in range(k + 1))
    if p >= 0.10:
        return "Below target, but within ordinary luck."
    if p >= 0.01:
        return f"If the range worked as intended, a run this poor would happen about 1 time in {round(1 / p)}. A warning, not proof."
    return "Far below target."


def last_result(live: pd.DataFrame) -> dict | None:
    """The most recent scored live forecast, as a verdict word and a sentence."""
    if live.empty:
        return None
    r = live.iloc[-1]
    d = 1 if _near_edge(r) else 0
    if r["in_range"]:
        text = f"EIA said {moved(r['actual'], d)}, inside my range of {moved_range(r['lower'], r['upper'], d)}"
    else:
        text = f"EIA said {moved(r['actual'], d)}, outside my range of {moved_range(r['lower'], r['upper'], d)}"
    ours, avg = whole(r["miss"]), whole(r["miss_avg5"])
    if ours != avg:
        text += (f". {'I was closer than the 5-year average' if ours < avg else 'The 5-year average was closer'} "
                 f"({'I' if ours < avg else 'it'} missed by {min(ours, avg)}, {'it' if ours < avg else 'I'} missed by {max(ours, avg)})")
    return {"right": bool(r["in_range"]), "word": "Right" if r["in_range"] else "Wrong", "text": text,
            "week": f"{r['week_ending']:%b %-d}"}


def trust(live: pd.DataFrame) -> str:
    """Three facts under the forecast: the last result, the hit rate, and the analysts."""
    last = last_result(live)
    if last is None:
        return "<div class=trust><div><b>No live results yet</b><span>The first forecast is waiting for EIA</span></div></div>"
    n, k = len(live), int(live["in_range"].sum())
    out = (f"<div class=last><span class=kicker>Last report</span><b class='tag {'hit' if last['right'] else 'miss'}'>{last['word']}</b>"
           f"<span>{last['text']}</span></div>"
           f"<div><span class=kicker>Live record</span><b>{k} of {n} right</b><span>The target is 8 in 10</span></div>")
    s = live.dropna(subset=["consensus_bcf"])
    if len(s):
        w = int((s["miss"] < s["miss_cons"]).sum())
        out += f"<div><span class=kicker>Against analysts</span><b>{w} of {len(s)} weeks</b><span>my forecast beat their survey</span></div>"
    return f"<div class=trust>{out}</div>"


def lean(live: pd.DataFrame) -> tuple[str, float]:
    """Which way the live forecasts have been wrong ("high", "low" or ""), and the average error."""
    n = len(live)
    if n < 5:
        return "", 0.0
    err = live["pred"] - live["actual"]
    bias = float(err.mean())
    if (err > 0).sum() / n >= 0.7 and bias > 0:
        return "high", bias
    if (err < 0).sum() / n >= 0.7 and bias < 0:
        return "low", bias
    return "", bias


def lean_line(way: str, bias: float) -> str:
    """The lean without signs: a change that came in below the forecast leaves less gas in storage."""
    if not way:
        return ""
    return (f" On average, storage ended up {num(bias)} Bcf {'lower' if way == 'high' else 'higher'} than forecast; "
            "this one is not adjusted.")


def landing_title(live: pd.DataFrame) -> str:
    way = lean(live)[0]
    if way:
        return f"Storage keeps ending up {'lower' if way == 'high' else 'higher'} than I forecast"
    return "Where each report landed"


def landing(live: pd.DataFrame, pending=None, rows: int = 12) -> str:
    """One row per live forecast, all lined up on the forecast: the bar is the published range,
    the dot is what EIA reported. pending: this week's row (pred, lower, upper, week_ending, due)."""
    show = live.iloc[::-1].head(rows)
    ext = [1.0]
    for _, r in show.iterrows():
        ext += [abs(r["lower"] - r["pred"]), abs(r["upper"] - r["pred"]), abs(r["actual"] - r["pred"])]
    if pending is not None:
        ext += [abs(pending["lower"] - pending["pred"]), abs(pending["upper"] - pending["pred"])]
    m = max(ext) * 1.08

    def x(v):
        return f"{50 + 50 * v / m:.2f}%"

    def bar(r, cls=""):
        a, b = r["lower"] - r["pred"], r["upper"] - r["pred"]
        return f"<i class='rng{cls}' style='left:{x(a)};width:{50 * (b - a) / m:.2f}%'></i>"

    out = ""
    if pending is not None:
        out += (f"<li class=wait><span class=wk>{pending['week_ending']:%b %-d}</span>"
                f"<span class=said>Forecast <b>{num(pending['pred'], 1)}</b> {moved(pending['pred'], 1).partition(' ')[2]}</span>"
                f"<span class=track aria-hidden=true>{bar(pending, ' open')}<i class=mid></i></span>"
                f"<span class=res>EIA reports {pending['due']:%b %-d}</span></li>")
    for _, r in show.iterrows():
        err, hit = r["actual"] - r["pred"], bool(r["in_range"])
        edge = r["lower"] if r["actual"] < r["lower"] else r["upper"]
        gap = ""
        if not hit:
            a, b = sorted((r["actual"] - r["pred"], edge - r["pred"]))
            gap = f"<i class=gap style='left:{x(a)};width:{50 * (b - a) / m:.2f}%'></i>"
        note = f"off by {num(r['miss'], 1)}" if hit else f"{num(r['actual'] - edge, 1)} outside range"
        out += (f"<li><span class=wk>{r['week_ending']:%b %-d}</span>"
                f"<span class=said>{pair(r['pred'], r['actual'])}</span>"
                f"<span class=track aria-hidden=true>{bar(r)}{gap}<i class=mid></i>"
                f"<i class='dot{'' if hit else ' ring'}' style='left:{x(err)}'></i></span>"
                f"<span class=res><b class='tag {'hit' if hit else 'miss'}'>{'Right' if hit else 'Wrong'}</b> <small>{note}</small></span></li>")
    return (f"<div class=axis aria-hidden=true><span>← less in storage</span><span>my forecast</span><span>more in storage →</span></div>"
            f"<ul class=landing>{out}</ul>")


def report_card(live: pd.DataFrame) -> str:
    """Plain verdicts, good and bad, each with the numbers behind it."""
    if live.empty:
        return ""
    n = len(live)
    few = n < 5
    cards = []

    def compare(ours, theirs, who):
        if few:
            return f"Too early against {who}"
        if abs(ours - theirs) < 0.5:
            return f"Level with {who}"
        return f"{'Beats' if ours < theirs else 'Loses to'} {who}"

    ours, avg = live["miss"].mean(), live["miss_avg5"].mean()
    head, note = compare(ours, avg, "the 5-year average"), ""
    if n >= 5 and ours < avg:
        rest = live.drop(index=live["miss_avg5"].idxmax())
        if rest["miss_avg5"].mean() - rest["miss"].mean() < (avg - ours) / 2:
            head, note = "Ahead of the 5-year average, mostly from one week", f" Without that week: {num(rest['miss'].mean(), 1)} against {num(rest['miss_avg5'].mean(), 1)}."
    cards.append((head,
                  f"Average miss {num(ours, 1)} Bcf against {num(avg, 1)}. Closer in {int(live['model_closer'].sum())} of {n}.{note}"))
    s = live.dropna(subset=["consensus_bcf"])
    if len(s):
        a, b = s["miss"].mean(), s["miss_cons"].mean()
        text = f"Average miss {num(a, 1)} Bcf against {num(b, 1)}. Closer in {int((s['miss'] < s['miss_cons']).sum())} of {len(s)}."
        if len(s) < n:
            text += f" No survey recorded for {n - len(s)} week{'s' if n - len(s) != 1 else ''}."
        cards.append((compare(a, b, "the analysts") if len(s) >= 5 else "Too early against the analysts", text))
    way, bias = lean(live)
    hi, lo = int((live["pred"] > live["actual"]).sum()), int((live["pred"] < live["actual"]).sum())
    if way:
        cards.append((f"Storage ends up {'lower' if way == 'high' else 'higher'} than forecast",
                      f"True in {hi if way == 'high' else lo} of {n} weeks. The average gap is {num(bias)} Bcf."))
    else:
        cards.append(("No clear lean" if not few else "Too early to see a lean",
                      f"Storage ended up lower than forecast in {hi} of {n} weeks."))
    return "<div class=cards>" + "".join(f"<div><h3>{t}</h3><p>{p}</p></div>" for t, p in cards) + "</div>"


def misses(live: pd.DataFrame, most: int = 4) -> str:
    """Every wrong forecast, written up in the open the way a newspaper prints its corrections."""
    if live.empty:
        return ""
    wrong = live[~live["in_range"].astype(bool)].iloc[::-1]
    if wrong.empty:
        return "<div class=corr><h3>What I got wrong</h3><p>Nothing yet: every live forecast has been right so far.</p></div>"
    out = ""
    for _, r in wrong.head(most).iterrows():
        out += (f"<p><b>Week ending {r['week_ending']:%b %-d}.</b> I said {moved(r['pred'], 1)}, range {moved_range(r['lower'], r['upper'], 1)}. "
                f"EIA said {moved(r['actual'], 1)}."
                + (" The 5-year average was almost exact." if r["miss_avg5"] < 2 else "") + "</p>")
    more = len(wrong) - most
    if more > 0:
        out += f"<p>And {more} earlier.</p>"
    return f"<div class=corr><h3>What I got wrong</h3>{out}</div>"


def log_table(live: pd.DataFrame) -> str:
    def cell(text):          # keep "taken out" on one line when the cell wraps
        return text.replace("taken out", "<span class=nb>taken out</span>")

    rows = ""
    for _, r in live.iloc[::-1].iterrows():
        rows += (f"<tr><td>{r['week_ending']:%b %-d, %Y}</td>"
                 f"<td>{pd.Timestamp(r['logged_at']).tz_convert(ET):%a %b %-d, %-I:%M %p}</td>"
                 f"<td class=w>{cell(moved(r['pred'], 1))}</td><td class='w wide'>{cell(moved_range(r['lower'], r['upper'], 1))}</td><td class=w><b>{cell(moved(r['actual']))}</b></td>"
                 f"<td class=w>{cell(moved(r['avg5'], 1))}</td><td class=w>{cell(moved(r['consensus_bcf']))}</td>"
                 f"<td>{'Right' if r['in_range'] else 'Wrong'}</td><td class='l w wide'>{html.escape(str(r['model']).replace('customer-weighted weather', 'customer weights'))}</td></tr>")
    return ("<div class=tablewrap tabindex=0 role=region aria-label='Every live forecast'><table><thead><tr><th>Week ending</th><th>Locked (ET)</th><th>Forecast</th><th>Range</th>"
            "<th>EIA</th><th>5-yr average</th><th>Analysts</th><th>Result</th><th class=l>Model used</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></div>")


def with_consensus(live: pd.DataFrame, cons: pd.DataFrame) -> pd.DataFrame:
    """Scored live forecasts plus the analyst survey and its miss, where one was recorded."""
    if live.empty:
        return live
    cons = cons.drop_duplicates("week_ending", keep="last")
    out = live.merge(cons[["week_ending", "consensus_bcf"]], on="week_ending", how="left")
    out["consensus_bcf"] = pd.to_numeric(out["consensus_bcf"], errors="coerce").astype(float)
    out["miss_cons"] = (out["consensus_bcf"] - out["actual"]).abs()
    return out.sort_values("week_ending").reset_index(drop=True)


def level_title(now, normal) -> str:
    if not normal or np.isnan(normal):
        return "Gas in storage"
    pct = (now / normal - 1) * 100
    if abs(pct) < 1:
        return "Storage is in line with its 5-year average"
    return f"Storage is {abs(pct):.0f}% {'above' if pct > 0 else 'below'} its 5-year average"
