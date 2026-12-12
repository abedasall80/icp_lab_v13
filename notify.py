"""إرسال ملخص بحثي إلى Telegram. لا يرسل توصيات شراء أو بيع، بل حالة البوابة والأرقام فقط.

يقرأ الأسرار من متغيرات البيئة فقط:
  TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
إن لم تكن موجودة يُطبع الملخص ولا يُرسل شيء.
"""
from __future__ import annotations

import os

import requests


def build_message(symbol: str, interval: str, selected: str, gate: str, table) -> str:
    row = table.loc[table["strategy"] == selected].iloc[0]
    n = int(row["holdout_trades"]) if row["holdout_trades"] == row["holdout_trades"] else 0
    exp = row["holdout_expectancy_r"]
    exp_txt = "—" if exp != exp else f"{exp:.3f} R"
    state = "مفعّلة" if gate == "ACTIVE" else "مراقبة (لا تنبيهات تداول)"
    return (
        f"ملخص بحثي (ورقي، تاريخي) - {symbol} {interval}\n"
        f"القاعدة: {selected}\n"
        f"الحالة: {state}\n"
        f"صفقات الاختبار: {n}\n"
        f"التوقع بعد الرسوم: {exp_txt}\n"
        "هذه نتائج تاريخية وليست توقعاً أو ضماناً، ولا تُعد توصية."
    )


def send(text: str) -> bool:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("[notify] Telegram secrets not set; message printed only:\n" + text)
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    r = requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=20)
    return r.status_code == 200
