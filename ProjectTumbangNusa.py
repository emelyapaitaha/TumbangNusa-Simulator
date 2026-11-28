import streamlit as st
import folium
from streamlit_folium import st_folium
import requests
import numpy as np
import plotly.graph_objects as go

st.set_page_config(page_title="Tumbang Nusa Hydro-Peat Simulator", page_icon="🌱", layout="wide")

# 1. KONEKSI LIVE API BMKG (Desa Tumbang Nusa, Kec. Jabiren Raya, Pulang Pisau)
@st.cache_data(ttl=3600)
def get_bmkg_status():
    url = "https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4=62.11.04.2005"
    try:
        r = requests.get(url, timeout=4)
        if r.status_code == 200:
            cuaca = r.json()['data'][0]['cuaca'][0][0]
            return f"🟢 Live API BMKG Pulang Pisau: {cuaca.get('weather_desc', 'Berawan')} ({cuaca.get('t', 31)}°C)"
    except Exception:
        pass
    return "🟡 Simulasi Data Klimatologi BMKG Pulang Pisau (KHDTK Tumbang Nusa)"

status_bmkg = get_bmkg_status()

# HEADER
st.markdown(f"""
<div style="background: linear-gradient(135deg, #1b4332, #2d6a4f); color: white; padding: 20px 26px; border-radius: 12px; margin-bottom: 18px;">
    <h2 style="margin: 0; font-size: 24px;">🌱 TUMBANG NUSA HYDRO-PEAT SIMULATOR</h2>
    <p style="margin: 6px 0 0 0; font-size: 14px; color: #d8f3dc;">Prototype Sistem Pendukung Keputusan Prioritas Sekat Kaskade & Pembasahan Gambut | <b>{status_bmkg}</b></p>
</div>
""", unsafe_allow_html=True)

# TATA LETAK 2 KOLOM
col_kiri, col_kanan = st.columns([1.05, 1.95], gap="large")

with col_kiri:
    st.subheader("🎛️ Kendali Skenario Restorasi")
    st.caption("Geser indikator untuk melihat proyeksi tinggi muka air tanah (TMAT) & efektivitas pembasahan gambut:")
    
    sekat = st.slider("Pemasangan Sekat Kaskade Prioritas (%)", 0, 100, 75, step=25)
    skenario_hujan = st.selectbox(
        "Skenario Curah Hujan BMKG",
        options=[("Kemarau Ekstrem / El Niño (45 mm/bln)", 45),
                 ("Kemarau Normal BMKG (85 mm/bln)", 85),
                 ("Peralihan / Pancaroba (160 mm/bln)", 160),
                 ("Musim Hujan / La Niña (240 mm/bln)", 240)],
        index=1, format_func=lambda x: x[0]
    )
    hujan = skenario_hujan[1]
    mpa = st.slider("Kepatuhan Patroli & Perawatan MPA (%)", 0, 100, 80, step=20)
    jarak = st.slider("Jarak Antar-Sekat Kaskade (meter)", 100, 500, 250, step=50)

    st.info("""
    **Legenda Peta Simulasi:**
    - 🔴 **Zona Merah:** Kanal kering / TMAT kritis (< -40 cm)
    - 🟡 **Zona Kuning:** Transisi pembasahan bertahap
    - 🟢 **Zona Hijau:** Gambut terbasahi aman (≥ -40 cm)
    - 📍 **Pin Biru:** Kandidat sekat kaskade prioritas
    """)

with col_kanan:
    st.subheader("📈 Proyeksi Dampak & Peta Spasial (Real-Time)")
    
    # Kalkulasi Hidrologi Gambut
    faktor_kerapatan = (550 - jarak) / 300.0
    tmat_awal = -78.0
    kenaikan = ((sekat / 100.0) * 30.0 * faktor_kerapatan * (0.5 + 0.5 * (mpa / 100.0))) + ((hujan / 240.0) * 25.0)
    tmat_sekarang = min(-5.0, round(tmat_awal + kenaikan, 1))
    radius_basah = int(250 + (sekat * 6.5 * faktor_kerapatan) + (hujan * 1.4))

    if tmat_sekarang >= -40.0:
        warna_zona = "#2d6a4f"
        st.success(f"✅ **AMAN** — TMAT Naik ke **{tmat_sekarang} cm** (Memenuhi Baku Mutu PP No. 57/2016: > -40 cm)")
    elif tmat_sekarang >= -55.0:
        warna_zona = "#e9c46a"
        st.warning(f"⚠️ **WASPADA** — TMAT di **{tmat_sekarang} cm** (Perlu Penambahan Sekat Kaskade)")
    else:
        warna_zona = "#d00000"
        st.error(f"🚨 **KRITIS** — TMAT Turun ke **{tmat_sekarang} cm** (Risiko Tinggi Kebakaran)")

    # Kartu Metrik
    m1, m2, m3 = st.columns(3)
    m1.metric("Proyeksi TMAT", f"{tmat_sekarang} cm", f"+{round(tmat_sekarang - tmat_awal, 1)} cm dari kemarau")
    m2.metric("Radius Pembasahan", f"{radius_basah} m", f"Jarak sekat {jarak} m")
    
    titik_sekat = [
        (-2.3380, 114.0810, "Sekat Kaskade Hulu 1 (Prioritas Merah)"),
        (-2.3450, 114.0880, "Sekat Kaskade Tengah 2 (Zona Bekas Terbakar)"),
        (-2.3520, 114.0950, "Sekat Kaskade Hilir 3 (Integrasi Patroli MPA)")
    ]
    jumlah_aktif = int(round((sekat / 100.0) * len(titik_sekat)))
    m3.metric("Sekat Kaskade Aktif", f"{jumlah_aktif} / 3 Titik", f"Patroli MPA {mpa}%")

    # Peta Satelit Interaktif KHDTK Tumbang Nusa
    m = folium.Map(location=[-2.3450, 114.0880], zoom_start=13, tiles=None)
    folium.TileLayer(
        tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        attr='Esri World Imagery (Satellite)', name='Citra Satelit'
    ).add_to(m)

    folium.PolyLine(
        locations=[(-2.3320, 114.0750), (-2.3380, 114.0810), (-2.3450, 114.0880), (-2.3520, 114.0950), (-2.3580, 114.1010)],
        color="#00b4d8", weight=4, tooltip="Jaringan Kanal Eks-PLG KHDTK Tumbang Nusa"
    ).add_to(m)

    for idx, (lat, lon, nama) in enumerate(titik_sekat):
        aktif = idx < jumlah_aktif
        c_zone = warna_zona if aktif else "#d00000"
        r_zone = radius_basah if aktif else 220
        folium.Circle(
            location=[lat, lon], radius=r_zone, color=c_zone,
            fill=True, fill_color=c_zone, fill_opacity=0.35,
            tooltip=f"{nama} | Estimasi TMAT: {tmat_sekarang if aktif else -72.0} cm"
        ).add_to(m)
        folium.Marker(
            location=[lat, lon],
            popup=f"<b>{nama}</b><br>TMAT: {tmat_sekarang if aktif else -72.0} cm",
            icon=folium.Icon(color="blue" if aktif else "red", icon="tint", prefix="fa")
        ).add_to(m)

    st_folium(m, width=720, height=300)

    # Grafik Dinamika TMAT Tahunan
    bulan = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
    musim_curve = np.array([14, 16, 11, 6, -2, -12, -20, -24, -16, -6, 7, 13])
    tanpa_sekat = -58 + musim_curve + (hujan - 85) * 0.09
    dengan_sekat = np.minimum(-3, tanpa_sekat + ((sekat / 100.0) * 30.0 * faktor_kerapatan * (0.5 + 0.5 * (mpa / 100.0))))

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=bulan, y=tanpa_sekat, mode='lines+markers', name='Eksisting (Tanpa Sekat)', line=dict(color='#d00000', dash='dash')))
    fig.add_trace(go.Scatter(x=bulan, y=dengan_sekat, mode='lines+markers', name=f'Skenario Sekat {sekat}% (Jarak {jarak}m)', line=dict(color='#2d6a4f', width=3)))
    fig.add_hline(y=-40, line_dash="dot", line_color="#f4a261", annotation_text="Batas Kritis PP 57/2016 (-40 cm)", annotation_position="bottom left")
    fig.update_layout(height=230, margin=dict(l=20, r=20, t=25, b=20), yaxis_title="TMAT (cm)", yaxis_range=[-95, 5], template="plotly_white")
    st.plotly_chart(fig, use_container_width=True)