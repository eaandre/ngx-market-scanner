import asyncio
import os
import smtplib
import uuid
import warnings
from datetime import datetime
from email.message import EmailMessage

import urllib3
from tradingview_ta import TA_Handler, Interval

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.simplefilter(action="ignore", category=FutureWarning)

EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS", "").strip()
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "").strip()
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL", "").strip()

SECTOR_MAP = {
    "Banking": ["ACCESSCORP", "ETI", "FIRSTHOLDCO", "FCMB", "FIDELITYBK", "GTCO", "STANBIC", "STERLINGNG", "UBA", "WEMABANK", "ZENITHBANK"],
    "Consumer Goods": ["BUAFOODS", "DANGSUGAR", "GUINNESS", "HONYFLOUR", "INTBREW", "NASCON", "NB", "NESTLE", "PZ", "UNILEVER"],
    "Telecommunications": ["AIRTELAF", "MTNN"],
}

ticker_to_sector = {
    ticker: sector for sector, tickers in SECTOR_MAP.items() for ticker in tickers
}
my_tickers = list(ticker_to_sector.keys())
sent_signals = {}


def validate_email_config():
    missing = [
        name
        for name, value in (
            ("EMAIL_ADDRESS", EMAIL_ADDRESS),
            ("EMAIL_PASSWORD", EMAIL_PASSWORD),
            ("RECIPIENT_EMAIL", RECIPIENT_EMAIL),
        )
        if not value
    ]
    if missing:
        raise RuntimeError(
            "Missing required environment variables: "
            + ", ".join(missing)
            + ". See .env.example."
        )


def send_signal_email(ticker, sector, current_price, target_price, upside_pct, recommendation):
    now = datetime.now()
    timestamp_str = now.strftime("%d %b %Y | %I:%M %p WAT")
    rec_id = f"TRD-{now.strftime('%Y%m%d')}-{str(uuid.uuid4())[:3].upper()}"

    msg = EmailMessage()
    msg["Subject"] = f"NGX {recommendation} ALERT: {ticker}"
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = RECIPIENT_EMAIL
    html_content = f"""
    <!DOCTYPE html>
    <html><body style="margin:0;padding:24px;background:#f4f4f4;font-family:Arial,sans-serif;">
    <table width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;margin:auto;background:#fff;padding:28px;border-radius:12px;">
      <tr><td>
        <p>Dear Client,</p>
        <p>A new trading opportunity in the <strong>{sector} sector</strong> has been identified.</p>
        <h3>TRADE SUMMARY</h3>
        <table width="100%" cellpadding="8" cellspacing="0">
          <tr><td>Ticker</td><td align="right"><strong>{ticker}</strong></td></tr>
          <tr><td>Action</td><td align="right"><strong>{recommendation}</strong></td></tr>
          <tr><td>Entry Price</td><td align="right">₦{current_price:.2f}</td></tr>
          <tr><td>Target Price</td><td align="right">₦{target_price:.2f}</td></tr>
          <tr><td>Expected Return</td><td align="right"><strong>{upside_pct:+.2f}%</strong></td></tr>
        </table>
        <p>Generated: {timestamp_str}</p>
        <p>Recommendation ID: {rec_id}</p>
        <p style="font-size:12px;color:#777;">For informational purposes only. This is not financial advice and does not guarantee returns. Investments in securities are subject to market risks.</p>
      </td></tr>
    </table></body></html>
    """
    msg.add_alternative(html_content, subtype="html")

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)
        print(f"[{timestamp_str}] Signal dispatched: NGX {recommendation} alert for {ticker}")
        return True
    except Exception as exc:
        print(f"[{timestamp_str}] Email failed for {ticker}: {exc}")
        return False


async def analyze_ticker(symbol: str):
    def _fetch():
        try:
            handler = TA_Handler(
                symbol=symbol,
                screener="nigeria",
                exchange="NSENG",
                interval=Interval.INTERVAL_4_HOURS,
            )
            indicators = handler.get_analysis().indicators
            close = indicators.get("close")
            high = indicators.get("high")
            low = indicators.get("low")
            srsi = indicators.get("Stoch.RSI.K")
            lower_bb = indicators.get("BB.lower")
            upper_bb = indicators.get("BB.upper")

            values = (close, high, low, srsi, lower_bb, upper_bb)
            if any(value is None for value in values) or upper_bb == lower_bb or close <= 0:
                return None

            percent_b_low = ((low - lower_bb) / (upper_bb - lower_bb)) * 100
            if srsi <= 20 and percent_b_low <= 20:
                upside = ((upper_bb - close) / close) * 100
                if upside >= 10.0:
                    return close, upper_bb, upside, "BUY"
            return None
        except Exception as exc:
            print(f"Analysis failed for {symbol}: {exc}")
            return None

    return await asyncio.to_thread(_fetch)


async def scan_market():
    now_str = datetime.now().strftime("%I:%M:%S %p")
    print(f"\n[{now_str}] Running NGX market scan [dual confirmation, BUY only]...")
    today_str = datetime.now().strftime("%Y-%m-%d")
    results = await asyncio.gather(*(analyze_ticker(ticker) for ticker in my_tickers))
    signals_found = 0

    for ticker, result in zip(my_tickers, results):
        if result is None:
            continue
        close_price, target_price, upside_pct, recommendation = result
        if sent_signals.get(ticker) == today_str:
            continue
        sector = ticker_to_sector.get(ticker, "Unknown")
        if send_signal_email(ticker, sector, close_price, target_price, upside_pct, recommendation):
            sent_signals[ticker] = today_str
            signals_found += 1

    print(f"Scan complete. Checked {len(my_tickers)} tickers.")
    if signals_found == 0:
        print("No new alerts were dispatched in this scan.")
    else:
        print(f"Dispatched {signals_found} new BUY alert(s).")


async def main():
    validate_email_config()
    while True:
        await scan_market()
        print("Entering four-hour sleep cycle.")
        await asyncio.sleep(14400)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nScanner halted safely.")
