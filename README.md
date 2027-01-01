# NGX Market Scanner

A Python market-scanning script for selected Nigerian Exchange tickers. It retrieves 4-hour technical-analysis indicators through the `tradingview-ta` package and checks a dual-confirmation BUY setup.

## Strategy logic
- Covers selected Banking, Consumer Goods and Telecommunications tickers.
- Uses Stoch RSI K and Bollinger Band values from the 4-hour interval.
- Checks Stoch RSI K at or below 20 and the calculated low-band position at or below 20.
- Requires at least 10% calculated upside to the upper Bollinger Band.
- Sends each ticker's alert at most once per day per running process.
- Repeats the scan every four hours.

## Requirements
- Python 3.10 or later
- Dependencies in `requirements.txt`
- Gmail SMTP credentials if email alerts are required

## Setup
1. Create and activate a virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Set `EMAIL_ADDRESS`, `EMAIL_PASSWORD`, and `RECIPIENT_EMAIL` in your environment. See `.env.example`.
4. Run `python ngx_scanner.py`.

Never commit real credentials. If a credential has previously been exposed, revoke it and create a replacement.

## Limitations
This is an experimental alerting script, not an order-execution system. It depends on third-party market data and indicator availability. Signals are not guaranteed returns or investment advice. Validate data, ticker symbols, strategy assumptions and risk controls before relying on alerts.
