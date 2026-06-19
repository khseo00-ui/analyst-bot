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
FINNHUB_API_KEY  = os.environ["FINNHUB_API_KEY"]
TELEGRAM_TOKEN   = os.environ["TELEGRAM_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

_today     = date.today()
_weekday   = _today.weekday()
_look_back = 3 if _weekday == 0 else 1

TODAY     = _today.strftime("%Y-%m-%d")
FROM_DATE = (_today - timedelta(days=_look_back)).strftime("%Y-%m-%d")

CALLS_PER_MIN = 55
SLEEP_BETWEEN = 60 / CALLS_PER_MIN
# ─────────────────────────────────────────────────────

SP500_TICKERS = [
    "MMM","AOS","ABT","ABBV","ACN","ADBE","AMD","AES","AFL","A","APD","ABNB","AKAM","ALB","ARE","ALGN","ALLE","LNT","ALL","GOOGL","GOOG","MO","AMZN","AMCR","AEE","AAL","AEP","AXP","AIG","AMT","AWK","AMP","AME","AMGN","APH","ADI","ANSS","AON","APA","AAPL","AMAT","APTV","ACGL","ADM","ANET","AJG","AIZ","T","ATO","ADSK","ADP","AZO","AVB","AVY","AXON","BKR","BALL","BAC","BK","BBWI","BAX","BDX","WRB","BBY","BIO","TECH","BIIB","BLK","BX","BA","BCB","BSX","BMY","AVGO","BR","BRO","BF-B","BLDR","BG","CDNS","CZR","CPT","CPB","COF","CAH","KMX","CCL","CARR","CTLT","CAT","CBOE","CBRE","CDW","CE","COR","CNC","CNX","CDAY","CF","CRL","SCHW","CHTR","CVX","CMG","CB","CHD","CI","CINF","CTAS","CSCO","C","CFG","CLX","CME","CMS","KO","CTSH","CL","CMCSA","CMA","CAG","COP","ED","STZ","CEG","COO","CPRT","GLW","CTVA","CSGP","COST","CTRA","CCI","CSX","CMI","CVS","DHR","DRI","DVA","DE","DAL","XRAY","DVN","DXCM","FANG","DLR","DFS","DG","DLTR","D","DPZ","DOV","DOW","DHI","DTE","DUK","DD","EMN","ETN","EBAY","ECL","EIX","EW","EA","ELV","LLY","EMR","ENPH","ETR","EOG","EPAM","EQT","EFX","EQIX","EQR","ESS","EL","ETSY","EG","EVRG","ES","EXC","EXPE","EXPD","EXR","XOM","FFIV","FDS","FICO","FAST","FRT","FDX","FIS","FITB","FSLR","FE","FI","FMC","F","FTNT","FTV","FOXA","FOX","BEN","FCX","GRMN","IT","GE","GEHC","GEN","GIS","GM","GPC","GILD","GS","HAL","HIG","HAS","HCA","DOC","HSIC","HSY","HES","HPE","HLT","HOLX","HD","HON","HRL","HST","HWM","HPQ","HUBB","HUM","HBAN","HII","IBM","IEX","IDXX","ITW","ILMN","INCY","IR","PODD","INTC","ICE","IFF","IP","IPG","INTU","ISRG","IVZ","INVH","IQV","IRM","JBHT","JBL","JKHY","J","JNJ","JCI","JPM","JNPR","K","KVUE","KDP","KEY","KEYS","KMB","KIM","KMI","KLAC","KHC","KR","LHX","LH","LRCX","LW","LVS","LDOS","LEN","LIN","LYV","LKQ","LMT","L","LOW","LULU","LYB","MTB","MRO","MPC","MKTX","MAR","MMC","MLM","MAS","MA","MTCH","MKC","MCD","MCK","MDT","MRK","META","MET","MTD","MGM","MCHP","MU","MSFT","MAA","MRNA","MHK","MOH","TAP","MDLZ","MPWR","MNST","MCO","MS","MOS","MSI","MSCI","NDAQ","NTAP","NFLX","NEM","NWSA","NWS","NEE","NKE","NI","NDSN","NSC","NTRS","NOC","NCLH","NRG","NUE","NVDA","NVR","NXPI","ORLY","OXY","ODFL","OMC","ON","OKE","ORCL","OTIS","PCAR","PKG","PANW","PARA","PH","PAYX","PAYC","PYPL","PNR","PEP","PFE","PCG","PM","PSX","PNW","PXD","PNC","POOL","PPG","PPL","PFG","PG","PGR","PLD","PRU","PEG","PTVE","PTC","PSA","PHM","QRVO","PWR","QCOM","DGX","RL","RJF","RTX","O","REG","REGN","RF","RSG","RMD","RVTY","ROK","ROL","ROP","ROST","RCL","SPGI","CRM","SBAC","SLB","STX","SEE","SRE","NOW","SHW","SPG","SWKS","SJM","SNA","SEDG","SO","LUV","SWK","SBUX","STT","STLD","STE","SYK","SYF","SNPS","SYY","TMUS","TROW","TTWO","TPR","TRGP","TGT","TEL","TDY","TFX","TER","TSLA","TXN","TXT","TMO","TJX","TSCO","TT","TDG","TRV","TRMB","TFC","TYL","TSN","USB","UDR","ULTA","UNP","UAL","UPS","URI","UNH","UHS","VLO","VTR","VRSN","VRSK","VZ","VRTX","VFC","VTRS","VICI","V","VMC","WAB","WBA","WMT","WBD","WM","WAT","WEC","WFC","WELL","WST","WDC","WRK","WY","WHR","WMB","WTW","GWW","WYNN","XEL","XYL","YUM","ZBRA","ZBH","ZTS"
]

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
    send_telegram(f"🔍 <b>애널리스트 등급 변경 스캔 시작</b>\n조회 기간: {FROM_DATE} ~ {TODAY}\n종목 수: {len(SP500_TICKERS)}개")

    results = []
    total = len(SP500_TICKERS)

    for i, ticker in enumerate(SP500_TICKERS, 1):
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
            print(f"[{i}/{total}] 진행 중... {len(results)}건 포착")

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
