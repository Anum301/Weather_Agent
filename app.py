import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from fpdf import FPDF
from datetime import datetime

st.set_page_config(page_title="LIVE WEATHER PREDICTION", layout="wide")

st.markdown("""
<style>
.stApp { background-color: #FFF9E8 !important; }
section[data-testid="stSidebar"] { background-color: #1A1A1A !important; }
section[data-testid="stSidebar"] * { color: white !important; }
section[data-testid="stSidebar"] input { color: black !important; background: white !important; }
section[data-testid="stSidebar"] button { background: #FFA726 !important; color: black !important; border-radius: 20px !important; font-weight: bold !important; border: none !important; }
h1 { color: #1A1A1A !important; text-align: center; font-weight: 800; letter-spacing: 1px; }
.subtitle { text-align: center; color: #666; font-size: 13px; letter-spacing: 2px; margin-top: -15px; }
.main-card { background: linear-gradient(90deg, #1E6FE8 0%, #2E86DE 55%, #E67E22 100%); border-radius: 18px; padding: 22px 28px; color: white; }
.safe-bar { background: #E8F8E8; border-radius: 10px; padding: 10px 15px; color: #2E7D32; font-weight: bold; }
.danger-bar { background: #FDE8E8; border-radius: 10px; padding: 10px 15px; color: #C62828; font-weight: bold; }
.highlight-card { background: white; border-radius: 14px; padding: 16px; text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
.hour-card { background: white; border-radius: 12px; padding: 12px 6px; text-align: center; box-shadow: 0 2px 6px rgba(0,0,0,0.06); }
.day-card { background: white; border-radius: 12px; padding: 12px 6px; text-align: center; box-shadow: 0 2px 6px rgba(0,0,0,0.06); }
.section-title { font-size: 20px; font-weight: 700; color: #1A1A1A; margin-top: 25px; margin-bottom: 10px; }
</style>
""", unsafe_allow_html=True)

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

# ---------- SIDEBAR - FIXED WITH FORM FOR ENTER ----------
with st.sidebar:
    st.markdown("## 🌦️ LIVE WEATHER PREDICTION")
    # FORM 1 - City Search - Enter will work now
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
    manual_btn = st.button("🔮 Predict From My Values")

st.markdown("<h1>☀️ LIVE WEATHER PREDICTION</h1>", unsafe_allow_html=True)
st.markdown("<p class='subtitle'>LIVE • STORM PREDICTION • NEWS REPORT</p>", unsafe_allow_html=True)

if "city_data" not in st.session_state:
    st.session_state.city_data = None
if "last_city" not in st.session_state:
    st.session_state.last_city = "Lahore"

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
                st.markdown(f"<div class='hour-card'><b>{t}</b><br>{weather_icon(hc)}<br><b>{ht:.0f}°C</b><br><span style='color:#1E90FF;'>💧 {hp}%</span></div>", unsafe_allow_html=True)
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
            st.markdown(f"<div class='day-card'><b>{label}</b><br>{weather_icon(dc)}<br><small>{weather_text(dc)}</small><br><b>{daily['temperature_2m_max'][i]:.0f}° / {daily['temperature_2m_min'][i]:.0f}°</b><br><span style='color:#1E90FF;'>💧 {daily['precipitation_probability_max'][i]}%</span></div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>📈 Temperature — Next 24 Hours</div>", unsafe_allow_html=True)
    df_h = pd.DataFrame({"Time": [h[11:16] for h in hourly["time"][:24]], "Temperature": hourly["temperature_2m"][:24]})
    fig = px.area(df_h, x="Time", y="Temperature", color_discrete_sequence=["#5B8DEF"])
    fig.update_layout(plot_bgcolor="white", paper_bgcolor="#FFF9E8", height=280, margin=dict(l=10,r=10,t=10,b=10))
    st.plotly_chart(fig, use_container_width=True)

    # ---------- ASK AGENT - FIXED WITH FORM FOR ENTER ----------
    st.markdown("<div class='section-title'>💬 Ask Agent</div>", unsafe_allow_html=True)
    with st.form("ask_form", clear_on_submit=False):
        q = st.text_input("Ask about storm / rain / wind", placeholder="e.g. What is the weather in Dubai?")
        ask_btn = st.form_submit_button("Ask Agent")
    if ask_btn:
        ql = q.lower()
        if q.strip() == "":
            st.warning("Please type a question first.")
        elif "dubai" in ql or "weather in" in ql:
            # If user asks about another city in Ask Agent, also show that city's weather
            # Extract city name after "in"
            city_ask = q.lower().split("in")[-1].strip().replace("?", "").title()
            lat2, lon2, name2, country2 = get_coordinates(city_ask)
            if lat2 is not None:
                data2 = get_weather(lat2, lon2)
                cur2 = data2["current"]
                st.success(f"**Agent:** Weather in {name2}, {country2} is {weather_text(cur2['weather_code'])} - {cur2['temperature_2m']:.0f}°C, Humidity {cur2['relative_humidity_2m']}%, Wind {cur2['wind_speed_10m']} km/h.")
            else:
                st.write(f"**Agent:** In {name}, it is {weather_text(cur['weather_code'])}, {temp_show:.0f}{unit_s}. Storm Score {score}% - {level}. {advice}")
        elif "storm" in ql or "thunder" in ql:
            st.write(f"**Agent:** Storm Score is {score}% - {level}. {advice}")
        elif "rain" in ql:
            st.write(f"**Agent:** Rain chance is {hourly['precipitation_probability'][0]}% now. Precipitation: {cur['precipitation']} mm. Humidity: {cur['relative_humidity_2m']}%.")
        elif "wind" in ql:
            st.write(f"**Agent:** Wind is {cur['wind_speed_10m']} km/h, Gusts {cur['wind_gusts_10m']} km/h.")
        elif "safe" in ql or "travel" in ql:
            st.write(f"**Agent:** {advice}")
        else:
            st.write(f"**Agent:** In {name}, it is {weather_text(cur['weather_code'])}, {temp_show:.0f}{unit_s}. Storm Score {score}% - {level}. {advice}")

    if manual_btn:
        m_score, m_level, m_advice = predict_storm(m_temp, m_humidity, m_wind, m_pressure, m_precip, m_cloud, m_code)
        st.markdown(f"<div class='section-title'>🧪 Manual Prediction Result</div>", unsafe_allow_html=True)
        st.info(f"**{m_level} - {m_score}%** | {m_advice}")
    if predict_btn:
        st.info(f"**Live Storm Prediction:** {level} - {score}% | {advice}")
    st.markdown("<div class='section-title'>📰 News Report</div>", unsafe_allow_html=True)
    if st.button("⬇️ Download Weather Report (PDF)"):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", "B", 16)
        pdf.cell(0, 10, f"LIVE WEATHER PREDICTION - News Report", ln=True, align="C")
        pdf.set_font("Arial", "", 12)
        pdf.cell(0, 10, f"City: {name}, {country} | Date: {datetime.now().strftime('%d %B %Y')}", ln=True)
        pdf.cell(0, 10, f"Temperature: {temp_show:.0f}{unit_s} | Feels: {feels_show:.0f}{unit_s}", ln=True)
        pdf.cell(0, 10, f"Condition: {weather_text(cur['weather_code'])}", ln=True)
        pdf.cell(0, 10, f"Humidity: {cur['relative_humidity_2m']}% | Wind: {cur['wind_speed_10m']} km/h | Gusts: {cur['wind_gusts_10m']} km/h", ln=True)
        pdf.cell(0, 10, f"Pressure: {cur['pressure_msl']} hPa | Cloud: {cur['cloud_cover']}% | UV: {uv_val}", ln=True)
        pdf.cell(0, 10, f"Storm Prediction: {level} - {score}%", ln=True)
        pdf.multi_cell(0, 8, f"Advice: {advice}")
        pdf.ln(3)
        pdf.set_font("Arial", "B", 13)
        pdf.cell(0, 10, "7-Day Forecast:", ln=True)
        pdf.set_font("Arial", "", 11)
        for i in range(7):
            pdf.cell(0, 7, f"{daily['time'][i]}: {weather_text(daily['weather_code'][i])} - Max {daily['temperature_2m_max'][i]}C, Min {daily['temperature_2m_min'][i]}C, Rain {daily['precipitation_sum'][i]}mm", ln=True)
        pdf.output("weather_report.pdf")
        with open("weather_report.pdf", "rb") as f:
            st.download_button("⬇️ Click to Download PDF", f, file_name="weather_report.pdf", mime="application/pdf")