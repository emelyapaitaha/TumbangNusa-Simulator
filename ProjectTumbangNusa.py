import streamlit as st
import folium
from streamlit_folium import st_folium
import requests
import numpy as np
import plotly.graph_objects as go
import json

st.set_page_config(page_title="Tumbang Nusa Hydro-Peat Simulator", page_icon="🌱", layout="wide")

@st.cache_data(ttl=3600)
def get_bmkg_status():
    url = "https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4=62.11.04.2005"
    try:
        r = requests.get(url, timeout=4)
        if r.status_code == 200:
            cuaca = r.json()['data'][0]['cuaca'][0][0]
            suhu = cuaca.get('t', 31)
            desc = cuaca.get('weather_desc', 'Berawan')
            et_est = int(round(115 + (float(suhu) - 27.0) * 6.5))
            return f"🟢 Live API BMKG Pulang Pisau: {desc} ({suhu}°C)", et_est
    except Exception:
        pass
    return "🟡 Simulasi Data Klimatologi BMKG Pulang Pisau (KHDTK Tumbang Nusa)", 135

status_bmkg, et_default = get_bmkg_status()

st.markdown(f"""
<div style="background: linear-gradient(135deg, #1b4332, #2d6a4f); color: white; padding: 18px 24px; border-radius: 12px; margin-bottom: 16px;">
    <h2 style="margin: 0; font-size: 23px;">🌱 TUMBANG NUSA HYDRO-PEAT SIMULATOR</h2>
    <p style="margin: 5px 0 0 0; font-size: 13px; color: #d8f3dc;">Decision Support System Sekat Kaskade, Neraca Air & Pembasahan Gambut | <b>{status_bmkg}</b></p>
</div>
""", unsafe_allow_html=True)

col_kiri, col_kanan = st.columns([1.05, 1.95], gap="large")

with col_kiri:
    st.subheader("🎛️ Kendali Iklim & Intervensi")
    hujan = st.slider("Curah Hujan Bulanan BMKG (P) [mm/bln]", 20, 320, 95, step=5)
    et = st.slider("Laju Evapotranspirasi (ET) [mm/bln]", 80, 200, et_default, step=5)
    neraca_air = hujan - et
    if neraca_air < 0:
        st.caption(f"📉 **Defisit Neraca Air (P - ET): {neraca_air} mm/bln**")
    else:
        st.caption(f"📈 **Surplus Neraca Air (P - ET): +{neraca_air} mm/bln**")

    st.divider()
    sekat = st.slider("Pemasangan Sekat Kaskade Prioritas (%)", 0, 100, 75, step=25)
    mpa = st.slider("Kepatuhan Patroli & Perawatan MPA (%)", 0, 100, 80, step=20)
    jarak = st.slider("Jarak Antar-Sekat Kaskade (meter)", 100, 500, 250, step=50)

    with st.expander("📂 Unggah Layer GeoJSON PRIMS (Opsional)"):
        uploaded_geojson = st.file_uploader("Upload kanal/gambut PRIMS (.geojson)", type=["geojson", "json"])

    st.info("""
    **Panduan Layer Peta (Ikon Kanan Atas Peta):**
    - 🗺️ **Batas Wilayah:** Provinsi, Kab. Pulang Pisau & Kec. Jabiren Raya
    - 🟫 **Sebaran Gambut (KHG):** Zonasi kubah gambut Kahayan–Sebangau
    - 〰️ **Jaringan Kanal Eksisting:** Segmen kanal terbuka & sekat kaskade
    - 🔥 **Titik Panas & Bekas Terbakar:** Klaster karhutla 2018–2026
    """)

with col_kanan:
    st.subheader("📈 Proyeksi Neraca Air, Level TMAT & Peta Spasial")
    faktor_kerapatan = (550 - jarak) / 300.0
    tmat_dasar = -52.0
    pengaruh_iklim = neraca_air * 0.24
    tahanan_sekat = (sekat / 100.0) * 34.0 * faktor_kerapatan * (0.5 + 0.5 * (mpa / 100.0))
    tmat_sekarang = max(-95.0, min(-2.0, round(tmat_dasar + pengaruh_iklim + tahanan_sekat, 1)))
    radius_basah = int(max(180, 240 + (sekat * 6.0 * faktor_kerapatan) + (neraca_air * 1.2)))

    if tmat_sekarang >= -40.0:
        warna_zona = "#2d6a4f"
        st.success(f"✅ **AMAN** — TMAT Terjaga di **{tmat_sekarang} cm** (Memenuhi Baku Mutu PP No. 57/2016: ≥ -40 cm)")
    elif tmat_sekarang >= -55.0:
        warna_zona = "#e9c46a"
        st.warning(f"⚠️ **WASPADA** — TMAT Turun ke **{tmat_sekarang} cm** (Defisit hujan mulai menekan muka air)")
    else:
        warna_zona = "#d00000"
        st.error(f"🚨 **KRITIS** — TMAT Anjlok ke **{tmat_sekarang} cm** (Melampaui Batas Kritis > 40 cm)")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Proyeksi TMAT", f"{tmat_sekarang} cm", "Batas kritis: -40 cm")
    m2.metric("Neraca Air (P - ET)", f"{neraca_air:+} mm", f"P:{hujan} | ET:{et}")
    m3.metric("Radius Pembasahan", f"{radius_basah} m", f"Jarak {jarak} m")

    titik_sekat = [
        (-2.3360, 114.0790, "Sekat Kaskade Hulu 1 (Prioritas Merah)"),
        (-2.3450, 114.0880, "Sekat Kaskade Tengah 2 (Zona Bekas Terbakar)"),
        (-2.3540, 114.0970, "Sekat Kaskade Hilir 3 (Integrasi Patroli MPA)")
    ]
    jumlah_aktif = int(round((sekat / 100.0) * len(titik_sekat)))
    m4.metric("Sekat Aktif", f"{jumlah_aktif} / 3 Titik", f"Patroli MPA {mpa}%")

    m = folium.Map(location=[-2.3450, 114.0880], zoom_start=12, tiles=None)
    folium.TileLayer(
        tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        attr='Esri World Imagery', name='1. Citra Satelit (Esri)', overlay=False
    ).add_to(m)
    folium.TileLayer(
        tiles='OpenStreetMap', name='2. Peta Administrasi (OSM)', overlay=False
    ).add_to(m)
    folium.TileLayer(
        tiles='https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}',
        attr='Esri Boundaries & Places', name='Batas Wilayah (Prov/Kab/Kec)', overlay=True, show=True
    ).add_to(m)

    fg_gambut = folium.FeatureGroup(name="Sebaran Gambut KHG (PRIMS)", show=True)
    folium.Polygon(
        locations=[[-2.315, 114.055], [-2.315, 114.125], [-2.375, 114.125], [-2.375, 114.055]],
        color="#8d5524", weight=2, fill=True, fill_color="#a47148", fill_opacity=0.22,
        tooltip="Kesatuan Hidrologis Gambut (KHG) Kahayan - Sebangau"
    ).add_to(fg_gambut)
    fg_gambut.add_to(m)

    fg_kanal = folium.FeatureGroup(name="Jaringan Kanal Eksisting (PRIMS)", show=True)
    kanal_utama = [(-2.3250, 114.0680), (-2.3360, 114.0790), (-2.3450, 114.0880), (-2.3540, 114.0970), (-2.3650, 114.1080)]
    kanal_sekunder_1 = [(-2.3360, 114.0790), (-2.3280, 114.0920)]
    kanal_sekunder_2 = [(-2.3450, 114.0880), (-2.3560, 114.0760)]
    for k_line, label_k in [(kanal_utama, "Kanal Primer Eks-PLG"), (kanal_sekunder_1, "Kanal Sekunder Utara"), (kanal_sekunder_2, "Kanal Sekunder Selatan")]:
        folium.PolyLine(locations=k_line, color="#00b4d8", weight=4, tooltip=label_k).add_to(fg_kanal)
    fg_kanal.add_to(m)

    fg_hotspot = folium.FeatureGroup(name="Titik Panas & Bekas Terbakar", show=True)
    titik_api = [
        (-2.3410, 114.0840, "Area Bekas Terbakar 2023 & 2025"),
        (-2.3480, 114.0920, "Klaster Hotspot Kemarau Tinggi"),
        (-2.3340, 114.0860, "Titik Rawan Kebakaran Berulang")
    ]
    for h_lat, h_lon, h_desc in titik_api:
        folium.CircleMarker(
            location=[h_lat, h_lon], radius=8, color="#ff5400", fill=True, fill_color="#ff9e00", fill_opacity=0.85,
            tooltip=f"🔥 {h_desc}"
        ).add_to(fg_hotspot)
    fg_hotspot.add_to(m)

    fg_sekat = folium.FeatureGroup(name="Simulasi Sekat Kaskade", show=True)
    for idx, (lat, lon, nama) in enumerate(titik_sekat):
        aktif = idx < jumlah_aktif
        c_zone = warna_zona if aktif else "#d00000"
        r_zone = radius_basah if aktif else 200
        folium.Circle(
            location=[lat, lon], radius=r_zone, color=c_zone,
            fill=True, fill_color=c_zone, fill_opacity=0.35,
            tooltip=f"{nama} | TMAT: {tmat_sekarang if aktif else -74.0} cm"
        ).add_to(fg_sekat)
        folium.Marker(
            location=[lat, lon],
            popup=f"<b>{nama}</b><br>Status: {'Aktif' if aktif else 'Terbuka'}<br>TMAT: {tmat_sekarang if aktif else -74.0} cm",
            icon=folium.Icon(color="blue" if aktif else "red", icon="tint", prefix="fa")
        ).add_to(fg_sekat)
    fg_sekat.add_to(m)

    if uploaded_geojson is not None:
        geojson_data = json.load(uploaded_geojson)
        folium.GeoJson(geojson_data, name="Data PRIMS Unggahan").add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)
    st_folium(m, width=740, height=320)

    col_gauge, col_trend = st.columns([1, 2.2])

    with col_gauge:
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            x=["Kolom Gambut"], y=[abs(tmat_sekarang)], base=[tmat_sekarang],
            name="Gambut Kering", marker_color="#bc6c25",
            text=[f"Kering: {abs(tmat_sekarang)} cm"], textposition="inside"
        ))
        tinggi_air = 100 - abs(tmat_sekarang)
        fig_bar.add_trace(go.Bar(
            x=["Kolom Gambut"], y=[tinggi_air], base=[-100],
            name="Muka Air Tanah", marker_color="#0096c7",
            text=[f"Level Air: {tmat_sekarang} cm"], textposition="inside"
        ))
        fig_bar.add_hline(y=0, line_color="#283618", line_width=3, annotation_text="Permukaan (0 cm)")
        fig_bar.add_hline(y=-40, line_dash="dash", line_color="#d00000", line_width=2, annotation_text="Batas Kritis (-40 cm)")
        fig_bar.update_layout(
            barmode="stack", height=250, margin=dict(l=10, r=10, t=30, b=10),
            yaxis=dict(range=[-100, 10], title="Kedalaman (cm)"),
            title=dict(text="Level Air Tanah", font=dict(size=12)),
            showlegend=False, template="plotly_white"
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_trend:
        bulan = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
        faktor_p = np.array([1.4, 1.5, 1.3, 1.1, 0.8, 0.5, 0.35, 0.3, 0.45, 0.75, 1.15, 1.35])
        p_bulanan = hujan * faktor_p
        tmat_tanpa = np.maximum(-95, np.minimum(-5, -52 + (p_bulanan - et) * 0.24))
        tmat_dengan = np.maximum(-95, np.minimum(-2, tmat_tanpa + tahanan_sekat))

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=bulan, y=tmat_tanpa, mode='lines+markers', name='Tanpa Sekat', line=dict(color='#d00000', dash='dash')))
        fig.add_trace(go.Scatter(x=bulan, y=tmat_dengan, mode='lines+markers', fill='tonexty', fillcolor='rgba(45, 106, 79, 0.15)',
                                 name=f'Sekat {sekat}% (P:{hujan}, ET:{et})', line=dict(color='#2d6a4f', width=3)))
        fig.add_hline(y=-40, line_dash="dot", line_color="#f4a261", annotation_text="Batas Kritis (-40 cm)", annotation_position="bottom left")
        fig.update_layout(
            height=250, margin=dict(l=10, r=10, t=30, b=10),
            yaxis_title="TMAT (cm)", yaxis_range=[-100, 5],
            title=dict(text="Dinamika TMAT Tahunan (P - ET)", font=dict(size=12)),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            template="plotly_white"
        )
        st.plotly_chart(fig, use_container_width=True)
