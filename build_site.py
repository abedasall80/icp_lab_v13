"""يبني موقعاً ثابتاً بعنوان: أداة تحليل موجات إليوت وفيبوناتشي مع قياس النتائج.
الصفحات: الرئيسية، التقرير، المنهجية، سجل التعلم الآلي. لا توصيات ولا وعود بالنجاح.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

import pandas as pd

from report_html import CSS
from chart import candles_svg

SITE_TITLE = "أداة تحليل موجات إليوت وفيبوناتشي مع قياس النتائج"
DESCRIPTION = ("أداة تحليل فني لموجات إليوت ومستويات فيبوناتشي على أطر زمنية متعددة، "
               "تعرض نتائج تاريخية قابلة للقياس مع توضيح منهجية الاختبار. ليست توصية استثمارية.")


JS = """<script>
(function(){{
  // ترتيب الجداول بالنقر على العنوان
  document.querySelectorAll('table').forEach(function(t){{
    t.querySelectorAll('th').forEach(function(th,ci){{
      th.style.cursor='pointer';
      th.addEventListener('click',function(){{
        var tb=t.tBodies[0], rows=Array.from(tb.rows), asc=th.dataset.asc!=='1';
        rows.sort(function(a,b){{
          var x=a.cells[ci].innerText.trim(), y=b.cells[ci].innerText.trim();
          var nx=parseFloat(x), ny=parseFloat(y);
          if(!isNaN(nx)&&!isNaN(ny)) return asc? nx-ny : ny-nx;
          return asc? x.localeCompare(y,'ar') : y.localeCompare(x,'ar');
        }});
        rows.forEach(function(r){{tb.appendChild(r)}});
        th.dataset.asc=asc?'1':'0';
      }});
    }});
  }});
  // مؤشر الشمعة: عرض O/H/L/C عند المرور
  var tip=document.getElementById('tip');
  document.querySelectorAll('.cndl').forEach(function(g){{
    g.addEventListener('mouseenter',function(){{
      if(!tip) return;
      tip.textContent='O '+g.dataset.o+'  H '+g.dataset.h+'  L '+g.dataset.l+'  C '+g.dataset.c;
    }});
  }});
}})();
</script>"""


def _page(title: str, body: str) -> str:
    nav = ('<nav><a href="index.html">الرئيسية</a><a href="report.html">التقرير</a>'
           '<a href="methodology.html">المنهجية</a><a href="learning.html">التعلم الآلي</a></nav>')
    return f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{html.escape(DESCRIPTION)}">
<title>{html.escape(title)} | {html.escape(SITE_TITLE)}</title>
<style>{CSS}
</style></head><body><main>
<header><h1>{html.escape(SITE_TITLE)}</h1>
<p class="sub">نتائج تاريخية لصفقات ورقية فقط. لا تنفيذ لأي أوامر، وليست توصية استثمارية.</p></header>
{nav}
{body}
{JS}
<footer>تحذير: المعلومات للبحث والتعليم فقط. الأداء السابق لا يضمن النتائج المستقبلية.</footer>
</main></body></html>"""


def build(table: pd.DataFrame, selected: str, gate: str, reason: str,
          state_path: Path, out_dir: Path, generated_utc: str, candles: pd.DataFrame | None = None) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    gate_ar = "مفعّلة" if gate == "ACTIVE" else "مراقبة (لا تنبيهات)"
    gate_cls = "active" if gate == "ACTIVE" else "shadow"

    if gate == "ACTIVE":
        signal_panel = ('<section class="card"><h2>الإشارات المفعّلة</h2>'
                        '<p class="muted">تظهر فقط لقواعد اجتازت البوابة. الإشارة ليست توصية، ولا تعني نسبة ربح.</p></section>')
    else:
        signal_panel = ('<section class="card"><h2>الإشارات المفعّلة</h2>'
                        '<div class="empty">لا توجد إشارات مفعّلة الآن. القاعدة لم تجتز البوابة، فلا تُعرض أي إشارة.</div></section>')
    chart_html = candles_svg(candles, markers=None) if candles is not None else "<p class='muted'>لا توجد شموع للرسم.</p>"
    index = _page("الرئيسية", f"""
<details open><summary>الشارت (شموع يابانية + فيبوناتشي)</summary>{chart_html}</details>
<section class="card"><div class="row">
<span class="badge {gate_cls}">البوابة: {gate_ar}</span>
<span class="muted">القاعدة المختارة: <b>{html.escape(selected)}</b></span></div>
<p class="muted">{html.escape(reason)}</p></section>
{signal_panel}
<details><summary>ما تفعله هذه الأداة</summary>
<p>تحلل موجات إليوت ومستويات فيبوناتشي على بيانات تاريخية، ثم تقيس كل قاعدة بعد الرسوم،
وتعرض النتيجة كما هي، حتى لو كانت سلبية.</p></details>
<details><summary>ما لا تفعله</summary>
<p>لا تعطي توصيات شراء أو بيع، ولا تعد بنسب نجاح، ولا تعرض أي إشارة لم تجتز البوابة.</p></details>""")

    rows = []
    for _, r in table.iterrows():
        n = int(r["holdout_trades"]) if pd.notna(r["holdout_trades"]) else 0
        exp = r["holdout_expectancy_r"]
        cls = "" if pd.isna(exp) else ("pos" if exp > 0 else "neg")
        exp_txt = "—" if pd.isna(exp) else f"{exp:.3f}"
        flag = ' <span class="low">(عينة صغيرة)</span>' if n < 100 else ""
        rows.append(f"<tr><td>{html.escape(str(r['strategy']))}{flag}</td><td>{n}</td>"
                    f"<td class='{cls}'>{exp_txt}</td><td>{r['null_p_value']:.3f}</td>"
                    f"<td>{html.escape(str(r['gate']))}</td></tr>")
    report = _page("التقرير", f"""
<section class="card"><h2>مقارنة الاستراتيجيات (بيانات الاختبار الأحدث فقط)</h2>
<div class="wrap"><table><thead><tr><th>الاستراتيجية</th><th>صفقات الاختبار</th>
<th>التوقع بعد الرسوم (R)</th><th>قيمة p (مقابل العشوائي)</th><th>الحالة</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p class="muted">يُختار الأفضل من البيانات القديمة (70%)، ويُقيَّم على الأحدث (30%). تتطلب القاعدة 100 صفقة على الأقل وتوقعاً موجباً وقيمة p أقل من 0.05.</p>
</section>""")

    method = _page("المنهجية", """
<section class="card"><h2>كيف تُحسب النتائج</h2><ul>
<li>الدخول عند فتح الشمعة التالية لتأكيد الإشارة، لا بسعر الشمعة نفسها.</li>
<li>وقف الخسارة وهدف الربح مرتبطان بالتذبذب (ATR)، وتُحسب النتيجة بوحدة R.</li>
<li>الرسوم 10 نقاط أساس لكل جانب، وتُخصم من كل صفقة.</li>
<li>إن لامس السعر الوقف والهدف في الشمعة نفسها يُفترض أن الوقف تحقق أولاً (الحالة الأكثر تحفظاً).</li>
<li>التقييم يتم على بيانات لم تُستخدم في الاختيار.</li>
<li>قيمة p تقارن القاعدة بدخول عشوائي بعدد الصفقات نفسه.</li></ul></section>
<section class="card"><h2>ما لا تثبته النتائج</h2>
<p>لا تثبت أن القاعدة ستربح مستقبلاً، ولا تأخذ في الحسبان الانزلاق السعري الفعلي على كل عملة.</p></section>""")

    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {"decisions": []}
    drows = []
    for d in state.get("decisions", [])[-30:][::-1]:
        status = "قُبل" if d.get("accepted") else "رُفض / معطّل"
        drows.append(f"<tr><td>{html.escape(str(d.get('strategy','')))}</td><td>{d.get('resolved',0)}</td>"
                     f"<td>{status}</td><td>{html.escape(str(d.get('reason','')))}</td></tr>")
    learning = _page("التعلم الآلي", f"""
<section class="card"><h2>سجل قرارات الفلتر</h2>
<p class="muted">كل تشغيل يسجل هل قُبل الفلتر أم رُفض ولماذا. لا يُعرض أي وعد بالدقة.</p>
<div class="wrap"><table><thead><tr><th>الاستراتيجية</th><th>نتائج محسومة</th>
<th>القرار</th><th>السبب</th></tr></thead><tbody>{''.join(drows) or '<tr><td colspan=4>لا توجد قرارات بعد</td></tr>'}</tbody></table></div>
</section>""")

    for name, content in [("index.html", index), ("report.html", report),
                          ("methodology.html", method), ("learning.html", learning)]:
        (out_dir / name).write_text(content, encoding="utf-8")
    (out_dir / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")
    (out_dir / "generated.txt").write_text(f"Generated UTC: {generated_utc}\n", encoding="utf-8")
