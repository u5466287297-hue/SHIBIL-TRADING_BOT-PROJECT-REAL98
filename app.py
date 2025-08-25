import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import datetime

# Настройки
ASSETS = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "USDJPY=X",
    "GBP/JPY": "GBPJPY=X",
    "AUD/USD": "AUDUSD=X"
}

REFRESH_INTERVAL = 60  # секунди

# Индикатори
def compute_indicators(data):
    data["EMA5"] = data["Close"].ewm(span=5, adjust=False).mean()
    data["EMA20"] = data["Close"].ewm(span=20, adjust=False).mean()
    delta = data["Close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    data["RSI"] = 100 - (100 / (1 + rs))
    ema12 = data["Close"].ewm(span=12, adjust=False).mean()
    ema26 = data["Close"].ewm(span=26, adjust=False).mean()
    data["MACD"] = ema12 - ema26
    data["Signal"] = data["MACD"].ewm(span=9, adjust=False).mean()
    high_low = data["High"] - data["Low"]
    high_close = (data["High"] - data["Close"].shift()).abs()
    low_close = (data["Low"] - data["Close"].shift()).abs()
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    tr = ranges.max(axis=1)
    data["ATR"] = tr.rolling(14).mean()
    return data

# Сигнали
def get_signal(symbol):
    data = yf.download(symbol, interval="1m", period="1d")
    if len(data) < 30:
        return None, data
    data = compute_indicators(data)

    ema5 = data["EMA5"].iloc[-1]
    ema20 = data["EMA20"].iloc[-1]
    rsi = data["RSI"].iloc[-1]
    macd = data["MACD"].iloc[-1]
    signal_line = data["Signal"].iloc[-1]
    atr = data["ATR"].iloc[-1]
    volume = data["Volume"].iloc[-1]

    conditions = []
    if ema5 > ema20: conditions.append("BUY")
    elif ema5 < ema20: conditions.append("SELL")

    if rsi > 55: conditions.append("BUY")
    elif rsi < 45: conditions.append("SELL")

    if macd - signal_line > 0.0001: conditions.append("BUY")
    elif macd - signal_line < -0.0001: conditions.append("SELL")

    if volume < data["Volume"].mean() * 0.5 or atr < data["ATR"].mean() * 0.7:
        return None, data

    if conditions.count("BUY") >= 2:
        return "BUY", data
    elif conditions.count("SELL") >= 2:
        return "SELL", data

    return None, data

# Streamlit UI
st.set_page_config(page_title="Trading Bot Pro", layout="wide")
st.title("📊 Trading Bot Pro (Web)")

# избор на актив
asset = st.selectbox("Избери актив:", list(ASSETS.keys()))
signal, data = get_signal(ASSETS[asset])

# графика
fig = go.Figure()
fig.add_trace(go.Candlestick(
    x=data.index, open=data["Open"], high=data["High"],
    low=data["Low"], close=data["Close"], name="Цена"
))
fig.add_trace(go.Scatter(x=data.index, y=data["EMA5"], name="EMA5", line=dict(color="green")))
fig.add_trace(go.Scatter(x=data.index, y=data["EMA20"], name="EMA20", line=dict(color="red")))
fig.update_layout(template="plotly_dark", height=500)
st.plotly_chart(fig, use_container_width=True)

# сигнал
if signal == "BUY":
    st.success("🟢 Сигнал: BUY")
elif signal == "SELL":
    st.error("🔴 Сигнал: SELL")
else:
    st.warning("⚪ Няма сигнал")

# таймер за обновяване
now = datetime.datetime.now()
seconds_left = REFRESH_INTERVAL - (now.second % REFRESH_INTERVAL)
st.info(f"⏳ Оставащо време до обновяване: {seconds_left} сек.")

# PocketOption бутони
st.markdown("---")
st.subheader("🎯 PocketOption")
col1, col2 = st.columns(2)
with col1:
    st.link_button("🟢 BUY (Call)", "https://pocketoption.com/en/cabinet/demo-trade/")
with col2:
    st.link_button("🔴 SELL (Put)", "https://pocketoption.com/en/cabinet/demo-trade/")
