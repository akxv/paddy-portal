# Paddy Portal

Paddy and rice prices for every reporting state and district of India, linked to the season, monsoon, El Niño, world prices, exports, support price and news, with a rule-based judgment: sell, store or buy.

**Open it: https://akxv.github.io/paddy-portal/**

Everything is plain Python and statistics. No AI model is used anywhere: not for the forecasts, and not for reading the news.

## How it updates

GitHub runs `python -m paddy.update` twice a day (about 8:50 am and 7:20 pm in India). GitHub sometimes starts timed jobs late or skips one, so there are two backup times for each; a backup does nothing if the data is less than five hours old. It reads every source, redoes the whole analysis, tests it again on past years and publishes the page. If a source does not answer, the last good data stays and the page says so.

| Source | What it gives |
| --- | --- |
| Agmarknet (Ministry of Agriculture) | Monthly prices by state, district, mandi and variety, from 2001 |
| data.gov.in, or an open copy of the same feed | Daily mandi prices |
| NASA POWER, Open-Meteo | Rain so far, 16-day forecast, six-month outlook |
| NOAA | El Niño index, weekly sea temperature, season chances |
| World Bank, USDA, European Central Bank | World rice and fertiliser prices, India's crop, exports and stocks, the rupee |
| Google News in English, Marathi and Hindi | Headlines, scored by the written rules in `paddy/news.py` |

Agmarknet's daily report pages ask for a CAPTCHA, so they are not used.

## Run it on your own computer

You need Python 3.8 or newer and nothing else. On a Mac, open `Start Paddy Portal.command`. Anywhere else:

    python3 run.py

It first copies the newest data from the online portal, which takes a few seconds. If the online copy is more than 15 hours old, it collects everything itself. "Update now" at the top right always collects fresh data on your computer.

## Faster daily prices (optional)

Get a free key at https://data.gov.in (register, then My Account, then Generate API Key).
On GitHub: Settings, Secrets and variables, Actions, New repository secret, name `DATA_GOV_API_KEY`.
On your computer: put `{"data_gov_api_key": "your key"}` in `data/settings.json`. Never commit that file.

## How the judgment is made

1. **Season.** What the price did in every past year from this month to each of the next eight months, less rent, interest and weight loss. `paddy/analysis.py`
2. **Signals.** Eight outside readings, such as last monsoon or price against support price. Each one votes only if at least 60% of similar past months moved one way over six different years.
3. **News.** Each headline gets a topic, a direction and a strength from written patterns. In tests on 2010 to 2026 headlines the score had no link with later prices, so it can move the expected gain by 0.5% at most until that changes.
4. **Verdict.** Store: expected gain of 4% or more that paid in at least 65 of 100 past years. Sell now: 1% or less, or paid in fewer than half. Sell part: in between. Each kind of advice is replayed on past harvests in every district; if it lost money for a crop, the portal stops giving it for that crop. Prices older than three months get no judgment.

Three-year scenarios use a three-factor model (India's crop, support price, last price level) refitted at every update. The page shows how each rule did in blind tests, including where it was no better than guessing.

Check the rules: `python3 tests/test_engine.py` and `python3 tests/test_news.py`.

## Yearly inputs

`data/annual.json` holds the support price, monsoon, crop, exports and stocks. New crop, export and stock figures arrive from USDA, the monsoon is estimated from NASA rain until IMD's figure is entered, and a new support price is picked up when three news outlets report the same number. Correct any of them in that file.

This is not investment advice. Map outlines: india-maps-data by udit-001. 3D: three.js. Type: Anek by Ek Type.
