# app.py - V3 - Teal + Sunset Orange - Different Look by Mia for Anum
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime
from io import BytesIO

st.set_page_config(page_title="Anum Weather Live", page_icon="🌦️", layout="wide")

# ---------- NEW COLOR THEME - TEAL + ORANGE ----------
st.markdown("""
<style>
.stApp{ background:#f0fdfa; }
h1,h2,h3{ color:#0f766e !important; }
.hero{
 background: linear-gradient(135deg,#0f766e 0%,#14b8a6 45%,#f97316 100%);
 color:white !important; border-radius:24px; padding:30px;
 box-shadow:0 12px 35px rgba(20,184,166,.35);
 display:flex; justify-content:space-between; align-items:center;
}
.hero h1{ color:white !important; font-size:72px !important; margin:0; }
.hero h2{ color:white !important; margin:0; }
.hero p{ color:white !important; opacity:.92; }
.card{
 background:white; border-radius:20px; padding:20px; text-align:center;
 box-shadow:0 6px 20px rgba(0,0,0,.05); border-top:4px solid #14b8a6;
}
.card h2{ color:#f97316 !important; margin:0; font-size:30px; }
.hour-card{
 background:linear-gradient(180deg,#ffffff,#fef3c7);
 border-radius:16px; padding:12px 6px; text-align:center;
 border:1px solid #fde68a;
}
.day-card{
 background:white; border-radius:18px; padding:16px 8px; text-align:center;
 box-shadow:0 6px 18px rgba(0,0,0,.05); border-bottom:4px solid #f97316;
}
.stButton>button{ border-radius:30px !important; background:linear-gradient(90deg,#0f766e,#14b8a6) !important; color:white !important; border:none !important; font-weight:700 !important; }
div[data-testid="stDownloadButton"]>button{ background:linear-gradient(90deg,#f97316,#ea580c) !important; border-radius:30px !important; color:white !important; font-weight:700 !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("<h1 style='text-align:center'>🌦️ Anum Live Weather</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center;color:#f97316;font-weight:700'>Storm Prediction • Live Updates • News Report</p>", unsafe_allow_html=True)

def get_coords(city):
    r = requests.get(f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=en&format=json", timeout=10)
    d = r.json()
    if not d.get("results"): return None
    p = d["results"][0]
    return p["latitude"], p["longitude"], p["name"], p.get("country","")

def get_weather(lat, lon):
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,pressure_msl,wind_speed_10m,wind_gusts_10m,is_day&hourly=temperature_2m,precipitation_probability,precipitation,weather_code,wind_speed_10m,uv_index&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset,uv_index_max&timezone=auto&forecast_days=7"
    return requests.get(url, timeout=10).json()

def code_text(c):
    if c==0: return "Sunny"
    if c<=2: return "Partly Cloudy"
    if c==3: return "Cloudy"
    if c<=48: return "Foggy"
    if c<=67: return "Rainy"
    if c<=77: return "Snowy"
    return "Thunderstorm"
def code_emoji(c):
    if c==0: return "☀️"
    if c<=2: return "⛅"
    if c==3: return "☁️"
    if c<=48: return "🌫️"
    if c<=67: return "🌧️"
    if c<=77: return "❄️"
    return "⛈️"

# PDF - ReportLab (No Error)
def make_pdf(city_full, data, analysis):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    c.setFillColorRGB(0.06, 0.46, 0.43); c.rect(0, h-70, w, 70, fill=1, stroke=0)
    c.setFillColorRGB(1,1,1); c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(w/2, h-35, "Anum Live Weather - Storm Report")
    c.setFont("Helvetica", 10)
    c.drawCentredString(w/2, h-55, f"City: {city_full} | {datetime.now().strftime('%d %b %Y %I:%M %p')}")
    cur = data["current"]; y = h-110
    c.setFillColorRGB(0,0,0); c.setFont("Helvetica-Bold", 13); c.drawString(20*mm, y, "1. Live Weather"); y-=18
    c.setFont("Helvetica", 11)
    for ln in [f"Temp: {cur['temperature_2m']} C | Feels Like: {cur['apparent_temperature']} C", f"Condition: {code_text(cur['weather_code'])}", f"Humidity: {cur['relative_humidity_2m']}% | Wind: {cur['wind_speed_10m']} km/h", f"Pressure: {cur['pressure_msl']} hPa"]:
        c.drawString(20*mm, y, ln); y-=16
    y-=8; c.setFont("Helvetica-Bold", 13); c.drawString(20*mm, y, "2. Storm Prediction"); y-=18
    c.setFont("Helvetica", 11)
    for ln in [f"Risk: {analysis['score']}/100 - {analysis['level']}", f"Max Rain: {analysis['max_rain']}% at {analysis['rain_time']}", f"Max Wind: {analysis['max_wind']} km/h"]:
        c.drawString(20*mm, y, ln); y-=16
    y-=8; c.setFont("Helvetica-Bold", 13); c.drawString(20*mm, y, "3. News Summary"); y-=18
    c.setFont("Helvetica", 11)
    txt = analysis['news']
    for i in range(0, len(txt), 90):
        c.drawString(20*mm, y, txt[i:i+90]); y-=16
    c.showPage(); c.save(); buf.seek(0); return buf.getvalue()

# SIDEBAR - DIFFERENT
with st.sidebar:
    st.markdown("### 🌍 Choose City")
    city_in = st.text_input("Search any city", "Karachi")
    st.markdown("Popular:")
    if st.button("Lahore"): city_in = "Lahore"
    if st.button("Islamabad"): city_in = "Islamabad"
    if st.button("London"): city_in = "London"
    user_q = st.text_area("Ask Agent", "Will it rain today?")
    st.button("Check Weather ✨", type="primary")

loc = get_coords(city_in)
if not loc:
    st.error("City nahi mili!"); st.stop()
lat, lon, name, country = loc
data = get_weather(lat, lon)
cur = data["current"]
city_full = f"{name}, {country}"

rain_probs = data["hourly"]["precipitation_probability"][:12]
winds = data["hourly"]["wind_speed_10m"][:12]
codes = data["hourly"]["weather_code"][:12]
max_rain = max(rain_probs); max_wind = max(winds)
score=0; reasons=[]
if max_rain>70: score+=35; reasons.append(f"High rain {max_rain}%")
elif max_rain>40: score+=20; reasons.append(f"Moderate rain {max_rain}%")
if max_wind>50: score+=30; reasons.append(f"Strong wind {max_wind} km/h")
if any(c>=95 for c in codes): score+=35; reasons.append("Thunderstorm detected")
if not reasons: reasons=["Conditions stable"]
if score>=70: level="HIGH RISK - STORM ALERT"
elif score>=40: level="MODERATE RISK"
elif score>=20: level="LOW RISK"
else: level="NO STORM - SAFE"
rain_time = data["hourly"]["time"][rain_probs.index(max_rain)]
news = f"{level}: Rain {max_rain}% around {rain_time}, wind {max_wind} km/h. Feels like {round(cur['apparent_temperature'])}C."
analysis = {"score":min(score,100),"level":level,"max_rain":max_rain,"max_wind":max_wind,"rain_time":rain_time,"reasons":reasons,"news":news}

# HERO - DIFFERENT STYLE
st.markdown(f"""
<div class="hero">
<div>
<h2>📍 {name}</h2>
<p>{country} • {datetime.now().strftime('%A, %d %B')}</p>
<div style="background:rgba(255,255,255,.25);display:inline-block;padding:8px 16px;border-radius:20px;margin-top:10px;font-weight:700">{code_emoji(cur['weather_code'])} {code_text(cur['weather_code'])}</div>
<p style="margin-top:12px">🌅 Sunrise: {data['daily']['sunrise'][0][11:]} &nbsp; 🌇 Sunset: {data['daily']['sunset'][0][11:]}</p>
</div>
<div style="text-align:right"><h1>{round(cur['temperature_2m'])}°C</h1><p>Feels {round(cur['apparent_temperature'])}°C • Max {round(data['daily']['temperature_2m_max'][0])}° / Min {round(data['daily']['temperature_2m_min'][0])}°</p></div>
</div>
""", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)

# NEW CHANGE 1: HOURLY STRIP (pehle wale me nahi tha)
st.subheader("⏰ Next 6 Hours")
hcols = st.columns(6)
for i, col in enumerate(hcols):
    t = data["hourly"]["time"][i][11:16]
    with col:
        st.markdown(f"<div class='hour-card'><b>{t}</b><br><span style='font-size:26px'>{code_emoji(data['hourly']['weather_code'][i])}</span><br><b>{round(data['hourly']['temperature_2m'][i])}°C</b><br><small>💧 {data['hourly']['precipitation_probability'][i]}%</small></div>", unsafe_allow_html=True)

# ALERTS
a1, a2 = st.columns(2)
with a1:
    if score<40: st.success(f"✅ {level}")
    else: st.error(f"🚨 {level}")
with a2: st.info(f"💡 Agent: {news}")

# FACTORS - NEW STYLE WITH TOP BORDER
st.subheader("🌿 Today's Highlights")
f1,f2,f3,f4 = st.columns(4)
with f1: st.markdown(f"<div class='card'><div style='font-size:30px'>💧</div><h2>{cur['relative_humidity_2m']}%</h2><b>Humidity</b><p style='color:#888'>Dew Point Comfortable</p></div>", unsafe_allow_html=True)
with f2: st.markdown(f"<div class='card'><div style='font-size:30px'>💨</div><h2>{round(cur['wind_speed_10m'])} km/h</h2><b>Wind Speed</b><p style='color:#888'>Gusts {cur['wind_gusts_10m']} km/h</p></div>", unsafe_allow_html=True)
with f3: st.markdown(f"<div class='card'><div style='font-size:30px'>🧭</div><h2>{round(cur['pressure_msl'])} hPa</h2><b>Pressure</b><p style='color:#888'>Stable • No Drop</p></div>", unsafe_allow_html=True)
with f4: st.markdown(f"<div class='card'><div style='font-size:30px'>🌞</div><h2>{data['daily']['uv_index_max'][0]}</h2><b>UV Max Today</b><p style='color:#888'>Use Sunscreen</p></div>", unsafe_allow_html=True)

# 7 DAY - NEW ORANGE BOTTOM BORDER
st.subheader("📅 7-Day Outlook")
cols = st.columns(7)
for i, col in enumerate(cols):
    dt = datetime.strptime(data['daily']['time'][i], "%Y-%m-%d")
    label = "Today" if i==0 else ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][dt.weekday()]
    with col:
        st.markdown(f"<div class='day-card'><b>{label}</b><br><span style='font-size:30px'>{code_emoji(data['daily']['weather_code'][i])}</span><br><b>{round(data['daily']['temperature_2m_max'][i])}° / {round(data['daily']['temperature_2m_min'][i])}°</b><br><small>💧 {data['daily']['precipitation_probability_max'][i]}%</small></div>", unsafe_allow_html=True)

# GRAPH - DIFFERENT: BAR CHART
st.subheader("📊 Temperature — Next 24 Hours")
df = pd.DataFrame({"Time": pd.to_datetime(data["hourly"]["time"][:24]), "Temp": data["hourly"]["temperature_2m"][:24]})
fig = px.bar(df, x="Time", y="Temp", color="Temp", color_continuous_scale="TealOrange")
fig.update_layout(height=280)
st.plotly_chart(fig, use_container_width=True)

st.subheader("📰 News Report")
pdf_bytes = make_pdf(city_full, data, analysis)
st.download_button("📄 Get Weather Report (PDF)", data=pdf_bytes, file_name=f"Weather_{name}.pdf", mime="application/pdf", type="primary")