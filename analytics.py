from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


TRADING_DAYS_PER_YEAR = 252


@dataclass(frozen=True)
class TickerProfile:
    ticker: str
    company: str
    sector: str


DEFAULT_UNIVERSE = [
    TickerProfile("AAPL", "Apple", "Technology"),
    TickerProfile("MSFT", "Microsoft", "Technology"),
    TickerProfile("NVDA", "NVIDIA", "Technology"),
    TickerProfile("JPM", "JPMorgan Chase", "Financials"),
    TickerProfile("BAC", "Bank of America", "Financials"),
    TickerProfile("V", "Visa", "Financials"),
    TickerProfile("XOM", "Exxon Mobil", "Energy"),
    TickerProfile("CVX", "Chevron", "Energy"),
    TickerProfile("COP", "ConocoPhillips", "Energy"),
    TickerProfile("JNJ", "Johnson & Johnson", "Healthcare"),
    TickerProfile("PFE", "Pfizer", "Healthcare"),
    TickerProfile("MRK", "Merck", "Healthcare"),
    TickerProfile("AMZN", "Amazon", "Consumer Discretionary"),
    TickerProfile("TSLA", "Tesla", "Consumer Discretionary"),
    TickerProfile("HD", "Home Depot", "Consumer Discretionary"),
]

PRICE_COLUMNS = ["date", "ticker", "company", "sector", "close"]


def universe_frame(profiles: list[TickerProfile] | None = None) -> pd.DataFrame:
    rows = profiles or DEFAULT_UNIVERSE
    return pd.DataFrame([profile.__dict__ for profile in rows])


def make_sample_prices(days: int = 180, seed: int = 7) -> pd.DataFrame:
    """Create deterministic sample close prices for demo and test environments."""
    rng = np.random.default_rng(seed)
    end = pd.Timestamp.today().normalize()
    dates = pd.bdate_range(end=end, periods=days)
    profiles = universe_frame()
    sector_drifts = {
        "Technology": 0.0012,
        "Financials": 0.00035,
        "Energy": -0.0001,
        "Healthcare": 0.0002,
        "Consumer Discretionary": 0.00075,
    }
    sector_noise = {
        sector: rng.normal(drift, 0.011, size=len(dates))
        for sector, drift in sector_drifts.items()
    }

    frames: list[pd.DataFrame] = []
    for index, profile in profiles.iterrows():
        idiosyncratic = rng.normal(0, 0.012, size=len(dates))
        returns = sector_noise[profile["sector"]] + idiosyncratic
        start_price = 45 + index * 13 + rng.uniform(0, 20)
        prices = start_price * np.cumprod(1 + returns)
        frames.append(
            pd.DataFrame(
                {
                    "date": dates,
                    "ticker": profile["ticker"],
                    "company": profile["company"],
                    "sector": profile["sector"],
                    "close": prices.round(2),
                }
            )
        )

    return pd.concat(frames, ignore_index=True)


def normalize_prices(prices: pd.DataFrame) -> pd.DataFrame:
    required = {"date", "ticker", "close"}
    missing = required - set(prices.columns)
    if missing:
        raise ValueError(f"Missing required price columns: {sorted(missing)}")

    clean = prices.dropna(subset=["date", "ticker", "close"]).copy()
    clean["date"] = pd.to_datetime(clean["date"])
    clean = clean.sort_values(["ticker", "date"])
    first_close = clean.groupby("ticker")["close"].transform("first")
    clean["indexed_close"] = clean["close"] / first_close * 100
    clean["daily_return"] = clean.groupby("ticker")["close"].pct_change()
    return clean


def validate_price_data(prices: pd.DataFrame) -> pd.DataFrame:
    required = {"date", "ticker", "sector", "close"}
    missing = required - set(prices.columns)
    if missing:
        raise ValueError(f"Missing required CSV columns: {', '.join(sorted(missing))}")

    clean = prices.copy()
    has_company = "company" in clean.columns
    if not has_company:
        clean["company"] = ""

    clean = clean[PRICE_COLUMNS]
    clean["date"] = pd.to_datetime(clean["date"], errors="coerce")
    clean["ticker"] = clean["ticker"].astype(str).str.strip().str.upper()
    clean["company"] = clean["company"].astype(str).str.strip()
    if not has_company:
        clean["company"] = clean["ticker"]
    clean["sector"] = clean["sector"].astype(str).str.strip()
    clean["close"] = pd.to_numeric(clean["close"], errors="coerce")
    clean = clean.dropna(subset=["date", "ticker", "sector", "close"])
    clean = clean[clean["close"] > 0]

    if clean.empty:
        raise ValueError("No valid rows found after parsing the CSV.")

    observations = clean.groupby("ticker")["date"].nunique()
    valid_tickers = observations[observations >= 2].index
    clean = clean[clean["ticker"].isin(valid_tickers)]
    if clean.empty:
        raise ValueError("Each ticker needs at least two dated close prices.")

    return clean.sort_values(["ticker", "date"]).reset_index(drop=True)


def max_drawdown(close: pd.Series) -> float:
    running_peak = close.cummax()
    drawdown = close / running_peak - 1
    return float(drawdown.min())


def compute_ticker_metrics(prices: pd.DataFrame) -> pd.DataFrame:
    normalized = normalize_prices(prices)

    rows = []
    for ticker, group in normalized.groupby("ticker"):
        group = group.sort_values("date")
        first = float(group["close"].iloc[0])
        last = float(group["close"].iloc[-1])
        returns = group["daily_return"].dropna()
        rows.append(
            {
                "ticker": ticker,
                "company": group["company"].iloc[0] if "company" in group else ticker,
                "sector": group["sector"].iloc[0] if "sector" in group else "Unknown",
                "start_price": first,
                "last_price": last,
                "period_return": last / first - 1,
                "volatility": float(returns.std() * np.sqrt(TRADING_DAYS_PER_YEAR))
                if not returns.empty
                else 0.0,
                "max_drawdown": max_drawdown(group["close"]),
                "observations": len(group),
            }
        )

    metrics = pd.DataFrame(rows)
    if metrics.empty:
        return metrics

    sector_return = (
        metrics.groupby("sector")["period_return"]
        .mean()
        .rename("sector_return")
        .reset_index()
    )
    metrics = metrics.merge(sector_return, on="sector", how="left")
    metrics["relative_to_sector"] = metrics["period_return"] - metrics["sector_return"]
    metrics["classification"] = metrics.apply(classify_stock, axis=1)
    return metrics.sort_values("period_return", ascending=False).reset_index(drop=True)


def classify_stock(row: pd.Series, threshold: float = 0.03) -> str:
    relative = float(row.get("relative_to_sector", 0))
    period_return = float(row.get("period_return", 0))

    if relative >= threshold and period_return > 0:
        return "Outperforming"
    if relative <= -threshold or period_return < -threshold:
        return "Lagging"
    return "Neutral"


def sector_summary(metrics: pd.DataFrame) -> pd.DataFrame:
    if metrics.empty:
        return pd.DataFrame()

    summary = (
        metrics.groupby("sector")
        .agg(
            sector_return=("period_return", "mean"),
            average_volatility=("volatility", "mean"),
            stocks=("ticker", "count"),
            outperformers=("classification", lambda values: (values == "Outperforming").sum()),
            laggards=("classification", lambda values: (values == "Lagging").sum()),
        )
        .reset_index()
    )
    return summary.sort_values("sector_return", ascending=False).reset_index(drop=True)


def filter_prices(
    prices: pd.DataFrame,
    sectors: list[str] | None = None,
    tickers: list[str] | None = None,
    date_range: tuple[pd.Timestamp, pd.Timestamp] | None = None,
) -> pd.DataFrame:
    filtered = prices.copy()
    filtered["date"] = pd.to_datetime(filtered["date"])
    if sectors:
        filtered = filtered[filtered["sector"].isin(sectors)]
    if tickers:
        filtered = filtered[filtered["ticker"].isin(tickers)]
    if date_range:
        start, end = date_range
        filtered = filtered[(filtered["date"] >= start) & (filtered["date"] <= end)]
    return filtered.reset_index(drop=True)
