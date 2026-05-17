# Stock Sector Performance Dashboard

A Streamlit dashboard that tracks stock performance by sector, ranks individual tickers, and classifies each stock as outperforming, neutral, or lagging relative to its sector.

This project was built as a portfolio-ready version of a common freelance request: "Build a Python dashboard that classifies stock performance by sector and provides visual insights."

Live demo: https://stock-sector-dashboard.streamlit.app/

## Features

- Streamlit web dashboard
- Sample data mode for reliable demos
- Optional live Yahoo Finance mode through `yfinance`
- CSV upload mode for client-provided stock histories
- Sector-level return and volatility summaries
- Stock-level ranking table
- Relative sector classification
- Interactive charts with Plotly
- Clean structure for Streamlit Community Cloud deployment

## Screenshots

### Dashboard overview

![Dashboard overview](assets/screenshots/dashboard-overview.png)

### CSV upload mode

![CSV upload mode](assets/screenshots/csv-upload-mode.png)

### Rankings table

![Rankings table](assets/screenshots/rankings-table.png)

### Deployed app

![Deployed app](assets/screenshots/deployed-app.png)

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push this folder to a GitHub repository.
2. Go to Streamlit Community Cloud.
3. Create a new app from the GitHub repo.
4. Set the main file path to:

```text
app.py
```

5. Deploy.

The app defaults to sample data, so it should work even if the live market data provider is temporarily unavailable.

## How classification works

## CSV format

Upload files need these columns:

```csv
date,ticker,company,sector,close
2026-01-02,AAPL,Apple,Technology,192.53
2026-01-03,AAPL,Apple,Technology,194.12
```

Required columns:

- `date`
- `ticker`
- `sector`
- `close`

Optional column:

- `company`

Each ticker must have at least two dated close prices.

## How classification works

For each ticker, the app calculates:

- Period return
- Annualized volatility
- Maximum drawdown
- Sector average return
- Difference between stock return and sector return

Classification rule:

- `Outperforming`: stock beats sector average by at least 3 percentage points and has a positive return
- `Lagging`: stock trails sector average by at least 3 percentage points or has a return below -3 percent
- `Neutral`: everything else

## Suggested article title

Building a Stock Sector Performance Dashboard with Python and Streamlit
