with col_gauge:
        # Visualisasi Penampang Kolom Gambut & Level Air (Water Level Bar)
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            x=["Kolom Gambut"], y=[abs(tmat_sekarang)], base=[tmat_sekarang],
            name="Gambut Tak Jenuh (Kering)", marker_color="#bc6c25",
            text=[f"Kering: {abs(tmat_sekarang)} cm"], textposition="inside"
        ))
        tinggi_air = 100 - abs(tmat_sekarang)
        fig_bar.add_trace(go.Bar(
            x=["Kolom Gambut"], y=[tinggi_air], base=[-100],
            name="Muka Air Tanah (Jenuh Air)", marker_color="#0096c7",
            text=[f"Level Air: {tmat_sekarang} cm"], textposition="inside"
        ))
        fig_bar.add_hline(y=0, line_color="#283618", line_width=3, annotation_text="Permukaan Tanah (0 cm)")
        fig_bar.add_hline(y=-40, line_dash="dash", line_color="#d00000", line_width=2, annotation_text="Batas Kritis (-40 cm)")
        fig_bar.update_layout(
            barmode="stack",
            height=250,
            margin=dict(l=10, r=10, t=30, b=10),
            yaxis=dict(range=[-100, 10], title="Kedalaman (cm)"),
            title=dict(text="Visualisasi Level Air Tanah", font=dict(size=12)),
            showlegend=False,
            template="plotly_white"
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_trend:
        bulan = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
        faktor_p = np.array([1.4, 1.5, 1.3, 1.1, 0.8, 0.5, 0.35, 0.3, 0.45, 0.75, 1.15, 1.35])
        p_bulanan = hujan * faktor_p
        tmat_tanpa = np.maximum(-95, np.minimum(-5, -52 + (p_bulanan - et) * 0.24))
        tmat_dengan = np.maximum(-95, np.minimum(-2, tmat_tanpa + tahanan_sekat))

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=bulan, y=tmat_tanpa, mode='lines+markers', name='Tanpa Sekat (Eksisting)', line=dict(color='#d00000', dash='dash')))
        fig.add_trace(go.Scatter(x=bulan, y=tmat_dengan, mode='lines+markers', fill='tonexty', fillcolor='rgba(45, 106, 79, 0.15)',
                                 name=f'Dengan Sekat {sekat}% (P:{hujan}, ET:{et})', line=dict(color='#2d6a4f', width=3)))
        fig.add_hline(y=-40, line_dash="dot", line_color="#f4a261", annotation_text="Batas Kritis PP 57/2016 (-40 cm)", annotation_position="bottom left")
        fig.update_layout(
            height=250,
            margin=dict(l=10, r=10, t=30, b=10),
            yaxis_title="TMAT (cm)",
            yaxis_range=[-100, 5],
            title=dict(text="Dinamika TMAT Tahunan Berbasis Neraca Air (P - ET)", font=dict(size=12)),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            template="plotly_white"
        )
        st.plotly_chart(fig, use_container_width=True)
