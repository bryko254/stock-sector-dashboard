import pandas as pd

from analytics import compute_ticker_metrics, filter_prices, sector_summary, validate_price_data


def test_compute_ticker_metrics_classifies_relative_performance():
    prices = pd.DataFrame(
        [
            {"date": "2026-01-01", "ticker": "AAA", "company": "AAA", "sector": "Tech", "close": 100},
            {"date": "2026-01-02", "ticker": "AAA", "company": "AAA", "sector": "Tech", "close": 120},
            {"date": "2026-01-01", "ticker": "BBB", "company": "BBB", "sector": "Tech", "close": 100},
            {"date": "2026-01-02", "ticker": "BBB", "company": "BBB", "sector": "Tech", "close": 101},
            {"date": "2026-01-01", "ticker": "CCC", "company": "CCC", "sector": "Energy", "close": 100},
            {"date": "2026-01-02", "ticker": "CCC", "company": "CCC", "sector": "Energy", "close": 90},
            {"date": "2026-01-01", "ticker": "DDD", "company": "DDD", "sector": "Energy", "close": 100},
            {"date": "2026-01-02", "ticker": "DDD", "company": "DDD", "sector": "Energy", "close": 100},
        ]
    )

    metrics = compute_ticker_metrics(prices)
    classes = dict(zip(metrics["ticker"], metrics["classification"], strict=False))

    assert classes["AAA"] == "Outperforming"
    assert classes["CCC"] == "Lagging"
    assert "sector_return" in metrics.columns
    assert "relative_to_sector" in metrics.columns


def test_sector_summary_counts_classifications():
    prices = pd.DataFrame(
        [
            {"date": "2026-01-01", "ticker": "AAA", "company": "AAA", "sector": "Tech", "close": 100},
            {"date": "2026-01-02", "ticker": "AAA", "company": "AAA", "sector": "Tech", "close": 115},
            {"date": "2026-01-01", "ticker": "BBB", "company": "BBB", "sector": "Tech", "close": 100},
            {"date": "2026-01-02", "ticker": "BBB", "company": "BBB", "sector": "Tech", "close": 95},
        ]
    )

    summary = sector_summary(compute_ticker_metrics(prices))

    assert len(summary) == 1
    assert summary.loc[0, "stocks"] == 2
    assert summary.loc[0, "sector"] == "Tech"


def test_filter_prices_applies_sector_ticker_and_date_range():
    prices = pd.DataFrame(
        [
            {"date": "2026-01-01", "ticker": "AAA", "sector": "Tech", "close": 100},
            {"date": "2026-01-02", "ticker": "BBB", "sector": "Energy", "close": 90},
            {"date": "2026-01-03", "ticker": "AAA", "sector": "Tech", "close": 105},
        ]
    )

    filtered = filter_prices(
        prices,
        sectors=["Tech"],
        tickers=["AAA"],
        date_range=(pd.Timestamp("2026-01-02"), pd.Timestamp("2026-01-03")),
    )

    assert len(filtered) == 1
    assert filtered.loc[0, "ticker"] == "AAA"
    assert filtered.loc[0, "close"] == 105


def test_validate_price_data_normalizes_uploaded_csv():
    raw = pd.DataFrame(
        [
            {"date": "2026-01-01", "ticker": " aaa ", "sector": "Tech", "close": "100"},
            {"date": "2026-01-02", "ticker": "aaa", "sector": "Tech", "close": "110"},
            {"date": "bad-date", "ticker": "bbb", "sector": "Energy", "close": "95"},
            {"date": "2026-01-02", "ticker": "ccc", "sector": "Energy", "close": "-1"},
        ]
    )

    clean = validate_price_data(raw)

    assert list(clean["ticker"].unique()) == ["AAA"]
    assert list(clean.columns) == ["date", "ticker", "company", "sector", "close"]
    assert clean["company"].tolist() == ["AAA", "AAA"]


def test_validate_price_data_requires_two_observations_per_ticker():
    raw = pd.DataFrame(
        [{"date": "2026-01-01", "ticker": "AAA", "sector": "Tech", "close": 100}]
    )

    try:
        validate_price_data(raw)
    except ValueError as exc:
        assert "at least two" in str(exc)
    else:
        raise AssertionError("Expected ValueError for single-observation ticker")
