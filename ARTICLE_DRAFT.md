# Building a Stock Sector Performance Dashboard with Python and Streamlit

## Introduction

Investors often look at individual stock performance, but sector context matters. A stock can be up 5 percent and still be weak if its sector is up 15 percent. This project builds a small dashboard that compares stocks inside their sectors and classifies each ticker as outperforming, neutral, or lagging.

Live demo:

```text
https://stock-sector-dashboard.streamlit.app/
```

GitHub repository:

```text
https://github.com/bryko254/stock-sector-dashboard
```

## What the dashboard does

The dashboard lets a user:

- Track stocks grouped by sector
- Upload their own CSV price history
- Compare indexed price trends
- Rank sectors by return
- Classify individual stocks against their sector average
- Review volatility and drawdown
- Filter by sector, ticker, and date range

Suggested screenshot:

```text
assets/screenshots/dashboard-overview.png
```

## Tech stack

- Python for the core logic
- Pandas for data analysis
- Plotly for interactive charts
- Streamlit for the web interface
- yfinance for optional live price data

## Data model

The app stores price data in a simple table:

```text
date, ticker, company, sector, close
```

That structure keeps the analysis flexible because the dashboard can work with live data, CSV data, or deterministic sample data.

CSV upload support is important for client work because many clients already have internal watchlists, exported reports, or manually curated stock universes. The app validates the uploaded file, normalizes ticker symbols, removes invalid prices, and ensures every ticker has at least two observations before calculating returns.

Suggested screenshot:

```text
assets/screenshots/csv-upload-mode.png
```

## Classification logic

For each ticker, the app calculates period return, volatility, maximum drawdown, sector average return, and relative performance against the sector.

The classification rule is intentionally simple:

- Outperforming: beats sector average by at least 3 percentage points and has a positive return
- Lagging: trails sector average by at least 3 percentage points or has a return below -3 percent
- Neutral: everything else

Suggested screenshot:

```text
assets/screenshots/rankings-table.png
```

## Building the Streamlit interface

The interface has three layers:

- Sidebar controls for data source, sectors, tickers, and date range
- KPI cards for best stock, top sector, tracked stocks, and volatility
- Charts and tables for deeper analysis

## Deployment

Streamlit Community Cloud is a good fit because it can deploy directly from GitHub and does not require managing a server. The app defaults to sample data so the live demo remains usable even if the external market data provider is unavailable.

Suggested screenshot:

```text
assets/screenshots/deployed-app.png
```

## Next improvements

- Add CSV upload
- Add user-defined classification thresholds
- Add benchmark comparison such as SPY
- Add alerts for sector rotation
- Add export to Excel

## Conclusion

This is a practical example of turning a vague dashboard request into a working prototype: define the data shape, calculate useful metrics, build a focused UI, and deploy it where clients can test it quickly.
