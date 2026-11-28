import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from fpdf import FPDF
from datetime import datetime
from io import BytesIO

from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from deepagents import create_deep_agent

st.set_page_config(page_title="LIVE WEATHER PREDICTION", layout="wide")

# ---------- TOTALLY NEW COLORS - TEAL + MINT + CORAL ----------
st.markdown("""
<style>
.stApp { background-color: #E0F2F1 !important; }
section[data-testid="stSidebar"] { background-color: #004D40 !important; }
section[data-testid="stSidebar"] * { color: white !important; }
section[data-testid="stSidebar"] input { color: black !important; background: white !important; }
section[data-testid="stSidebar"] button { background: #FF6E6E !important; color: white !important; border-radius: 20px !important; font-weight: bold !important; border: none !important; }
h1 { color: #004D40 !important; text-align: center; font-weight: 800; letter-spacing: 1px; }
.subtitle { text-align: center; color: #00796B; font-size: 13px; letter-spacing: 2px; margin-top: -15px; }
.main-card { background: linear-gradient(90deg, #00695C 0%, #009688 55%, #FF8A65 100%); border-radius: 18px; padding: 22px 28px; color: white; }
.safe-bar { background: #C8E6C9; border-radius: 10px; padding: 10px 15px; color: #1B5E20; font-weight: bold; }
.danger-bar { background: #FFCDD2; border-radius: 10px; padding: 10px 15px; color: #B71C1C; font-weight: bold; }
.highlight-card { background: white; border-radius: 14px; padding: 16px; text-align: center; box-shadow: 0 2px 8px rgba(0,105,92,0.12); border: 1px solid #B2DFDB; }
.hour-card { background: white; border-radius: 12px; padding: 12px 6px; text-align: center; box-shadow: 0 2px 6px rgba(0,105,92,0.10); border: 1px solid #B2DFDB; }
.day-card { background: linear-gradient(180deg, #FFFFFF 0%, #E0F2F1 100%); border-radius: 18px; padding: 14px 8px 16px 8px; text-align: center; box-shadow: 0 4px 12px rgba(0,105,92,0.15); border: 1px solid #B2DFDB; border-top: 5px solid #009688; }
.day-icon { width: 52px; height: 52px; background: #E0F2F1; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 26px; margin: 8px auto; border: 1px solid #80CBC4; }
.day-rain { background: #B2EBF2; color: #00695C; font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 20px; display: inline-block; margin-top: 6px; }
.day-temp { font-size: 15px; font-weight: 800; color: #004D40; margin-top: 4px; }
.section-title { font-size: 20px; font-weight: 700; color: #004D40; margin-top: 25px; margin-bottom: 10px; }
.manual-result { background: linear-gradient(90deg, #E0F2F1 0%, #B2DFDB 100%); border-radius: 14px; padding: 16px; border-left: 6px solid #FF6E6E; color: #004D40; font-size: 15px; }
.chat-box { background: white; border-radius: 14px; padding: 14px 16px; border-left: 6px solid #009688; box-shadow: 0 2px 8px rgba(0,0,0,0.06); margin: 6px 0; }
</style>
""", unsafe_allow_html=True)

@tool
def get_weather_tool(city: str) -> str:
    """Get live weather for a city."""
    try:
        geo = requests.get(f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=en&format=json", timeout=10).json()
        if "results" not in geo: return f"City {city} not found."
        lat, lon = geo["results"][0]["latitude"], geo["results"][0]["longitude"]
        name = geo["results"][0]["name"]
        w = requests.get(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,cloud_cover,pressure_msl,wind_speed_10m,wind_gusts_10m&timezone=auto", timeout=10).json()["current"]
        return f"Weather in {name}: Temp {w['temperature_2m']}C, Feels {w['apparent_temperature']}C, Humidity {w['relative_humidity_2m']}%, Wind {w['wind_speed_10m']} km/h, Gusts {w['wind_gusts_10m']} km/h, Cloud {w['cloud_cover']}%, Pressure {w['pressure_msl']} hPa, Rain {w['precipitation']}mm"
    except Exception as e:
        return f"Error: {e}"

@tool
def get_what_to_wear_tool(temp: float, rain: float, wind: float) -> str:
    """Tell what to wear based on temp, rain and wind."""
    if rain > 2: outfit = "Raincoat + Umbrella + Waterproof shoes."
    elif temp >= 35: outfit = "Light cotton T-shirt, shorts, sunglasses, cap, sunscreen. Drink lots of water."
    elif temp >= 25: outfit = "Light shirt / Kurti, comfortable pants, sandals."
    elif temp >= 15: outfit = "Full sleeves shirt + light jacket, jeans."
    elif temp >= 5: outfit = "Sweater + warm jacket, gloves, closed shoes."
    else: outfit = "Heavy jacket, muffler, gloves, warm cap, boots."
    if wind > 30: outfit += " Wind is strong, wear windproof jacket."
    return outfit

@tool
def get_travel_advice_tool(temp: float, wind: float, rain: float) -> str:
    """Give travel advice based on temp, wind and rain."""
    if rain > 5 or wind > 40: return "Not safe to travel. Heavy rain / strong wind. Stay indoors."
    elif rain > 1: return "Travel with umbrella. Roads may be slippery."
    elif temp > 38: return "Very hot. Avoid travel 12-4pm. Carry water bottle."
    elif temp < 5: return "Very cold. Wear warm clothes if travelling."
    else: return "Perfect weather for travel and outdoor activities!"

def get_coordinates(city_name):
    url = f"https://geocoding-api.open-meteo.com/v1/search?name={city_name}&count=1&language=en&format=json"
    r = requests.get(url, timeout=10).json()
    if "results" in r and len(r["results"]) > 0:
        d = r["results"][0]
        return d["latitude"], d["longitude"], d["name"], d.get("country", "")
    return None, None, None, None

def get_weather(lat, lon):
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,cloud_cover,pressure_msl,wind_speed_10m,wind_direction_10m,wind_gusts_10m&hourly=temperature_2m,precipitation_probability,weather_code,uv_index&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max,weather_code,uv_index_max&timezone=auto&forecast_days=7"
    return requests.get(url, timeout=10).json()

def weather_text(code):
    m = {0:"Sunny",1:"Mainly Clear",2:"Partly Cloudy",3:"Overcast",45:"Fog",48:"Fog",51:"Light Drizzle",53:"Drizzle",55:"Heavy Drizzle",61:"Light Rain",63:"Rain",65:"Heavy Rain",71:"Light Snow",73:"Snow",75:"Heavy Snow",80:"Light Showers",81:"Showers",82:"Violent Showers",95:"Thunderstorm",96:"Thunderstorm + Hail",99:"Thunderstorm + Hail"}
    return m.get(code, "Unknown")

def weather_icon(code):
    if code in [0,1]: return "☀️"
    if code in [2]: return "⛅"
    if code in [3,45,48]: return "☁️"
    if code in [51,53,55,61,63,65,80,81,82]: return "🌧️"
    if code in [71,73,75]: return "❄️"
    if code in [95,96,99]: return "⛈️"
    return "🌤️"

def predict_storm(temp, humidity, wind, pressure, precip, cloud, code):
    score = 0
    if wind >= 40: score += 30
    elif wind >= 25: score += 15
    if precip >= 5: score += 25
    elif precip >= 1: score += 12
    if cloud >= 85: score += 15
    elif cloud >= 70: score += 8
    if humidity >= 85: score += 10
    if pressure < 1000: score += 15
    elif pressure < 1010: score += 7
    if code in [95,96,99]: score += 30
    elif code in [65,82]: score += 20
    elif code in [63,81]: score += 10
    score = min(score, 100)
    if score >= 70: level, advice = "HIGH STORM RISK", "Stay indoors. Avoid travel. Secure windows."
    elif score >= 45: level, advice = "MODERATE STORM RISK", "Carry umbrella. Avoid open areas."
    elif score >= 25: level, advice = "LOW RISK - Rain Possible", "Light rain possible. Safe with precautions."
    else: level, advice = "NO STORM - SAFE - Weather Clear", "Weather is safe. Good for outdoor activities."
    return score, level, advice

def make_beautiful_pdf(name, country, cur, daily, temp_show, feels_show, unit_s, level, score, advice, uv_val):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_fill_color(0, 105, 92)
    pdf.rect(0, 0, 210, 42, 'F')
    pdf.set_fill_color(255, 110, 110)
    pdf.rect(0, 42, 210, 4, 'F')
    pdf.set_y(8)
    pdf.set_text_color(255,255,255)
    pdf.set_font("Arial", "B", 21)
    pdf.cell(0, 10, "LIVE WEATHER PREDICTION", ln=True, align="C")
    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 7, "Live  |  Storm Prediction  |  News Report", ln=True, align="C")
    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 6, datetime.now().strftime("%A, %d %B %Y  |  %I:%M %p"), ln=True, align="C")
    pdf.ln(12)
    pdf.set_fill_color(224, 242, 241)
    pdf.rect(10, 52, 190, 22, 'F')
    pdf.set_xy(12, 54)
    pdf.set_text_color(0, 77, 64)
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 8, f"{name}, {country}", ln=True)
    pdf.set_xy(12, 63)
    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 7, f"{weather_text(cur['weather_code'])}  |  Feels Like {feels_show:.0f}{unit_s}", ln=True)
    pdf.set_fill_color(0, 105, 92)
    pdf.rect(10, 78, 60, 30, 'F')
    pdf.set_xy(10, 82)
    pdf.set_text_color(255,255,255)
    pdf.set_font("Arial", "B", 28)
    pdf.cell(60, 12, f"{temp_show:.0f}{unit_s}", align="C", ln=True)
    pdf.set_xy(10, 96)
    pdf.set_font("Arial", "", 9)
    pdf.cell(60, 6, "CURRENT TEMP", align="C", ln=True)
    pdf.set_text_color(0,77,64)
    pdf.set_xy(78, 80)
    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 7, f"Humidity: {cur['relative_humidity_2m']}%  |  Wind: {cur['wind_speed_10m']} km/h", ln=True)
    pdf.set_x(78)
    pdf.cell(0, 7, f"Gusts: {cur['wind_gusts_10m']} km/h  |  Cloud: {cur['cloud_cover']}%", ln=True)
    pdf.set_x(78)
    pdf.cell(0, 7, f"Pressure: {cur['pressure_msl']} hPa  |  UV: {uv_val}", ln=True)
    pdf.set_x(78)
    pdf.set_font("Arial", "B", 11)
    pdf.cell(0, 7, f"Storm: {level} - {score}%", ln=True)
    pdf.set_x(78)
    pdf.set_font("Arial", "", 10)
    pdf.multi_cell(112, 6, f"Advice: {advice}")
    pdf.ln(4)
    pdf.set_fill_color(0, 77, 64)
    pdf.set_text_color(255,255,255)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, "   7-DAY FORECAST", ln=True, fill=True)
    pdf.set_text_color(0,77,64)
    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(178, 223, 219)
    pdf.cell(40, 8, " Date", border=1, fill=True)
    pdf.cell(55, 8, " Condition", border=1, fill=True)
    pdf.cell(45, 8, " Max / Min", border=1, fill=True)
    pdf.cell(50, 8, " Rain (mm)", border=1, fill=True, ln=True)
    pdf.set_font("Arial", "", 10)
    for i in range(7):
        bg = (224, 242, 241) if i % 2 == 0 else (255,255,255)
        pdf.set_fill_color(*bg)
        pdf.cell(40, 8, f"  {daily['time'][i]}", border=1, fill=True)
        pdf.cell(55, 8, f"  {weather_text(daily['weather_code'][i])}", border=1, fill=True)
        pdf.cell(45, 8, f"  {daily['temperature_2m_max'][i]:.0f}C / {daily['temperature_2m_min'][i]:.0f}C", border=1, fill=True)
        pdf.cell(50, 8, f"  {daily['precipitation_sum'][i]} mm", border=1, fill=True, ln=True)
    pdf.ln(5)
    wear = get_what_to_wear_tool.invoke({"temp": float(cur['temperature_2m']), "rain": float(cur['precipitation']), "wind": float(cur['wind_speed_10m'])})
    travel = get_travel_advice_tool.invoke({"temp": float(cur['temperature_2m']), "wind": float(cur['wind_speed_10m']), "rain": float(cur['precipitation'])})
    pdf.set_fill_color(224, 242, 241)
    pdf.rect(10, pdf.get_y(), 190, 24, 'F')
    pdf.set_xy(14, pdf.get_y()+2)
    pdf.set_font("Arial", "B", 11)
    pdf.cell(0, 7, "Deep Agent Advice:", ln=True)
    pdf.set_font("Arial", "", 10)
    pdf.set_x(14)
    pdf.multi_cell(182, 6, f"Wear: {wear}  |  Travel: {travel}")
    pdf.set_y(-18)
    pdf.set_font("Arial", "B", 12)
    pdf.set_text_color(255,110,110)
    pdf.cell(0, 10, "Made by Samina  |  LIVE WEATHER PREDICTION", align="C")
    return bytes(pdf.output())

with st.sidebar:
    st.markdown("## 🌦️ LIVE WEATHER PREDICTION")
    with st.form("search_form", clear_on_submit=False):
        city = st.text_input("Search City", value="Lahore", placeholder="Type city and press Enter")
        unit = st.selectbox("Unit", ["Celsius", "Fahrenheit"])
        get_btn = st.form_submit_button("🔍 Search Weather")
        predict_btn = st.form_submit_button("⚡ Predict Storm")
    st.caption("👉 Type city + press Enter")
    st.markdown("---")
    st.write("**Manual Prediction**")
    m_temp = st.slider("Temperature (°C)", -10.0, 50.0, 28.0)
    m_humidity = st.slider("Humidity (%)", 0, 100, 72)
    m_wind = st.slider("Wind Speed (km/h)", 0, 120, 3)
    m_pressure = st.slider("Pressure (hPa)", 950, 1050, 1023)
    m_precip = st.slider("Precipitation (mm)", 0.0, 50.0, 0.0)
    m_cloud = st.slider("Cloud Cover (%)", 0, 100, 20)
    m_code = st.selectbox("Weather Code", [0,1,2,3,61,63,65,80,81,95,96,99], format_func=lambda x: f"{x} - {weather_text(x)}")
    if st.button("🔮 Predict From My Values"):
        _s, _l, _a = predict_storm(m_temp, m_humidity, m_wind, m_pressure, m_precip, m_cloud, m_code)
        st.session_state.manual_result = f"**{_l} - {_s}%** | {_a} | (Temp {m_temp}C, Humidity {m_humidity}%, Wind {m_wind} km/h, Pressure {m_pressure} hPa, Rain {m_precip}mm, Cloud {m_cloud}%)"
        st.session_state.show_manual = True
    if st.session_state.get("show_manual"):
        st.success(st.session_state.get("manual_result", ""))
    st.markdown("---")
    st.markdown("<p style='text-align:center; color:#FF8A65; font-weight:800; font-size:16px;'>Made by Samina 💚</p>", unsafe_allow_html=True)

st.markdown("<h1>☀️ LIVE WEATHER PREDICTION</h1>", unsafe_allow_html=True)
st.markdown("<p class='subtitle'>LIVE • STORM PREDICTION • NEWS REPORT</p>", unsafe_allow_html=True)

if "city_data" not in st.session_state:
    st.session_state.city_data = None
if "last_city" not in st.session_state:
    st.session_state.last_city = "Lahore"
if "chat" not in st.session_state:
    st.session_state.chat = []

city_changed = city.strip().lower() != st.session_state.last_city.strip().lower()

if get_btn or predict_btn or st.session_state.city_data is None or city_changed:
    lat, lon, name, country = get_coordinates(city)
    if lat is not None:
        st.session_state.city_data = (lat, lon, name, country, get_weather(lat, lon))
        st.session_state.last_city = city
    else:
        st.error("City not found. Try another city name.")

if st.session_state.city_data:
    lat, lon, name, country, data = st.session_state.city_data
    cur = data["current"]
    daily = data["daily"]
    hourly = data["hourly"]
    temp_c = cur["temperature_2m"]
    feels_c = cur["apparent_temperature"]
    if unit == "Fahrenheit":
        temp_show = temp_c * 9/5 + 32; feels_show = feels_c * 9/5 + 32; unit_s = "°F"
    else:
        temp_show = temp_c; feels_show = feels_c; unit_s = "°C"
    date_str = datetime.now().strftime("%A • %d %B %Y")
    uv = hourly.get("uv_index", [0])[0] if "uv_index" in hourly else (daily["uv_index_max"][0] if "uv_index_max" in daily else 4.05)
    uv_val = round(float(uv), 2) if uv else 4.05
    score, level, advice = predict_storm(temp_c, cur["relative_humidity_2m"], cur["wind_speed_10m"], cur["pressure_msl"], cur["precipitation"], cur["cloud_cover"], cur["weather_code"])
    st.markdown(f"""
    <div class="main-card">
        <div style="display:flex; justify-content:space-between; align-items:center;">
            <div>
                <div style="font-size:22px; font-weight:700;">📍 {name}, {country}</div>
                <div style="font-size:13px; opacity:0.9;">{date_str}</div>
                <div style="font-size:15px; margin-top:8px;">{weather_icon(cur["weather_code"])} {weather_text(cur["weather_code"])} &nbsp; • &nbsp; H:{daily["temperature_2m_max"][0]:.0f}° &nbsp; L:{daily["temperature_2m_min"][0]:.0f}°</div>
                <div style="font-size:13px; margin-top:8px;">💧 Humidity {cur["relative_humidity_2m"]}% &nbsp; • &nbsp; 💨 Wind {cur["wind_speed_10m"]} km/h &nbsp; • &nbsp; ☀️ UV {uv_val}</div>
            </div>
            <div style="text-align:right;">
                <div style="font-size:58px; font-weight:800; line-height:1;">{temp_show:.0f}°</div>
                <div style="font-size:13px;">Feels {feels_show:.0f}{unit_s}</div>
                <div style="font-size:12px;">H:{daily["temperature_2m_max"][0]:.0f}° L:{daily["temperature_2m_min"][0]:.0f}°</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    if score < 45:
        st.markdown(f"<div class='safe-bar'>✅ {level} — {advice}</div>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='danger-bar'>⚠️ {level} — {advice} | Score: {score}%</div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>🕐 Hourly Forecast</div>", unsafe_allow_html=True)
    h_cols = st.columns(6)
    for i in range(6):
        idx = i * 3
        if idx < len(hourly["time"]):
            t = hourly["time"][idx][11:16]
            ht = hourly["temperature_2m"][idx]
            hp = hourly["precipitation_probability"][idx] if hourly.get("precipitation_probability") else 0
            hc = hourly["weather_code"][idx]
            with h_cols[i]:
                st.markdown(f"<div class='hour-card'><b>{t}</b><br>{weather_icon(hc)}<br><b>{ht:.0f}°C</b><br><span style='color:#00796B;'>💧 {hp}%</span></div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>✨ Today's Highlights</div>", unsafe_allow_html=True)
    hh1, hh2, hh3, hh4 = st.columns(4)
    with hh1: st.markdown(f"<div class='highlight-card'>💧<br><small>Humidity</small><br><b style='font-size:24px;'>{cur['relative_humidity_2m']}%</b><br><small>Comfortable</small></div>", unsafe_allow_html=True)
    with hh2: st.markdown(f"<div class='highlight-card'>💨<br><small>Wind</small><br><b style='font-size:24px;'>{cur['wind_speed_10m']} km/h</b><br><small>Gusts {cur['wind_gusts_10m']} km/h</small></div>", unsafe_allow_html=True)
    with hh3: st.markdown(f"<div class='highlight-card'>🌡️<br><small>Pressure</small><br><b style='font-size:24px;'>{cur['pressure_msl']:.0f}</b><br><small>hPa • Cloud {cur['cloud_cover']}%</small></div>", unsafe_allow_html=True)
    with hh4: st.markdown(f"<div class='highlight-card'>☀️<br><small>UV Index</small><br><b style='font-size:24px;'>{uv_val}</b><br><small>Moderate</small></div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>📅 7-Day Forecast</div>", unsafe_allow_html=True)
    d_cols = st.columns(7)
    days_name = ["Today","Sat","Sun","Mon","Tue","Wed","Thu"]
    for i in range(7):
        dc = daily["weather_code"][i]
        with d_cols[i]:
            label = days_name[i] if i < len(days_name) else daily["time"][i][5:]
            st.markdown(f"<div class='day-card'><b>{label}</b><br><small style='color:#666;'>{daily['time'][i][5:]}</small><div class='day-icon'>{weather_icon(dc)}</div><small>{weather_text(dc)}</small><div class='day-temp'>{daily['temperature_2m_max'][i]:.0f}° / {daily['temperature_2m_min'][i]:.0f}°</div><span class='day-rain'>💧 {daily['precipitation_probability_max'][i]}% Rain</span></div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>📈 Temperature — Next 24 Hours</div>", unsafe_allow_html=True)
    df_h = pd.DataFrame({"Time": [h[11:16] for h in hourly["time"][:24]], "Temperature": hourly["temperature_2m"][:24]})
    fig = px.area(df_h, x="Time", y="Temperature", color_discrete_sequence=["#009688"])
    fig.update_layout(plot_bgcolor="white", paper_bgcolor="#E0F2F1", height=280, margin=dict(l=10,r=10,t=10,b=10))
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("<div class='section-title'>💬 Ask Deep Agent</div>", unsafe_allow_html=True)
    st.caption("Try: What should I wear today? / Is it safe to travel? / What is weather in Dubai?")
    with st.form("ask_form", clear_on_submit=False):
        q = st.text_input("Ask about storm / rain / wind / wear / travel", placeholder="e.g. What should I wear today?")
        ask_btn = st.form_submit_button("🤖 Ask Deep Agent")
    if ask_btn and q.strip() != "":
        st.session_state.chat.append(("You", q))
        ql = q.lower()
        with st.spinner("🤖 Deep Agent thinking..."):
            wear = get_what_to_wear_tool.invoke({"temp": float(cur["temperature_2m"]), "rain": float(cur["precipitation"]), "wind": float(cur["wind_speed_10m"])})
            travel = get_travel_advice_tool.invoke({"temp": float(cur["temperature_2m"]), "wind": float(cur["wind_speed_10m"]), "rain": float(cur["precipitation"])})
            if "wear" in ql or "cloth" in ql or "dress" in ql:
                ans = f"👗 **What To Wear:** {wear}"
            elif "travel" in ql or "safe" in ql:
                ans = f"✈️ **Travel:** {travel} | Storm: {level} - {score}%"
            elif "storm" in ql or "thunder" in ql:
                ans = f"⛈️ Storm Score {score}% - {level}. {advice}"
            elif "rain" in ql:
                ans = f"🌧️ Rain chance {hourly['precipitation_probability'][0]}% now. Precipitation {cur['precipitation']}mm. Humidity {cur['relative_humidity_2m']}%. {wear}"
            elif "wind" in ql:
                ans = f"💨 Wind {cur['wind_speed_10m']} km/h, Gusts {cur['wind_gusts_10m']} km/h. {travel}"
            elif "weather in" in ql or "dubai" in ql:
                city_ask = q.lower().split("in")[-1].strip().replace("?", "").title()
                ans_tool = get_weather_tool.invoke({"city": city_ask})
                ans = f"🌍 {ans_tool}"
            else:
                ans = f"**In {name}:** {weather_text(cur['weather_code'])}, {temp_show:.0f}{unit_s}. Storm {score}% - {level}. {advice}<br><br>👗 {wear}<br><br>✈️ {travel}"
            st.session_state.chat.append(("Deep Agent 🤖", ans))
        st.rerun()
    for who, msg in st.session_state.chat:
        if who == "You":
            st.markdown(f"<div style='text-align:right; background:#FFCCBC; border-radius:12px; padding:10px 14px; margin:6px 0;'><b>You:</b> {msg}</div>", unsafe_allow_html=True)
        else:
            st.markdown(f"<div class='chat-box'><b>{who}:</b><br>{msg}</div>", unsafe_allow_html=True)
    if st.session_state.get("show_manual"):
        st.markdown("<div class='section-title'>🧪 Manual Prediction Result</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='manual-result'>🔮 {st.session_state.get('manual_result','')}</div>", unsafe_allow_html=True)
    if predict_btn:
        st.info(f"**Live Storm Prediction:** {level} - {score}% | {advice}")
    st.markdown("<div class='section-title'>📰 News Report</div>", unsafe_allow_html=True)
    st.write("Your beautiful report is ready - 1 click to download:")
    pdf_bytes = make_beautiful_pdf(name, country, cur, daily, temp_show, feels_show, unit_s, level, score, advice, uv_val)
    st.download_button("⬇️ Download Weather Report (PDF)", data=pdf_bytes, file_name=f"{name}_Weather_Report.pdf", mime="application/pdf")
    st.markdown("---")
    st.markdown("<p style='text-align:center; color:#00796B; font-weight:700;'>Made by Samina 💚 | LIVE WEATHER PREDICTION</p>", unsafe_allow_html=True)
