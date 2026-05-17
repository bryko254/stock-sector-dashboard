# Building a Stock Sector Performance Dashboard with Python and Streamlit

When clients ask for a "dashboard," the real work is usually not the charting library. The real work is turning a loose business question into a clear data model, useful metrics, and an interface that makes decisions easier.

For this build, the brief was simple:

> Build a Python dashboard that tracks and classifies stock performance within specific sectors, with visual insights into sector trends.

I turned that into a Streamlit app that compares stocks inside their sectors, ranks top and bottom performers, supports CSV uploads, and includes optional live market data through `yfinance`.

Live demo:

```text
https://stock-sector-dashboard.streamlit.app/
```

GitHub repository:

```text
https://github.com/bryko254/stock-sector-dashboard
```

## The Problem

Looking at one stock in isolation can be misleading.

If a stock is up 5 percent, that sounds good. But if the sector is up 15 percent over the same period, the stock may actually be underperforming. The reverse is also true: a stock down 2 percent might be holding up well if its whole sector is down much more.

So the dashboard needed to answer a few practical questions:

- Which sector is performing best?
- Which stocks are outperforming their sector?
- Which stocks are lagging?
- How volatile is each stock?
- Can a user bring their own price history?

That last point matters for client work. Many clients do not want to depend only on a public market data source. They may have internal watchlists, exported reports, or curated datasets. That is why I included a CSV upload mode in addition to sample data and optional live Yahoo Finance data.

Suggested screenshot:

```text
assets/screenshots/dashboard-overview.png
```

## The Tech Stack

The app uses a deliberately simple Python stack:

- Streamlit for the web app
- Pandas for data cleaning and metrics
- Plotly for interactive charts
- yfinance for optional live price data
- Pytest for testing the analytics logic

I kept the analytics code separate from the Streamlit UI. That makes the project easier to test and easier to extend later.

The main files are:

```text
app.py
analytics.py
requirements.txt
tests/test_analytics.py
```

`app.py` handles the Streamlit interface. `analytics.py` handles the reusable calculations and CSV validation.

## The Data Model

The app expects price data in a simple format:

```text
date, ticker, company, sector, close
```

Only four columns are required:

```text
date, ticker, sector, close
```

The `company` column is optional. If it is missing, the app uses the ticker symbol as the company label.

This small schema gives the app enough structure to calculate sector returns, stock-level returns, volatility, maximum drawdown, and relative performance.

For CSV uploads, the app validates the data before running calculations. It:

- parses dates
- normalizes ticker symbols
- converts close prices to numbers
- removes invalid or non-positive prices
- checks that every ticker has at least two dated prices

Suggested screenshot:

```text
assets/screenshots/csv-upload-mode.png
```

## Performance Metrics

For each ticker, the app calculates:

- period return
- annualized volatility
- maximum drawdown
- sector average return
- return relative to the sector

The most important metric is relative performance:

```text
stock return - sector average return
```

That tells us whether a stock is leading or lagging compared with its peers.

## Classification Logic

The classification is intentionally simple. A production finance app might need more advanced models, but a dashboard prototype should start with something transparent.

The app classifies stocks as:

- Outperforming: stock beats its sector average by at least 3 percentage points and has a positive return
- Lagging: stock trails its sector average by at least 3 percentage points or has a return below -3 percent
- Neutral: everything else

This rule is easy for a user to understand, easy to test, and easy to modify later.

Suggested screenshot:

```text
assets/screenshots/rankings-table.png
```

## Building the Streamlit Interface

The dashboard has three main interface layers.

First, the sidebar controls the data source. A user can choose:

- sample portfolio data
- uploaded CSV data
- live Yahoo Finance data

Second, the top of the dashboard shows quick KPIs:

- best stock
- top sector
- tracked stocks
- average volatility

Third, the main view shows charts and rankings:

- indexed stock price trends
- sector performance
- classification mix by sector
- return vs volatility
- ticker ranking table

The app defaults to deterministic sample data. That makes the demo reliable, even when live market data is unavailable or rate-limited.

## Deployment

I deployed the app on Streamlit Community Cloud.

The deployment flow is straightforward:

1. Push the project to GitHub.
2. Connect the repository to Streamlit Community Cloud.
3. Select the branch.
4. Set the main file path to `app.py`.
5. Deploy.

Streamlit Cloud reads `requirements.txt`, installs the dependencies, and runs the app. There is no server management, no Nginx, and no manual SSL setup.

Suggested screenshot:

```text
assets/screenshots/deployed-app.png
```

## What I Would Improve Next

This version is a strong prototype, but there are obvious next steps:

- add user-defined classification thresholds
- add benchmark comparison such as SPY
- add Excel export
- add sector rotation alerts
- add a richer stock universe editor
- support paid market data providers for production use

The Yahoo Finance mode is useful for demos and prototypes, but for a paid production app I would give the client the option to use a dedicated provider such as Polygon, Twelve Data, Alpha Vantage, IEX, or their own internal API.

## Conclusion

This project is a practical example of turning a broad dashboard request into a working product:

- define the data shape
- calculate metrics users can understand
- classify performance with transparent rules
- build a focused interface
- deploy a public demo

That is the value of Streamlit for freelance and client-facing work. It lets you move quickly from an idea to a working prototype that people can actually test.
