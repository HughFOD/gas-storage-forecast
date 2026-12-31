"""Builds a one-page project website in docs/ from the latest real-data results.

GitHub Pages publishes the docs/ folder. Every number on the page is read from
output/real, so re-running the analysis and then this keeps the site current.
Charts are drawn in the browser from data embedded in the page (no libraries),
so they stay sharp, follow light/dark mode and show values on hover.
"""
from __future__ import annotations

import html
import json
import shutil

import numpy as np
import pandas as pd

from . import config, forecastlog, siteparts

REPO_URL = "https://github.com/HughFOD/gas-storage-forecast"

# Still copied so the README and older links keep working; the page draws its own charts.
CHARTS = ["forecast_vs_actual.png", "weather_vs_storage.png", "error_by_model.png", "error_over_time.png"]

FONTS = ("https://fonts.googleapis.com/css2?family=Barlow+Semi+Condensed:wght@500;600;700"
         "&family=Source+Sans+3:ital,wght@0,400;0,600;1,400&display=swap")

CSS = r"""
:root{--paper:#eef1f4;--card:#fbfcfd;--ink:#13202e;--muted:#5d6975;--faint:#8996a3;--line:#e2e6ea;
--flame:#1d5fd1;--flame-soft:#dbe6f8;--heat:#b34714;--heat-soft:#f6e1d6;--grid:#e9edf0;--link:#3a66a8;
--display:"Barlow Semi Condensed","Arial Narrow",sans-serif;--body:"Source Sans 3",-apple-system,"Segoe UI",sans-serif}
@media (prefers-color-scheme:dark){:root{--paper:#0c131b;--card:#141e28;--ink:#e6ecf2;--muted:#94a2b0;--faint:#6b7987;
--line:#1f2a36;--flame:#4f86e8;--flame-soft:#1d3254;--heat:#e0703a;--heat-soft:#4a2a1b;--grid:#1b2631;--link:#8eb0e6}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.6 var(--body)}
a{color:var(--link);text-decoration:none;text-underline-offset:3px}a:hover{text-decoration:underline}
a:focus-visible,button:focus-visible{outline:2px solid var(--flame);outline-offset:3px;border-radius:3px}
.wrap{max-width:1040px;margin:0 auto;padding:0 20px}
.mast{padding:16px 0 0}.mast .by{color:var(--muted);font-size:.95rem}
.mast .row{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.mast .brand,.mast a{white-space:nowrap}
@media (max-width:560px){.mast .brand{font-size:.9rem;letter-spacing:.06em;white-space:normal}.mast .by{font-size:.85rem}}
.mast .row:first-child{padding-bottom:10px;border-bottom:2px solid var(--ink)}
.kicker{font-family:var(--display);font-weight:600;font-size:.82rem;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.mast .brand{font-family:var(--display);font-weight:700;font-size:1.05rem;letter-spacing:.14em;text-transform:uppercase;color:var(--ink)}
h1,h2,h3{font-family:var(--display);font-weight:600;letter-spacing:-.005em}
h1{font-size:clamp(1.6rem,3.3vw,2.35rem);line-height:1.1;margin:22px 0 4px}
.dek{color:var(--muted);font-size:.95rem;line-height:1.4;margin:8px 0 14px}.dek a{text-decoration:underline}h1{text-wrap:balance}
h2{font-size:1.75rem;line-height:1.15;margin:0 0 6px}
h3{font-size:1.2rem;margin:0 0 4px}
section{padding:60px 0 0}
.sub{color:var(--muted);max-width:44em;margin:0 0 22px;font-size:.97rem}
.num{font-family:var(--display);font-variant-numeric:tabular-nums}

.notice{margin:0 0 14px;padding:10px 14px;border-radius:10px;border:1px solid var(--heat);color:var(--ink);font-size:.92rem}
.notice b{color:var(--heat)}
/* the call */
.call{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px 28px 22px;
box-shadow:0 1px 0 var(--line),0 18px 40px -28px rgba(20,40,70,.35)}
.call .when{color:var(--muted);margin:0;font-size:.95rem}
.call .when b{color:var(--ink);font-weight:600}
.call-main{display:grid;grid-template-columns:1fr auto;gap:16px 48px;align-items:center;margin:12px 0 0}
.figline{display:flex;align-items:baseline;gap:12px}
.call .fig{font-family:var(--display);font-weight:700;font-size:clamp(5.4rem,13vw,8.75rem);line-height:.82;
color:var(--flame);font-variant-numeric:tabular-nums;letter-spacing:-.025em}

.call .unit{font-family:var(--display);font-size:2rem;font-weight:600;color:var(--flame);opacity:.85}

.call .say{margin:0;font-size:1.35rem;line-height:1.3}.call .say>span{display:block}.call .say .figline{display:flex;align-items:center;margin:10px 0 12px}
.call .say .unit{line-height:1.05}.call .say b{font-weight:600}.call .say>span:last-child{text-wrap:balance}
.call .what{font-size:1.05rem;line-height:1.3;font-weight:400;color:var(--muted);margin:12px 0 0}
.call .why{color:var(--muted);margin:4px 0 0}
.side{display:grid;gap:14px;min-width:220px;padding-left:28px;border-left:1px solid var(--line)}
.side .kicker{display:block;margin-bottom:2px}
.side .val{font-family:var(--display);font-weight:600;font-size:1.75rem;line-height:1.1;font-variant-numeric:tabular-nums;white-space:nowrap}
.side .val.avg{color:var(--heat)}
.side .val small{font-size:1rem;font-weight:500;color:var(--muted)}
.scale{margin:10px 0 0;min-width:0}.scale svg{display:block;overflow:visible;max-width:100%}
.keys{display:flex;flex-wrap:wrap;gap:6px 22px;font-size:.86rem;color:var(--muted);margin:2px 0 0}
.keys span{display:inline-flex;align-items:center;gap:7px}
.keys .k-pred{width:11px;height:11px;border-radius:50%;background:var(--flame);box-shadow:0 0 0 3px var(--flame-soft)}
.keys .k-range{width:22px;height:10px;border-radius:3px;background:var(--flame-soft);border:1px solid var(--flame)}
.keys .k-avg{width:3px;height:14px;border-radius:1px;background:var(--heat)}
.fine{color:var(--muted);font-size:.88rem;margin:10px 0 0}
.trust{display:grid;grid-template-columns:repeat(auto-fit,minmax(0,1fr));margin:16px 0 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.trust{grid-auto-flow:column;grid-template-columns:none;grid-auto-columns:minmax(0,1fr)}
.trust>div{padding:12px 16px;border-left:1px solid var(--line)}.trust>div:first-child{border-left:0;padding-left:0}
.trust .kicker{display:block;margin-bottom:5px}
.trust b{display:block;font:700 1.5rem/1.15 var(--display)}
.trust span:last-child{display:block;color:var(--muted);font-size:.9rem;line-height:1.35;margin-top:3px}
/* right and wrong differ by word, fill and outline, never by colour alone */
.tag{display:inline-block!important;font:700 .95rem/1 var(--display)!important;letter-spacing:.04em;text-transform:uppercase;padding:5px 9px;border-radius:5px}
.tag.hit{background:var(--flame);color:var(--card)}.tag.miss{box-shadow:inset 0 0 0 1.5px var(--ink);color:var(--ink)}
@media (max-width:700px){.call{padding:12px 16px}.call-main{grid-template-columns:1fr}
.side{border-left:0;padding:12px 0 0;border-top:1px solid var(--line);grid-template-columns:auto auto auto;gap:10px;min-width:0;justify-content:space-between}
.side .val{font-size:1.1rem}.side .val small{display:none}.side .kicker{font-size:.72rem;letter-spacing:.03em}.side .sub2{font-size:.8rem}
.dek,.call .when,.call .why{font-size:.86rem;line-height:1.35}
.trust{grid-auto-flow:row;grid-template-columns:1fr 1fr;grid-auto-columns:auto}.trust>div{padding:9px 0 9px 12px}
.trust>.last{grid-column:1/-1;display:grid;grid-template-columns:auto 1fr;gap:0 10px;align-items:center;border-bottom:1px solid var(--line)}.trust>.last .kicker{grid-column:1/-1}.trust>.last+div{border-left:0;padding-left:0}
.trust b{font-size:1.15rem}.trust .kicker{font-size:.72rem;letter-spacing:.05em}.trust span:last-child{font-size:.8rem}
.call .what{font-size:.95rem;margin-top:8px}.call .say{font-size:1.1rem}.call .say .figline{margin:6px 0 8px}
.side{grid-template-columns:1fr;gap:5px}.side>div{display:flex;align-items:baseline;gap:8px}.side .kicker{margin:0 auto 0 0}.side .sub2{order:2}.call .unit{font-size:1.6rem}}
.side .sub2{color:var(--muted);font-size:.88rem}

/* live record: every row lined up on the forecast */
.panel{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px 22px;margin:0 0 18px}
.panel h3{margin:0 0 8px}
.axis{display:flex;justify-content:space-between;color:var(--muted);font-size:.82rem;margin:0 190px 4px 290px}
.landing{list-style:none;margin:0;padding:0}
.landing li{display:grid;grid-template-columns:52px 222px 1fr 182px;gap:8px;align-items:center;min-height:42px;border-top:1px solid var(--line);font-variant-numeric:tabular-nums}
.landing .wk{font-weight:600;white-space:nowrap}
.landing .said{color:var(--muted);font-size:.9rem;white-space:nowrap}.landing .said b{color:var(--ink);font-weight:600}
.landing .track{position:relative;height:24px}
.landing .track i{position:absolute;top:50%;transform:translateY(-50%)}
.landing .rng{height:16px;border-radius:4px;background:var(--flame-soft)}
.landing .rng.open{background:none;border:1.5px dashed var(--flame)}
.landing .mid{left:50%;width:3px;height:22px;margin-left:-1.5px;border-radius:2px;background:var(--flame)}
.landing .gap{height:2px;background:var(--ink)}
.landing .dot{width:14px;height:14px;margin-left:-7px;border-radius:50%;background:var(--ink);border:2px solid var(--card);box-sizing:border-box}
.landing .ring{background:var(--card);border:2.5px solid var(--ink)}
.landing .res{white-space:nowrap;padding-left:8px}.landing .res small{color:var(--muted);font-size:.85rem}
.landing .tag{font-size:.8rem!important;padding:4px 0;width:58px;text-align:center}
.landing .wait .res{color:var(--muted);font-size:.9rem}
.k-dot,.k-ring{width:12px;height:12px;border-radius:50%;background:var(--ink)}.k-ring{background:none;border:2.5px solid var(--ink)}
@media (max-width:700px){.panel{padding:14px 16px}.axis{margin:0 0 4px}
.landing li{grid-template-columns:auto 1fr auto;gap:2px 10px;padding:9px 0}.landing .track{grid-row:2;grid-column:1/-1}
.landing .said{font-size:.85rem;white-space:normal}.landing .res small{display:none}}
@media (prefers-reduced-motion:no-preference){.landing.go .dot{animation:land .45s ease-out backwards}@keyframes land{from{left:50%;opacity:0}}}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));background:var(--card);border:1px solid var(--line);border-radius:12px;margin:0 0 18px;overflow:hidden}
.cards>div{padding:16px 20px;box-shadow:-1px -1px 0 var(--line)}
.cards h3{margin:0 0 4px}.cards p{margin:0;color:var(--muted);font-size:.93rem;line-height:1.5}
.corr{border-top:2px solid var(--ink);padding:12px 0 0;margin:26px 0 0;columns:2 320px;column-gap:40px}
.corr h3{column-span:all;margin:0 0 6px}.corr p{break-inside:avoid;margin:0 0 10px;font-size:.97rem;color:var(--muted)}.corr b{color:var(--ink)}
details{border-top:1px solid var(--line)}details:last-of-type{border-bottom:1px solid var(--line)}
summary{cursor:pointer;padding:12px 0;font:600 1.1rem/1.3 var(--display)}
summary:focus-visible{outline:2px solid var(--flame);outline-offset:3px;border-radius:3px}
details>*:not(summary){margin-bottom:18px}
.panel details{margin-top:8px;border-bottom:0}.panel summary{font-size:1rem;padding:10px 0 4px;color:var(--link)}

/* recent calls */
.tablewrap{overflow-x:auto;background:var(--card);border:1px solid var(--line);border-radius:12px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:.98rem}
th,td{padding:10px 14px;text-align:right;white-space:nowrap;border-bottom:1px solid var(--line)}
tbody tr:last-child td{border-bottom:0}
.panel th,.panel td{padding:10px}td.w{white-space:normal;min-width:86px}td.wide{min-width:128px}.nb{white-space:nowrap}
th{font-weight:600;color:var(--muted);font-size:.9rem;vertical-align:bottom;white-space:normal}
th:first-child,td:first-child,.l{text-align:left}
tr.best td{font-weight:600;background:var(--flame-soft)}

/* scores */
.scores{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:0;background:var(--card);
border:1px solid var(--line);border-radius:12px;margin-bottom:18px}
.score{padding:18px 22px;border-left:1px solid var(--line)}
.score:first-child{border-left:0}
.score .kicker{display:block;margin-bottom:8px}
.score .v{font-family:var(--display);font-weight:700;font-size:2.4rem;line-height:1;font-variant-numeric:tabular-nums}
section>.kicker{display:block;margin-bottom:6px;color:var(--flame)}
.score .v small{font-size:1.1rem;font-weight:500;color:var(--muted)}
.score .n{color:var(--muted);font-size:.93rem;margin-top:6px}
@media (max-width:700px){.score{border-left:0;border-top:1px solid var(--line)}.score:first-child{border-top:0}}

/* charts */
.chart{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px 18px 10px;margin:0 0 18px;position:relative}
.chart h3{margin:0 4px 2px}.chart p{margin:0 4px 8px;color:var(--muted);font-size:.93rem}
.legend{display:flex;flex-wrap:wrap;gap:4px 18px;margin:0 4px 6px;font-size:.88rem;color:var(--muted)}
.legend span{display:inline-flex;align-items:center;gap:7px}
.legend i{display:inline-block;width:18px;height:0;border-top:2px solid}
.legend i.band{height:10px;border:0;border-radius:2px}
.legend i.dot{width:8px;height:8px;border:0;border-radius:50%}
.plot{position:relative}.plot svg{display:block;width:100%;overflow:visible}
.plot text{font:12px var(--body);fill:var(--muted)}
.tip{position:absolute;pointer-events:none;background:var(--ink);color:var(--paper);font-size:.85rem;line-height:1.45;
padding:8px 11px;border-radius:8px;white-space:nowrap;opacity:0;transform:translate(-50%,0);z-index:2;transition:opacity .08s}
.tip b{font-weight:600}.tip .k{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px;box-shadow:0 0 0 1.5px var(--paper)}

/* how it works: genuinely a sequence */
.steps{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:26px}
.steps li{counter-increment:s;border-top:2px solid var(--ink);padding-top:12px}
.steps li::before{content:counter(s);font-family:var(--display);font-weight:700;font-size:1.5rem;color:var(--flame);display:block;line-height:1;margin-bottom:8px}
.steps p{margin:4px 0 0;color:var(--muted);font-size:.97rem}
.events{list-style:none;padding:0;margin:0;columns:2 300px;column-gap:34px}
.events li{break-inside:avoid;padding:9px 0;border-bottom:1px solid var(--line)}
.events .d{font-weight:600}
.glossary{padding-bottom:18px;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px 30px;margin:0}
.glossary dt{font-family:var(--display);font-weight:600;font-size:1.1rem}.glossary dd{margin:2px 0 0;color:var(--muted);font-size:.95rem}
footer{margin:72px 0 0;padding:20px 0 40px;border-top:1px solid var(--line);color:var(--muted);font-size:.9rem}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

JS = r"""
const D = __DATA__;
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const NS = "http://www.w3.org/2000/svg";
const el = (t, a, p) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
const sgn = v => { const q = Math.round(Math.abs(v)); return (q === 0 ? "" : v > 0 ? "+" : "−") + q.toLocaleString(); };
const amt = v => Math.round(Math.abs(v)).toLocaleString();
const words = v => amt(v) + (amt(v) === "0" ? "" : v > 0 ? " added" : " taken out");
const fmtD = s => new Date(s + "T12:00:00").toLocaleDateString("en-US", {month: "short", day: "numeric", year: "numeric"});
const MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];

function nice(lo, hi, n) {
  const span = hi - lo, step0 = span / n, mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= step0);
  const out = []; for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(6));
  return out;
}

/* Hero scale: model range, forecast, 5-year average and zero on one number line. */
function drawScale() {
  const host = document.getElementById("scale"); if (!host || !D.now) return;
  const n = D.now, W = Math.max(280, host.clientWidth || 600), H = 104, pad = 18;
  const lo = Math.min(n.lower, n.avg5, n.pred, 0), hi = Math.max(n.upper, n.avg5, n.pred, 0);
  const m = (hi - lo) * 0.12 + 3, a = lo - m, b = hi + m;
  const x = v => pad + (v - a) / (b - a) * (W - 2 * pad);
  const s = el("svg", {viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: "img",
    "aria-label": `Billion cubic feet. Forecast ${words(n.pred)}, range ${words(n.lower)} to ${words(n.upper)}, 5-year average ${words(n.avg5)}`}, host);
  const y = 44;
  const flame = css("--flame"), soft = css("--flame-soft");  // the forecast is always blue; orange is the 5-year average
  const txt = (X, Y, t, st, anchor) => { const e = el("text", {x: X, y: Y, "text-anchor": anchor || "middle", style: st}, s); e.textContent = t; return e; };
  // axis
  el("line", {x1: pad, x2: W - pad, y1: y, y2: y, stroke: css("--line"), "stroke-width": 2, "stroke-linecap": "round"}, s);
  // zero reference
  if (a < 0 && b > 0) {
    el("line", {x1: x(0), x2: x(0), y1: y - 20, y2: y + 20, stroke: css("--muted"), "stroke-width": 2}, s);
  }
  const dir = "font:12px var(--body);fill:" + css("--muted");
  if (x(0) > 72) txt(x(0), y + 54, "← taken out", dir, "end");
  if (W - pad - x(0) > 60) txt(x(0) + 8, y + 54, "added →", dir, "start");
  // model range
  el("rect", {x: x(n.lower), y: y - 11, width: Math.max(3, x(n.upper) - x(n.lower)), height: 22, rx: 5,
    fill: soft, stroke: flame, "stroke-width": 1.2, "stroke-opacity": .55}, s);
  // 5-year average
  el("line", {x1: x(n.avg5), x2: x(n.avg5), y1: y - 17, y2: y + 17, stroke: css("--heat"), "stroke-width": 3.5, "stroke-linecap": "round"}, s);
  // forecast marker
  el("circle", {cx: x(n.pred), cy: y, r: 13, fill: flame, opacity: .18}, s);
  el("circle", {cx: x(n.pred), cy: y, r: 8, fill: flame, stroke: css("--card"), "stroke-width": 2.5}, s);
  // labels above: forecast and average, nudged apart if close
  let xp = x(n.pred), xa = x(n.avg5); const gap = 46;
  if (Math.abs(xp - xa) < gap) { const mid = (xp + xa) / 2, d = gap / 2 * (xp <= xa ? 1 : -1); xp = mid - d; xa = mid + d; }
  txt(xp, y - 24, amt(n.pred), "font:700 15px var(--display);fill:" + flame);
  txt(xa, y - 24, amt(n.avg5), "font:600 14px var(--display);fill:" + css("--heat"));
  // labels below: range endpoints and zero
  const below = "font:600 13px var(--display);fill:" + css("--ink");
  const xl = x(n.lower), xu = x(n.upper);
  txt(xl, y + 34, amt(n.lower), below); txt(xu, y + 34, amt(n.upper), below);
  if (a < 0 && b > 0 && Math.abs(x(0) - xl) > 30 && Math.abs(x(0) - xu) > 30)
    txt(x(0), y + 34, "0", "font:600 13px var(--display);fill:" + css("--muted"));
}

/* Generic line chart with hover crosshair. */
function lineChart(id, cfg) {
  const host = document.getElementById(id); if (!host) return;
  const tip = document.createElement("div"); tip.className = "tip";
  function render() {
    host.querySelectorAll("svg").forEach(e => e.remove());
    const W = Math.max(300, host.clientWidth), H = cfg.height || (W < 560 ? 260 : 320);
    const m = {l: 46, r: cfg.right || 14, t: 12, b: 28};
    const X = cfg.x, n = X.length;
    let lo = Infinity, hi = -Infinity;
    for (const s of cfg.series) for (const v of s.values) if (v != null) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
    if (cfg.band) for (let i = 0; i < n; i++) { if (cfg.band.lo[i] != null) lo = Math.min(lo, cfg.band.lo[i]); if (cfg.band.hi[i] != null) hi = Math.max(hi, cfg.band.hi[i]); }
    if (cfg.zero) { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
    const padY = (hi - lo) * 0.06; lo -= padY; hi += padY;
    const ticks = nice(lo, hi, 5); lo = Math.min(lo, ticks[0]); hi = Math.max(hi, ticks[ticks.length - 1]);
    const xs = i => m.l + i / (n - 1) * (W - m.l - m.r), ys = v => m.t + (hi - v) / (hi - lo) * (H - m.t - m.b);
    const s = el("svg", {viewBox: `0 0 ${W} ${H}`, height: H, role: "img", "aria-label": cfg.label});
    host.insertBefore(s, host.firstChild);
    for (const t of ticks) {
      el("line", {x1: m.l, x2: W - m.r, y1: ys(t), y2: ys(t), stroke: t === 0 && cfg.zero ? css("--faint") : css("--grid"), "stroke-width": 1}, s);
      el("text", {x: m.l - 8, y: ys(t) + 4, "text-anchor": "end"}, s).textContent = cfg.yfmt ? cfg.yfmt(t) : sgn(t);
    }
    // x labels
    const xl = cfg.xticks(X);
    for (const [i, lab] of xl) el("text", {x: xs(i), y: H - 8, "text-anchor": "middle"}, s).textContent = lab;
    if (cfg.band) {
      let d = "", seg = [];
      const flush = () => { if (seg.length > 1) d += "M" + seg.map(i => xs(i) + "," + ys(cfg.band.hi[i])).join("L") + "L" + seg.slice().reverse().map(i => xs(i) + "," + ys(cfg.band.lo[i])).join("L") + "Z"; seg = []; };
      for (let i = 0; i < n; i++) { if (cfg.band.lo[i] != null && cfg.band.hi[i] != null) seg.push(i); else flush(); } flush();
      el("path", {d, fill: css(cfg.band.color), opacity: cfg.band.opacity || 1}, s);
    }
    for (const sr of cfg.series) {
      const col = css(sr.color);
      if (sr.dots) {
        for (let i = 0; i < n; i++) if (sr.values[i] != null) el("circle", {cx: xs(i), cy: ys(sr.values[i]), r: W < 560 ? 2.4 : 3, fill: col}, s);
        continue;
      }
      let d = "", pen = false;
      for (let i = 0; i < n; i++) { const v = sr.values[i]; if (v == null) { pen = false; continue; } d += (pen ? "L" : "M") + xs(i).toFixed(1) + "," + ys(v).toFixed(1); pen = true; }
      el("path", {d, fill: "none", stroke: col, "stroke-width": sr.width || 2, "stroke-dasharray": sr.dash || "", "stroke-linejoin": "round", "stroke-linecap": "round"}, s);
      if (sr.last) { // mark the latest point, which is also all there is in the first week of a year
        let j = n - 1; while (j > 0 && sr.values[j] == null) j--;
        if (sr.values[j] != null) el("circle", {cx: xs(j), cy: ys(sr.values[j]), r: 4, fill: col}, s);
      }
      if (sr.end) { // direct label at the last point
        let j = n - 1; while (j > 0 && sr.values[j] == null) j--;
        el("text", {x: xs(j) + 6, y: ys(sr.values[j]) + 4, style: "font:600 12px var(--body);fill:" + css("--muted")}, s).textContent = sr.end;
      }
    }
    // hover
    const cross = el("line", {y1: m.t, y2: H - m.b, stroke: css("--faint"), "stroke-width": 1, opacity: 0}, s);
    const dots = cfg.series.map(sr => el("circle", {r: 4.5, fill: css(sr.color), stroke: css("--card"), "stroke-width": 2, opacity: 0}, s));
    const hit = el("rect", {x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent"}, s);
    const move = ev => {
      const r = s.getBoundingClientRect(), px = (ev.touches ? ev.touches[0].clientX : ev.clientX) - r.left;
      const i = Math.max(0, Math.min(n - 1, Math.round((px * W / r.width - m.l) / (W - m.l - m.r) * (n - 1))));
      cross.setAttribute("x1", xs(i)); cross.setAttribute("x2", xs(i)); cross.setAttribute("opacity", 1);
      let rows = "";
      cfg.series.forEach((sr, k) => {
        const v = sr.values[i];
        if (v == null) { dots[k].setAttribute("opacity", 0); return; }
        dots[k].setAttribute("cx", xs(i)); dots[k].setAttribute("cy", ys(v)); dots[k].setAttribute("opacity", 1);
        rows += `<br><span class=k style="background:${css(sr.color)}"></span>${sr.name}: <b>${cfg.yfmt ? cfg.yfmt(v) : sgn(v)}</b>`;
      });
      if (cfg.band && cfg.band.lo[i] != null && cfg.band.name) rows += `<br>${cfg.band.name}: ${cfg.yfmt ? cfg.yfmt(cfg.band.lo[i]) : sgn(cfg.band.lo[i])} to ${cfg.yfmt ? cfg.yfmt(cfg.band.hi[i]) : sgn(cfg.band.hi[i])}`;
      tip.innerHTML = `<b>${cfg.xfmt(X[i], i)}</b>` + rows;
      tip.style.left = Math.min(Math.max(xs(i) * r.width / W, 90), r.width - 90) + "px";
      tip.style.top = (m.t * r.height / H + 4) + "px"; tip.style.opacity = 1;
    };
    const leave = () => { cross.setAttribute("opacity", 0); dots.forEach(d => d.setAttribute("opacity", 0)); tip.style.opacity = 0; };
    hit.addEventListener("pointermove", move); hit.addEventListener("pointerleave", leave);
    hit.addEventListener("touchstart", move, {passive: true});
  }
  host.appendChild(tip); render();
  let t; new ResizeObserver(() => { clearTimeout(t); t = setTimeout(render, 80); }).observe(host);
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", render);
}

const monthTicks = (X, every) => {
  const out = []; let last = "";
  X.forEach((d, i) => { const dt = new Date(d + "T12:00:00"), k = dt.getFullYear() + "-" + dt.getMonth();
    if (k !== last && dt.getDate() <= 7 && dt.getMonth() % every === 0) out.push([i, dt.getMonth() === 0 ? String(dt.getFullYear()) : MON[dt.getMonth()]]); last = k; });
  return out;
};

const redrawScale = () => { const h = document.getElementById("scale"); if (h) { h.innerHTML = ""; drawScale(); } };
drawScale();
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", redrawScale);
if (document.getElementById("scale")) { let st; new ResizeObserver(() => { clearTimeout(st); st = setTimeout(redrawScale, 80); }).observe(document.getElementById("scale")); }
if (document.fonts) document.fonts.ready.then(redrawScale);

lineChart("c-level", {
  label: "Gas in storage this year compared with last year and the 5-year range",
  x: D.level.dates, band: {lo: D.level.min, hi: D.level.max, color: "--line", name: "5-yr range"},
  series: [
    {name: "5-yr average", values: D.level.avg, color: "--heat", dash: "5 4", width: 1.5},
    {name: String(D.level.prev_year), values: D.level.prev, color: "--faint", width: 1.5},
    {name: String(D.level.year), values: D.level.cur, color: "--ink", width: 2.5, last: true}],
  yfmt: v => Math.round(v).toLocaleString(),
  xfmt: d => "Week ending " + fmtD(d),
  xticks: X => X.map((d, i) => [i, +d.slice(5, 7) - 1, +d.slice(8)]).filter(([i, m, day]) => day <= 7 && m % 2 === 0).map(([i, m]) => [i, MON[m]]),
});

lineChart("c-pred", {
  label: "Model predictions compared with what EIA reported, last two years",
  x: D.pred.week, zero: true,
  band: {lo: D.pred.lower, hi: D.pred.upper, color: "--flame-soft", name: "Model range"},
  series: [
    {name: "5-year average", values: D.pred.avg5, color: "--heat", dash: "4 4", width: 1.5},
    {name: "Model forecast", values: D.pred.pred, color: "--flame", width: 2},
    {name: "EIA reported", values: D.pred.actual, color: "--ink", dots: true}],
  xfmt: d => "Week ending " + fmtD(d), xticks: X => monthTicks(X, 3),
});

// The page is rebuilt once or twice a day, so say so when this week's report time has passed.
const due = document.getElementById("due");
if (due && Date.now() > Date.parse(due.dataset.due)) due.innerHTML = "<b>EIA's report is out.</b> This forecast is scored at the next daily update.";

/* The dots slide out from the forecast once, when the record first scrolls into view. */
const land = document.querySelector(".landing");
if (land && "IntersectionObserver" in window) {
  const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { land.classList.add("go"); io.disconnect(); } }, {threshold: .3});
  io.observe(land);
}
"""


def _fmt(x, d=1):
    return "–" if pd.isna(x) else f"{x:.{d}f}"


_sgn = siteparts.sgn


def _clean(a):
    return [None if (v is None or (isinstance(v, float) and np.isnan(v))) else round(float(v), 1) for v in a]


def _level_data(wf: pd.DataFrame) -> dict:
    """Storage by week of the year. Earlier years are read off at the same calendar dates as this
    year's Fridays, so the average here matches the 5-year average quoted in the text."""
    s = wf.dropna(subset=["storage_bcf"]).set_index("week_ending")["storage_bcf"]
    year = int(s.index.max().year)
    days = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="W-FRI")
    t = s.index.values.astype("datetime64[D]").astype(float)

    def back(k):
        d = (days - pd.DateOffset(years=k)).values.astype("datetime64[D]").astype(float)
        return np.interp(d, t, s.values, left=np.nan, right=np.nan)

    past = pd.DataFrame({k: back(k) for k in range(1, 6)}, index=days)
    quoted = wf.set_index("week_ending")["storage_avg5"].reindex(days) if "storage_avg5" in wf else past[1] * np.nan
    return {"dates": [f"{d:%Y-%m-%d}" for d in days], "year": year, "prev_year": year - 1,
            "cur": _clean(s.reindex(days)), "prev": _clean(past[1]),
            "min": _clean(past.min(axis=1)), "max": _clean(past.max(axis=1)), "avg": _clean(quoted.fillna(past.mean(axis=1)))}


def build(src=None, dest=None) -> str:
    src = src or config.OUTPUT / "real"
    dest = dest or config.ROOT / "docs"
    (dest / "img").mkdir(parents=True, exist_ok=True)
    info = json.loads((src / "best.json").read_text()) if (src / "best.json").exists() else {}
    hold_file = src / "metrics_holdout.csv"
    m = pd.read_csv(hold_file if hold_file.exists() else src / "metrics.csv")
    pred = pd.read_csv(src / "predictions.csv", parse_dates=["week_ending"])
    q = pd.read_csv(src / "quality.csv", parse_dates=["week_ending"])
    now = pd.read_csv(src / "nowcast.csv", parse_dates=["week_ending"]) if (src / "nowcast.csv").exists() else None
    wf = pd.read_csv(src / "weekly_features.csv", parse_dates=["week_ending"])

    a = m[m["season"] == "all year"].set_index("model")
    from .report import MODEL_NAMES
    best = info.get("best") or a.loc[[n for n in MODEL_NAMES if n in a.index], "MAE (Bcf)"].idxmin()
    b, avg = a.loc[best], a.loc["5-year average"]
    s = m.set_index(["model", "season"])
    last = pred["week_ending"].max()
    lv = wf.dropna(subset=["storage_bcf"])
    level, level_week = lv["storage_bcf"].iloc[-1], lv["week_ending"].iloc[-1]
    hold_from = pd.Timestamp(info.get("holdout_from", config.HOLDOUT_START))
    chosen_on = info.get("chosen_on", f"{pred['week_ending'].min():%Y}-{hold_from.year - 1}")

    for f in CHARTS:
        if (src / f).exists():
            shutil.copy(src / f, dest / "img" / f)

    # ---- data for the charts -------------------------------------------------
    pb = pred[pred["model"] == best].sort_values("week_ending")
    p5 = pred[pred["model"] == "5-year average"].sort_values("week_ending")
    recent = pb[pb["week_ending"] > last - pd.DateOffset(years=2)]
    data = {"level": _level_data(wf),
            "pred": {"week": [f"{d:%Y-%m-%d}" for d in recent["week_ending"]], "pred": _clean(recent["pred"]),
                     "actual": _clean(recent["actual"]), "avg5": _clean(recent["avg5"]),
                     "lower": _clean(recent["lower"]), "upper": _clean(recent["upper"])}}
    today = pd.Timestamp.now(tz="America/New_York")
    # ---- the live record: forecasts locked before each report ------------------
    cons = pd.read_csv(config.DATA / "consensus.csv", parse_dates=["week_ending"]) \
        if (config.DATA / "consensus.csv").exists() else pd.DataFrame(columns=["week_ending", "consensus_bcf"])
    live = siteparts.with_consensus(forecastlog.scored(forecastlog.load(), wf), cons)

    # ---- the call -------------------------------------------------------------
    rn = src / "run_notes.json"
    warns = json.loads(rn.read_text()).get("warnings", []) if rn.exists() else []
    notice_html = ("<p class=notice><b>Data notice.</b> " + " ".join(html.escape(w) for w in warns) + "</p>") if warns else ""
    pending, title = None, "The next gas storage forecast is on its way"
    call_html = f"<article class=call><p class=what>No prediction is waiting for an EIA report right now.</p>{siteparts.trust(live)}</article>"
    nb = now[now["model"] == best].sort_values("week_ending") if now is not None else pd.DataFrame()
    if not nb.empty:
        nb = nb[~nb["week_ending"].isin(lv["week_ending"])]    # already reported: an old nowcast file
    if not nb.empty:
        r = nb.iloc[0].copy()
        wk = r["week_ending"]
        due = forecastlog.report_due(wk)
        log = forecastlog.load()
        row = log[log["week_ending"] == wk]
        saved = ""
        if len(row):
            row = row.iloc[-1]
            saved = f", saved {pd.Timestamp(row['logged_at']).tz_convert('America/New_York'):%b %-d, %-I:%M %p} ET"
            if today >= due:           # report time has passed: show the forecast that was locked
                r[["pred", "lower", "upper", "avg5"]] = row[["pred", "lower", "upper", "avg5"]]
        pending = {**r[["week_ending", "pred", "lower", "upper"]].to_dict(), "due": due}
        data["now"] = {k: round(float(r[k]), 1) for k in ["pred", "lower", "upper", "avg5"]}
        title = siteparts.headline(r["pred"], r["avg5"], r["lower"], r["upper"])
        fc = int(r.get("forecast_days", 0) or 0)
        wx = wf[wf["week_ending"] == wk]
        why = siteparts.weather_line(wx.iloc[0] if len(wx) else None, fc)
        after = ""
        past = lv[lv["week_ending"] == wk - pd.Timedelta(days=7)]
        if len(past) and len(wx) and pd.notna(wx["storage_avg5"].iloc[0]):
            lev = past["storage_bcf"].iloc[0] + siteparts.whole(r["pred"])
            gap = siteparts.whole(lev - wx["storage_avg5"].iloc[0])
            after = (f"<div><span class=kicker>Storage after</span><div class=val>{lev:,.0f} <small>Bcf</small></div>"
                     f"<div class=sub2>{abs(gap):,} {'above' if gap >= 0 else 'below'} average</div></div>")
        way, bias = siteparts.lean(live)
        leans = siteparts.lean_line(way, bias)
        kept = (f" Live, it has caught {int(live['in_range'].sum())} of {len(live)}." if len(live) else "")
        wider = " Days that use a weather forecast add more uncertainty." if fc else ""
        way_p = siteparts.whole(r["pred"])
        direction = "taken out of storage" if way_p < 0 else "added to storage" if way_p > 0 else "of change in storage"
        call_html = f"""<article class=call aria-label="This week's forecast">
<p class=when id=due data-due="{due.isoformat()}"><b>Latest forecast</b>{saved}. EIA reports <b>{due:%A, %b %-d}, {due:%-I:%M} {'a.m.' if due.hour < 12 else 'p.m.'} ET</b></p>
<div class=call-main>
<div><p class=say><span>I expect the report to show</span>
<span class=figline><span class=fig>{siteparts.num(r['pred'])}</span><span class=unit>billion cubic<br>feet (Bcf)</span></span>
<span><b>{direction}</b> in the week ending {wk:%b %-d}.</span></p>
<p class=what>{siteparts.versus_normal(r['pred'], r['avg5'])}</p><p class=why>{why}</p></div>
<div class=side>
<div><span class=kicker>5-year average</span><div class="val avg">{siteparts.moved(r['avg5'])}</div></div>
<div><span class=kicker>Likely range (80%)</span><div class=val>{siteparts.moved_range(r['lower'], r['upper'])}</div></div>
{after}
</div></div>
{siteparts.trust(live)}
<div class=scale id=scale></div>
<div class=keys><span><i class=k-pred></i>Forecast</span><span><i class=k-range></i>80% range</span>
<span><i class=k-avg></i>5-year average</span></div>
<p class=fine>The range is built to catch 8 in 10 results.{kept}{leans}{wider}</p>
</article>"""

    # ---- live record ----------------------------------------------------------
    live_html = ""
    if not live.empty:
        n, k = len(live), int(live["in_range"].sum())
        old = int(live["source"].astype(str).str.startswith("commit").sum())
        early = f" The log file began later, so its first {old} rows were copied from the site's own commits made before each report." if old else ""
        used = live["model"].nunique()
        versions = f" {['', 'One', 'Two', 'Three', 'Four', 'Five'][used] if used < 6 else used} versions of the model made these forecasts; the table shows which." if used > 1 else ""
        live_html = f"""<section>
<span class=kicker>Live record</span>
<h2>Right in {k} of {n} live forecasts. The target is 8 in 10.</h2>
<p class=sub><b>Right</b> means EIA's number landed inside the range published beforehand. Near misses count as wrong. {siteparts.luck(k, n)}</p>
<div class=panel><h3>{siteparts.landing_title(live)}</h3>
{siteparts.landing(live, pending)}
<div class=keys style="margin-top:12px"><span><i class=k-range></i>Published range</span><span><i class=k-dot></i>EIA, inside</span><span><i class=k-ring></i>EIA, outside</span></div>
<details><summary>Every forecast, with lock times</summary>
<p class=sub>Each forecast was saved before EIA's release; the <a href="{REPO_URL}/commits/main">public commit history</a> shows when.{early}{versions}</p>
{siteparts.log_table(live)}</details></div>
{siteparts.report_card(live)}
{siteparts.misses(live)}
</section>"""

    # ---- backtest -------------------------------------------------------------
    hold = pb[pb["week_ending"] >= hold_from].dropna(subset=["actual"])
    closer = float(((hold["pred"] - hold["actual"]).abs() < (hold["avg5"] - hold["actual"]).abs()).mean() * 100)
    inside = float(((hold["actual"] >= hold["lower"]) & (hold["actual"] <= hold["upper"])).mean() * 100)

    # ---- money ----------------------------------------------------------------
    money_html = ""
    vf = src / "value.json"
    if vf.exists():
        v = json.loads(vf.read_text())
        pnl, t = v["total_pnl"], v["t_stat"]
        if pnl <= 0:
            verdict = f"Trading one contract per report would have lost ${abs(pnl):,.0f}"
        elif t is None or abs(t) < 2:
            verdict = "Trading on it would have made no more than luck explains"
        else:
            verdict = f"Trading one contract per report would have made ${pnl:,.0f}"
        v18 = v.get("all_since_2018") or {}
        since = (f"Since 2018 the result is {'−' if v18['total_pnl'] < 0 else '+'}${abs(v18['total_pnl']):,.0f} over {v18['reports']} reports. "
                 if "total_pnl" in v18 else "")
        edge = "" if pnl > 0 and t is not None and t >= 2 else "Traders already watch the same weather, so beating the average is not an edge.\n"
        money_html = f"""<section>
<span class=kicker>Economic value</span>
<h2>{verdict}</h2>
<p class=sub>{v['reports']} reports, {pd.Timestamp(v['from']):%Y} to {pd.Timestamp(v['to']):%Y}, before costs; {v['hit_rate_pct']:.0f}% of trades paid.
The test bought gas futures the day before a report when the model expected less gas than the 5-year average, and sold when it expected more.
{since}{edge}Prices end in April 2024, when EIA stopped publishing them.</p>
</section>"""

    # ---- method table ---------------------------------------------------------
    plain = {"5-year average": "Standard guess (5-year average)",
             "Weather-adjusted 5-yr avg": "5-year average, adjusted for weather",
             "Gradient boosting": "Gradient-boosted trees", "Ridge regression": "Ridge regression",
             "Same week last year": "Same week last year", "Last week's change": "Same as last week",
             "Ridge, customer-weighted weather": "Ridge, weather weighted by gas customers",
             "Ridge + supply data": "Ridge plus LNG exports and production",
             "Regional model": "Five regional models, added up"}
    plain[best] = f"This model ({best.lower()})"
    rows = "".join(
        f"<tr{' class=best' if name == best else ''}><td>{html.escape(plain.get(name, name))}</td>"
        f"<td>{_fmt(r['MAE (Bcf)'])}</td><td>{_fmt(r['beats 5-yr avg (% of weeks)'], 0)}%</td>"
        f"<td>{_fmt(r['surprise direction right (%)'], 0)}{'%' if pd.notna(r['surprise direction right (%)']) else ''}</td>"
        f"<td>{_fmt(r['80% range covered (%)'], 0)}%</td></tr>"
        for name, r in pd.concat([a.loc[[best]], a.drop(index=best)]).iterrows())

    flagged = ""
    for _, r in q[q["check"] == "unexplained change"].iterrows():
        try:
            eia = r["detail"].split(" Bcf vs model ")[0].replace("EIA ", "")
            mod = r["detail"].split(" Bcf vs model ")[1].split(" (")[0]
            eia, mod = (siteparts.moved(float(x.replace("−", "-").replace(",", ""))) for x in (eia, mod))
            flagged += (f"<li><span class=d>Week ending {r['week_ending']:%b %-d, %Y}</span><br>"
                        f"EIA reported {eia}; the model said {mod}.</li>")
        except (IndexError, AttributeError, ValueError):
            continue
    repo = f"<a href='{REPO_URL}'>Code on GitHub</a>" if REPO_URL else ""

    same = data["level"]["dates"].index(f"{level_week:%Y-%m-%d}")
    top = ("That is above any of the previous five years at this time of year. " if level > data["level"]["max"][same] else
           "That is below any of the previous five years at this time of year. " if level < data["level"]["min"][same] else "")
    page = f"""<!doctype html><html lang=en><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Natural gas storage forecast | Hugh O'Donnell</title>
<meta name=description content="A weather-driven prediction of the weekly EIA natural gas storage report, with its full track record.">
<meta property="og:title" content="Natural gas storage forecast"><meta property="og:description" content="{title}{': ' + siteparts.moved(data['now']['pred']).replace(' ', ' Bcf ', 1) if 'now' in data else ''}. With its full live record, right and wrong.">
<meta property="og:image" content="https://hughod.com/gas-storage-forecast/og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:url" content="https://hughod.com/gas-storage-forecast/"><meta property="og:type" content="website"><meta name="twitter:card" content="summary_large_image">
<link rel=preconnect href=https://fonts.googleapis.com><link rel=preconnect href=https://fonts.gstatic.com crossorigin>
<link rel=stylesheet href="{FONTS}">
<link rel=canonical href="https://hughod.com/gas-storage-forecast/">
<link rel=icon href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cpath d='M16 3c3 6 9 9 9 16a9 9 0 0 1-18 0c0-4 2-6 4-8 0 3 1 5 3 5-1-5 0-9 2-13z' fill='%231d5fd1'/%3E%3C/svg%3E">
<style>{CSS}</style></head><body>
<div class=wrap>
<header class=mast>
<div class=row><span class=brand>Gas Storage Forecast</span><a class=by href="https://hughod.com/">Hugh O'Donnell</a></div>
</header>

<h1>I forecast the weekly US gas storage report before it comes out</h1>
<p class=dek>Each week the US Energy Information Administration (EIA) reports how much natural gas was added to storage or taken out. Traders and utilities watch it because it can move gas prices. <a href="https://hughod.com/notes/gas.html">What is this?</a></p>
{notice_html}
{call_html}

{live_html}

<section>
<span class=kicker>Backtest</span>
<h2>Since {hold_from:%Y} the average miss is {b['MAE (Bcf)']:.0f} Bcf, against {avg['MAE (Bcf)']:.0f} for the 5-year average</h2>
<p class=sub>{len(hold)} past weeks, replayed using only earlier weeks to train. Likely flattering: these weeks were seen while
the model was being improved. Winter miss {s.loc[(best, "withdrawal"), "MAE (Bcf)"]:.0f} against {s.loc[("5-year average", "withdrawal"), "MAE (Bcf)"]:.0f}; summer {s.loc[(best, "injection"), "MAE (Bcf)"]:.0f} against {s.loc[("5-year average", "injection"), "MAE (Bcf)"]:.0f}.</p>
<div class=scores>
<div class=score><span class=kicker>Average miss</span><div class=v>{b['MAE (Bcf)']:.0f} <small>Bcf</small></div><div class=n>vs {avg['MAE (Bcf)']:.0f} for the 5-year average</div></div>
<div class=score><span class=kicker>Right</span><div class=v>{inside:.0f}%</div><div class=n>landed inside the range; target 80%</div></div>
<div class=score><span class=kicker>Closer</span><div class=v>{closer:.0f}%</div><div class=n>of weeks closer than the 5-year average</div></div>
</div>
<div class=chart><h3>Forecast against actual, last two years</h3>
<div class=legend><span><i style="border-color:var(--flame)"></i>Forecast</span><span><i class=band style="background:var(--flame-soft)"></i>80% range</span>
<span><i class=dot style="background:var(--ink)"></i>EIA reported</span><span><i style="border-color:var(--heat);border-top-style:dashed"></i>5-year average</span></div>
<div class=plot id=c-pred></div></div>
</section>

{money_html}

<section>
<span class=kicker>Storage now</span>
<h2>{siteparts.level_title(level, lv['storage_avg5'].iloc[-1])}</h2>
<p class=sub><b class=num>{level:,.0f} Bcf</b> in the week ending {level_week:%B %-d, %Y}. {top}Storage fills from April to October and drains through the winter.</p>
<div class=chart>
<div class=legend><span><i style="border-color:var(--ink);border-top-width:3px"></i>{data['level']['year']}</span>
<span><i style="border-color:var(--faint)"></i>{data['level']['prev_year']}</span>
<span><i style="border-color:var(--heat);border-top-style:dashed"></i>5-year average</span>
<span><i class=band style="background:var(--line)"></i>Range of the previous 5 years</span></div>
<div class=plot id=c-level></div></div>
</section>

<section>
<h2>How it works</h2>
<p class=sub>Cold weeks burn gas for heat; hot weeks burn it to make power for air conditioning. Most of the weekly swing is weather.</p>
<ol class=steps>
<li><h3>Measure the weather</h3><p>Temperatures in {len(config.CITIES)} cities, weighted by where gas is used.</p></li>
<li><h3>Start from normal</h3><p>The average change for the same week over the past five years.</p></li>
<li><h3>Adjust</h3><p>A linear model learns how far weather and last week's surprise move storage from normal.</p></li>
<li><h3>Lock and score</h3><p>The forecast is saved before EIA reports, then marked right or wrong.</p></li>
</ol>
<div style="margin-top:30px">
<details><summary>Every method compared</summary>
<p class=sub>Backtest, {hold_from:%Y} onward. The model was picked on {chosen_on} results.</p>
<div class=tablewrap><table><thead><tr><th>Method</th><th>Average miss (Bcf)</th><th>Closer than 5-yr average</th>
<th>Right side of 5-yr average</th><th>Inside its range</th></tr></thead><tbody>{rows}</tbody></table></div></details>
{f"<details><summary>Weeks the weather couldn't explain</summary><p class=sub>The model missed these by far more than usual. Frozen wells, pipeline or LNG outages, and EIA reclassifying gas are common causes.</p><ul class=events>{flagged}</ul></details>" if flagged else ""}
<details><summary>Terms</summary><dl class=glossary>
<div><dt>Bcf</dt><dd>Billion cubic feet of gas. One Bcf heats about 15,000 homes for a year.</dd></div>
<div><dt>Injection and withdrawal</dt><dd>Gas put into storage (+, mostly April to October) or taken out (−, mostly winter).</dd></div>
<div><dt>5-year average</dt><dd>The average change for the same week over the past five years: the market's "normal".</dd></div>
<div><dt>EIA</dt><dd>The US Energy Information Administration, which publishes the storage number every week.</dd></div>
</dl></details></div>
</section>

<footer>Updated {today:%B %-d, %Y}, automatically every day. The latest EIA report covers the week ending {last:%B %-d, %Y}.
Data from EIA's weekly working gas in storage (Lower 48) and Open-Meteo temperatures. Built with Python, pandas and scikit-learn.
{repo}</footer>
</div>
<script>{JS.replace("__DATA__", json.dumps(data, separators=(",", ":")))}</script>
</body></html>"""
    (dest / "index.html").write_text(page)
    return str(dest / "index.html")
