"""
analyst_scanner.py
------------------
매일 9시 45분 자동 실행 → 애널리스트 등급 변경 종목을 텔레그램으로 전송
사용 API: Finnhub 무료 플랜 (/stock/upgrade-downgrade)
"""

import requests
import pandas as pd
import time
import os
from datetime import date, timedelta

# ── 설정 (GitHub Secrets에서 자동 주입) ──────────────
FINNHUB_API_KEY = os.environ["FINNHUB_API_KEY"]
TELEGRAM_TOKEN  = os.environ["TELEGRAM_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

_today    = date.today()
_weekday  = _today.weekday()   # 월=0 ~ 일=6
_look_back = 3 if _weekday == 0 else 1

TODAY     = _today.strftime("%Y-%m-%d")
FROM_DATE = (_today - timedelta(days=_look_back)).strftime("%Y-%m-%d")

CALLS_PER_MIN = 55
SLEEP_BETWEEN = 60 / CALLS_PER_MIN
# ─────────────────────────────────────────────────────


def send_telegram(text: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    chunks = [text[i:i+4000] for i in range(0, len(text), 4000)]
    for chunk in chunks:
        requests.post(url, data={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": chunk,
            "parse_mode": "HTML"
        }, timeout=10)
        time.sleep(0.5)


def get_sp500_tickers() -> list[str]:
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    try:
        tables = pd.read_html(url)
        tickers = tables[0]["Symbol"].tolist()
        tickers = [t.replace(".", "-") for t in tickers]
        print(f"[INFO] S&P500 티커 {len(tickers)}개 로드 완료")
        return tickers
    except Exception as e:
        print(f"[ERROR] 티커 로드 실패: {e}")
        return []


def fetch_upgrades(ticker: str) -> list[dict]:
    url = "https://finnhub.io/api/v1/stock/upgrade-downgrade"
    params = {
        "symbol": ticker,
        "from":   FROM_DATE,
        "to":     TODAY,
        "token":  FINNHUB_API_KEY,
    }
    try:
        res = requests.get(url, params=params, timeout=10)
        if res.status_code == 200:
            return res.json()
        elif res.status_code == 429:
            print("[WARN] Rate limit → 60초 대기")
            time.sleep(60)
            return fetch_upgrades(ticker)
        else:
            return []
    except Exception:
        return []


def classify_action(from_grade: str, to_grade: str) -> str:
    up_kw   = {"buy", "outperform", "overweight", "strong buy", "positive"}
    down_kw = {"sell", "underperform", "underweight", "negative", "reduce"}

    fg = from_grade.lower()
    tg = to_grade.lower()

    from_pos = any(k in fg for k in up_kw)
    from_neg = any(k in fg for k in down_kw)
    to_pos   = any(k in tg for k in up_kw)
    to_neg   = any(k in tg for k in down_kw)

    if to_pos and not from_pos:
        return "⬆ 업그레이드"
    if to_neg and not from_neg:
        return "⬇ 다운그레이드"
    if to_pos and from_pos:
        return "→ 매수 유지"
    return "→ 등급 변경"


def main():
    send_telegram(f"🔍 <b>애널리스트 등급 변경 스캔 시작</b>\n조회 기간: {FROM_DATE} ~ {TODAY}")

    tickers = get_sp500_tickers()
    if not tickers:
        send_telegram("❌ 티커 로드 실패. 종료.")
        return

    results = []
    for i, ticker in enumerate(tickers, 1):
        items = fetch_upgrades(ticker)
        for item in items:
            action = classify_action(
                item.get("fromGrade", ""),
                item.get("toGrade", "")
            )
            results.append({
                "날짜":    item.get("gradeDate", ""),
                "티커":    ticker,
                "기관명":  item.get("company", ""),
                "변경 전": item.get("fromGrade", "(신규)"),
                "변경 후": item.get("toGrade", ""),
                "방향":    action,
            })

        if i % 100 == 0:
            print(f"[{i}/{len(tickers)}] 진행 중... {len(results)}건 포착")

        time.sleep(SLEEP_BETWEEN)

    if not results:
        send_telegram("📭 오늘 등급 변경 종목 없음")
        return

    df = pd.DataFrame(results)

    upgrades   = df[df["방향"] == "⬆ 업그레이드"]
    downgrades = df[df["방향"] == "⬇ 다운그레이드"]
    others     = df[~df["방향"].isin(["⬆ 업그레이드", "⬇ 다운그레이드"])]

    msg = f"📊 <b>애널리스트 등급 변경 결과</b> ({TODAY})\n"
    msg += f"총 {len(df)}건 | ⬆{len(upgrades)} ⬇{len(downgrades)} →{len(others)}\n\n"

    if not upgrades.empty:
        msg += "━━━ ⬆ 업그레이드 ━━━\n"
        for _, r in upgrades.iterrows():
            msg += f"<b>{r['티커']}</b> {r['변경 전']} → {r['변경 후']}\n"
            msg += f"  └ {r['기관명']}\n"

    if not downgrades.empty:
        msg += "\n━━━ ⬇ 다운그레이드 ━━━\n"
        for _, r in downgrades.iterrows():
            msg += f"<b>{r['티커']}</b> {r['변경 전']} → {r['변경 후']}\n"
            msg += f"  └ {r['기관명']}\n"

    if not others.empty:
        msg += "\n━━━ → 기타 변경 ━━━\n"
        for _, r in others.iterrows():
            msg += f"<b>{r['티커']}</b> {r['변경 전']} → {r['변경 후']}\n"
            msg += f"  └ {r['기관명']}\n"

    send_telegram(msg)
    print(f"[완료] {len(df)}건 텔레그램 전송 완료")


if __name__ == "__main__":
    main()
