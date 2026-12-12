"""صفحة نتائج عربية داكنة (RTL) مستقلة، تعمل على الجوال والكمبيوتر. بحث فقط، بدون أوامر تداول."""
from __future__ import annotations

import html

import pandas as pd

CSS = """
:root{--bg:#0b1020;--bg2:#111a33;--card:rgba(255,255,255,.04);--card2:rgba(255,255,255,.07);
--line:rgba(255,255,255,.10);--text:#eef2ff;--muted:#9aa6c7;
--teal:#2dd4bf;--violet:#8b5cf6;--amber:#fbbf24;--green:#34d399;--red:#fb7185;--blue:#60a5fa}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;color:var(--text);
background:radial-gradient(1200px 600px at 10% -10%,rgba(139,92,246,.25),transparent 60%),
radial-gradient(900px 500px at 110% 10%,rgba(45,212,191,.18),transparent 55%),var(--bg);
font:15px/1.75 "Segoe UI",Tahoma,Arial,sans-serif;direction:rtl}
main{max-width:1120px;margin:0 auto;padding:22px 14px 48px}
header{padding:18px 20px;border-radius:18px;margin-bottom:14px;
background:linear-gradient(135deg,rgba(139,92,246,.35),rgba(45,212,191,.22));border:1px solid var(--line)}
header h1{font-size:23px;margin:0 0 4px;font-weight:800}
.sub{color:#d7dcf0;margin:0;font-size:14px}
nav{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 16px}
nav a{padding:8px 14px;border-radius:999px;color:var(--text);text-decoration:none;
background:var(--card2);border:1px solid var(--line);font-weight:600}
nav a:hover{border-color:var(--teal);color:var(--teal)}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;margin-bottom:14px;
backdrop-filter:blur(6px)}
.card h2{font-size:17px;margin:0 0 10px;font-weight:800;color:#fff}
.row{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.badge{display:inline-block;padding:5px 13px;border-radius:999px;font-weight:800;font-size:13px}
.shadow{background:rgba(251,191,36,.14);color:var(--amber);border:1px solid rgba(251,191,36,.45)}
.active{background:rgba(52,211,153,.14);color:var(--green);border:1px solid rgba(52,211,153,.45)}
.muted{color:var(--muted);font-size:13px}
.wrap{overflow-x:auto;border:1px solid var(--line);border-radius:16px;background:var(--card)}
table{width:100%;border-collapse:collapse;min-width:640px}
th,td{padding:12px 13px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{font-size:12px;color:var(--muted);font-weight:700;background:rgba(139,92,246,.12)}
tr:last-child td{border-bottom:none}
tr:hover td{background:rgba(45,212,191,.05)}
.pos{color:var(--green);font-weight:800}.neg{color:var(--red);font-weight:800}
.low{color:var(--amber);font-size:12px}
details{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:12px 16px;margin-bottom:14px}
details summary{cursor:pointer;font-weight:800;font-size:16px;list-style:none}
details summary::after{content:"＋";float:left;color:var(--teal)}
details[open] summary::after{content:"－"}
.empty{padding:16px;border-radius:14px;border:1px dashed rgba(251,191,36,.5);color:#fde68a;background:rgba(251,191,36,.06)}
footer{color:var(--muted);font-size:12px;margin-top:20px;text-align:center}
@media (max-width:600px){main{padding:12px 10px}header h1{font-size:19px}}
"""

LABELS = {
    "strategy": "الاستراتيجية",
    "n": "عدد الصفقات (اختبار)",
    "wr": "نسبة الربح",
    "exp": "التوقع (R)",
    "pf": "معامل الربح",
    "dd": "أقصى تراجع (R)",
    "p": "قيمة p",
    "gate": "الحالة",
}


def _num(v, digits=4):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    if isinstance(v, float):
        return f"{v:.{digits}f}"
    return html.escape(str(v))


def _sign(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    return "pos" if v > 0 else "neg"


def _gate_badge(g: str) -> str:
    cls = "active" if g == "ACTIVE" else "shadow"
    label = "مفعّلة" if g == "ACTIVE" else "مراقبة"
    return f'<span class="badge {cls}">{label}</span>'


def render_html(table: pd.DataFrame, title: str, selected: str, gate: str, reason: str,
                generated_utc: str) -> str:
    rows = []
    for _, r in table.iterrows():
        n = int(r["holdout_trades"]) if pd.notna(r["holdout_trades"]) else 0
        low = f' <span class="low">(عينة صغيرة)</span>' if n < 100 else ""
        exp = r["holdout_expectancy_r"]
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(r['strategy']))}{low}</td>"
            f"<td>{n}</td>"
            f"<td>{_num(r['holdout_win_rate'], 3)}</td>"
            f"<td class='{_sign(exp)}'>{_num(exp)}</td>"
            f"<td>{_num(r['holdout_profit_factor'], 2)}</td>"
            f"<td>{_num(r['holdout_max_dd_r'], 2)}</td>"
            f"<td>{_num(r['null_p_value'], 3)}</td>"
            f"<td>{_gate_badge(str(r['gate']))}</td>"
            "</tr>"
        )
    headers = "".join(f"<th>{h}</th>" for h in LABELS.values())
    return f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><style>{CSS}</style></head>
<body><main>
<header>
  <h1>{html.escape(title)}</h1>
  <p class="sub">نتائج تاريخية لصفقات ورقية فقط. لا يتم تنفيذ أي أوامر، وهذه ليست توقعاً ولا ضماناً.</p>
</header>

<section class="card">
  <div class="row">
    <span class="badge {'active' if gate == 'ACTIVE' else 'shadow'}">البوابة: {html.escape('مفعّلة' if gate == 'ACTIVE' else 'مراقبة (SHADOW)')}</span>
    <span class="muted">القاعدة المختارة: <b>{html.escape(selected)}</b></span>
  </div>
  <p class="muted" style="margin:10px 0 0">{html.escape(reason)}</p>
</section>

<section class="card">
  <h2>جدول الاستراتيجيات</h2>
  <div class="wrap"><table>
    <thead><tr><th>{LABELS['strategy']}</th><th>{LABELS['n']}</th><th>{LABELS['wr']}</th>
    <th>{LABELS['exp']}</th><th>{LABELS['pf']}</th><th>{LABELS['dd']}</th>
    <th>{LABELS['p']}</th><th>{LABELS['gate']}</th></tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table></div>
</section>

<section class="card">
  <h2>قواعد القرار</h2>
  <p class="muted" style="margin:0">
    يُختار الأفضل من بيانات أول 70% فقط، ويُحكم عليه ببيانات آخر 30% فقط.
    لكي تصبح القاعدة مفعّلة: 100 صفقة على الأقل، وتوقع موجب بعد الرسوم، وقيمة p أقل من 0.05.
  </p>
</section>

<footer>آخر تحديث (UTC): {html.escape(generated_utc)}</footer>
</main></body></html>"""
