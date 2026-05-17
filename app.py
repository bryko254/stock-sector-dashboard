from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analytics import (
    DEFAULT_UNIVERSE,
    compute_ticker_metrics,
    filter_prices,
    make_sample_prices,
    normalize_prices,
    sector_summary,
    universe_frame,
    validate_price_data,
)


st.set_page_config(
    page_title="Stock Sector Performance Dashboard",
    layout="wide",
)


CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2rem;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.7rem;
    }
    .small-note {
        color: #5f6b7a;
        font-size: 0.9rem;
    }
</style>
"""


@st.cache_data(show_spinner=False)
def load_sample_data(days: int) -> pd.DataFrame:
    return make_sample_prices(days=days)


@st.cache_data(show_spinner=False, ttl=60 * 30)
def load_live_data(tickers: list[str], period: str) -> pd.DataFrame:
    try:
        import yfinance as yf
    except ImportError as exc:
        raise RuntimeError("yfinance is not installed. Use sample data or install requirements.") from exc

    universe = universe_frame()
    lookup = universe.set_index("ticker")
    raw = yf.download(
        tickers=tickers,
        period=period,
        auto_adjust=True,
        progress=False,
        group_by="ticker",
        threads=True,
    )

    if raw.empty:
        raise RuntimeError("The live data provider returned no prices.")

    frames = []
    for ticker in tickers:
        if len(tickers) == 1:
            close = raw["Close"].dropna()
        else:
            if ticker not in raw.columns.get_level_values(0):
                continue
            close = raw[ticker]["Close"].dropna()

        if close.empty or ticker not in lookup.index:
            continue

        profile = lookup.loc[ticker]
        frames.append(
            pd.DataFrame(
                {
                    "date": close.index,
                    "ticker": ticker,
                    "company": profile["company"],
                    "sector": profile["sector"],
                    "close": close.values,
                }
            )
        )

    if not frames:
        raise RuntimeError("No usable live prices were returned for the selected tickers.")

    return pd.concat(frames, ignore_index=True)


@st.cache_data(show_spinner=False)
def load_uploaded_csv(uploaded_file) -> pd.DataFrame:
    data = pd.read_csv(uploaded_file)
    return validate_price_data(data)


@st.cache_data(show_spinner=False)
def make_csv_template() -> str:
    sample = make_sample_prices(days=20)
    return sample[["date", "ticker", "company", "sector", "close"]].to_csv(index=False)


def pct(value: float) -> str:
    return f"{value * 100:,.1f}%"


def money(value: float) -> str:
    return f"${value:,.2f}"


def render_header() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    st.title("Stock Sector Performance Dashboard")
    st.caption(
        "Track sector momentum, classify individual stocks, and compare price trends with Python, Pandas, Plotly, and Streamlit."
    )


def get_sidebar_inputs() -> tuple[pd.DataFrame, str]:
    st.sidebar.header("Data")
    source = st.sidebar.radio(
        "Source",
        ["Sample portfolio", "Upload CSV", "Live Yahoo Finance"],
        index=0,
    )
    universe = universe_frame()
    default_tickers = [profile.ticker for profile in DEFAULT_UNIVERSE]

    if source == "Sample portfolio":
        days = st.sidebar.slider("Trading days", min_value=60, max_value=360, value=180, step=20)
        prices = load_sample_data(days)
        source_note = "Sample data is deterministic and safe for demos."
    elif source == "Upload CSV":
        st.sidebar.caption("Required columns: date, ticker, sector, close. Optional: company.")
        uploaded_file = st.sidebar.file_uploader("Price history CSV", type=["csv"])
        st.sidebar.download_button(
            "Download CSV template",
            data=make_csv_template(),
            file_name="stock_sector_template.csv",
            mime="text/csv",
        )

        if uploaded_file is None:
            st.info("Upload a CSV file or switch back to sample data.")
            st.stop()

        try:
            prices = load_uploaded_csv(uploaded_file)
            source_note = f"Uploaded CSV loaded with {len(prices):,} valid price rows."
        except Exception as exc:
            st.error(f"CSV upload failed: {exc}")
            st.stop()
    else:
        tickers = st.sidebar.multiselect(
            "Tickers",
            options=default_tickers,
            default=default_tickers[:10],
        )
        period = st.sidebar.selectbox("Lookback", ["3mo", "6mo", "1y", "2y"], index=1)
        if not tickers:
            st.sidebar.warning("Select at least one ticker.")
            st.stop()
        try:
            prices = load_live_data(tickers, period)
            source_note = "Live data is provided by Yahoo Finance through yfinance."
        except Exception as exc:
            st.sidebar.error(f"Live data failed: {exc}")
            st.sidebar.info("Using sample data instead so the dashboard remains available.")
            prices = load_sample_data(180)
            source_note = "Fallback sample data is currently displayed."

    st.sidebar.markdown(f"<p class='small-note'>{source_note}</p>", unsafe_allow_html=True)
    return prices, source


def render_filters(prices: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.header("Filters")
    all_sectors = sorted(prices["sector"].dropna().unique())
    selected_sectors = st.sidebar.multiselect("Sectors", all_sectors, default=all_sectors)

    available_tickers = sorted(prices[prices["sector"].isin(selected_sectors)]["ticker"].unique())
    selected_tickers = st.sidebar.multiselect(
        "Tickers",
        available_tickers,
        default=available_tickers,
    )

    min_date = pd.to_datetime(prices["date"].min()).date()
    max_date = pd.to_datetime(prices["date"].max()).date()
    selected_dates = st.sidebar.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
        date_range = (pd.Timestamp(selected_dates[0]), pd.Timestamp(selected_dates[1]))
    else:
        date_range = (pd.Timestamp(min_date), pd.Timestamp(max_date))

    filtered = filter_prices(prices, selected_sectors, selected_tickers, date_range)
    if filtered.empty:
        st.warning("No data matches the selected filters.")
        st.stop()
    return filtered


def render_kpis(metrics: pd.DataFrame, sectors: pd.DataFrame) -> None:
    best_stock = metrics.iloc[0]
    weakest_stock = metrics.iloc[-1]
    best_sector = sectors.iloc[0]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Best stock", best_stock["ticker"], pct(best_stock["period_return"]))
    col2.metric("Top sector", best_sector["sector"], pct(best_sector["sector_return"]))
    col3.metric("Tracked stocks", f"{len(metrics)}")
    col4.metric("Average volatility", pct(metrics["volatility"].mean()))

    st.caption(
        f"Weakest ticker in the current filter is {weakest_stock['ticker']} at {pct(weakest_stock['period_return'])}."
    )


def render_charts(prices: pd.DataFrame, metrics: pd.DataFrame, sectors: pd.DataFrame) -> None:
    normalized = normalize_prices(prices)
    sector_order = sectors["sector"].tolist()

    left, right = st.columns([1.15, 0.85])
    with left:
        fig = px.line(
            normalized,
            x="date",
            y="indexed_close",
            color="ticker",
            hover_data=["company", "sector", "close"],
            labels={"indexed_close": "Indexed close", "date": "Date"},
            title="Indexed Stock Price Trends",
        )
        fig.update_layout(height=430, legend_title_text="Ticker")
        st.plotly_chart(fig, use_container_width=True)

    with right:
        fig = px.bar(
            sectors,
            x="sector_return",
            y="sector",
            orientation="h",
            color="sector_return",
            category_orders={"sector": sector_order},
            color_continuous_scale=["#b91c1c", "#f3f4f6", "#047857"],
            labels={"sector_return": "Return", "sector": "Sector"},
            title="Sector Performance",
        )
        fig.update_layout(height=430, coloraxis_showscale=False)
        fig.update_xaxes(tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns([0.95, 1.05])
    with left:
        class_counts = (
            metrics.groupby(["sector", "classification"])
            .size()
            .reset_index(name="stocks")
        )
        fig = px.bar(
            class_counts,
            x="sector",
            y="stocks",
            color="classification",
            barmode="stack",
            title="Classification Mix by Sector",
            color_discrete_map={
                "Outperforming": "#047857",
                "Neutral": "#64748b",
                "Lagging": "#b91c1c",
            },
        )
        fig.update_layout(height=390, legend_title_text="Class")
        st.plotly_chart(fig, use_container_width=True)

    with right:
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=metrics["volatility"],
                y=metrics["period_return"],
                mode="markers+text",
                text=metrics["ticker"],
                textposition="top center",
                marker={
                    "size": 14,
                    "color": metrics["relative_to_sector"],
                    "colorscale": "RdYlGn",
                    "showscale": True,
                    "colorbar": {"title": "vs sector"},
                },
                customdata=metrics[["company", "sector", "classification"]],
                hovertemplate=(
                    "<b>%{text}</b><br>%{customdata[0]}<br>"
                    "Sector: %{customdata[1]}<br>"
                    "Class: %{customdata[2]}<br>"
                    "Return: %{y:.1%}<br>"
                    "Volatility: %{x:.1%}<extra></extra>"
                ),
            )
        )
        fig.update_layout(
            title="Return vs Volatility",
            height=390,
            xaxis_title="Annualized volatility",
            yaxis_title="Period return",
        )
        fig.update_xaxes(tickformat=".0%")
        fig.update_yaxes(tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)


def render_tables(metrics: pd.DataFrame, sectors: pd.DataFrame) -> None:
    st.subheader("Rankings")
    display_metrics = metrics[
        [
            "ticker",
            "company",
            "sector",
            "last_price",
            "period_return",
            "sector_return",
            "relative_to_sector",
            "volatility",
            "max_drawdown",
            "classification",
        ]
    ].copy()
    for column in [
        "period_return",
        "sector_return",
        "relative_to_sector",
        "volatility",
        "max_drawdown",
    ]:
        display_metrics[column] = display_metrics[column] * 100

    st.dataframe(
        display_metrics,
        use_container_width=True,
        hide_index=True,
        column_config={
            "last_price": st.column_config.NumberColumn("Last price", format="$%.2f"),
            "period_return": st.column_config.NumberColumn("Return", format="%.1f%%"),
            "sector_return": st.column_config.NumberColumn("Sector avg", format="%.1f%%"),
            "relative_to_sector": st.column_config.NumberColumn("Vs sector", format="%.1f%%"),
            "volatility": st.column_config.NumberColumn("Volatility", format="%.1f%%"),
            "max_drawdown": st.column_config.NumberColumn("Max drawdown", format="%.1f%%"),
        },
    )

    with st.expander("Sector summary"):
        display_sectors = sectors.copy()
        for column in ["sector_return", "average_volatility"]:
            display_sectors[column] = display_sectors[column] * 100
        st.dataframe(
            display_sectors,
            use_container_width=True,
            hide_index=True,
            column_config={
                "sector_return": st.column_config.NumberColumn("Sector return", format="%.1f%%"),
                "average_volatility": st.column_config.NumberColumn("Avg volatility", format="%.1f%%"),
            },
        )


def main() -> None:
    render_header()
    prices, source = get_sidebar_inputs()
    filtered = render_filters(prices)
    metrics = compute_ticker_metrics(filtered)
    sectors = sector_summary(metrics)

    if metrics.empty or sectors.empty:
        st.warning("There is not enough price history to calculate metrics.")
        st.stop()

    render_kpis(metrics, sectors)
    render_charts(filtered, metrics, sectors)
    render_tables(metrics, sectors)

    st.divider()
    st.markdown(
        "Built as a client-style Streamlit dashboard prototype. "
        f"Current data mode: **{source}**. "
        f"Latest visible close: **{money(filtered['close'].iloc[-1])}**."
    )


if __name__ == "__main__":
    main()
