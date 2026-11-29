"""
Calculadora Web de Potencia Disponible (Teórica) y Potencia Útil (Real)
de un Aerogenerador.

Ejecución en red local:
    streamlit run app_web.py --server.address 0.0.0.0 --server.port 8501

Curso: Energías Renovables
"""

import altair as alt
import pandas as pd
import streamlit as st

from calculo_aerogenerador import (
    LIMITE_BETZ,
    calcular_densidad_aire,
    calcular_potencia_aerogenerador,
    generar_curva_potencia,
)

# Configuración general de la página web
st.set_page_config(
    page_title="Calculadora Eólica | Energías Renovables",
    page_icon="🌬️",
    layout="wide",
)

st.title("🌬️ Calculadora de Potencia de un Aerogenerador")
st.markdown(
    "Herramienta virtual interactiva para calcular la **Potencia Disponible (Teórica)**, "
    "el **Límite de Betz** y la **Potencia Útil (Real)** de un aerogenerador."
)

# --- Panel lateral de parámetros de entrada ---
with st.sidebar:
    st.header("Parámetros de entrada")

    diametro = st.slider(
        "Diámetro del rotor D (m)",
        min_value=2.0,
        max_value=160.0,
        value=80.0,
        step=1.0,
        help="Diámetro de barrido de las palas del aerogenerador.",
    )
    velocidad = st.slider(
        "Velocidad del viento v (m/s)",
        min_value=0.0,
        max_value=25.0,
        value=10.0,
        step=0.5,
    )

    st.subheader("Condiciones del aire")
    modo_densidad = st.radio(
        "Definir densidad del aire (ρ)",
        ["Valor estándar / manual", "Estimar por altitud y temperatura"],
    )
    if modo_densidad == "Valor estándar / manual":
        densidad = st.number_input(
            "Densidad del aire ρ (kg/m³)",
            min_value=0.50,
            max_value=1.60,
            value=1.225,
            step=0.005,
            format="%.3f",
        )
    else:
        altitud = st.slider("Altitud (m s.n.m.)", 0, 4500, 0, 100)
        temperatura = st.slider("Temperatura ambiente (°C)", -10, 45, 15, 1)
        densidad = calcular_densidad_aire(altitud, temperatura)
        st.info(f"Densidad estimada: **{densidad:.3f} kg/m³**")

    st.subheader("Eficiencias del sistema")
    cp = st.slider(
        "Coeficiente de potencia Cp",
        min_value=0.10,
        max_value=0.59,
        value=0.42,
        step=0.01,
        help=f"Máximo teórico según Betz: {LIMITE_BETZ:.4f} (59.26 %).",
    )
    eta_m = st.slider("Eficiencia mecánica (ηm)", 0.50, 1.00, 0.94, 0.01)
    eta_g = st.slider("Eficiencia del generador (ηg)", 0.50, 1.00, 0.95, 0.01)

# --- Cálculo principal ---
res = calcular_potencia_aerogenerador(
    diametro_m=diametro,
    velocidad_viento_ms=velocidad,
    densidad_aire=densidad,
    cp=cp,
    eta_mecanica=eta_m,
    eta_generador=eta_g,
)

# --- Indicadores principales (KPIs) ---
st.subheader("Resultados del cálculo")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Potencia Disponible (Teórica)", f"{res.potencia_disponible_kw:,.2f} kW")
col2.metric("Límite de Betz (59.26 %)", f"{res.potencia_betz_kw:,.2f} kW")
col3.metric("Potencia Útil (Real)", f"{res.potencia_util_kw:,.2f} kW")
col4.metric("Eficiencia Global (η)", f"{res.eficiencia_global * 100:.2f} %")

st.caption(
    f"Área de barrido del rotor: **{res.area_barrido_m2:,.2f} m²** (Radio R = {diametro/2:.1f} m) | "
    f"Pérdidas totales: **{res.perdidas_totales_w / 1000:,.2f} kW** | "
    f"Energía estimada en 24 h a viento constante: **{res.potencia_util_kw * 24:,.1f} kWh/día**"
)

# --- Gráfica interactiva de curva de potencia ---
st.subheader("Curva de Potencia vs. Velocidad del Viento")
v_max_grafico = max(15.0, velocidad + 3.0)
datos_curva = generar_curva_potencia(
    diametro_m=diametro,
    densidad_aire=densidad,
    cp=cp,
    eta_mecanica=eta_m,
    eta_generador=eta_g,
    v_min=0.0,
    v_max=v_max_grafico,
    paso=0.5,
)
df_curva = pd.DataFrame(datos_curva)
df_largo = df_curva.melt(
    id_vars=["Velocidad (m/s)"],
    var_name="Tipo de Potencia",
    value_name="Potencia (kW)",
)

curvas = (
    alt.Chart(df_largo)
    .mark_line(strokeWidth=3)
    .encode(
        x=alt.X("Velocidad (m/s):Q", title="Velocidad del viento v (m/s)"),
        y=alt.Y("Potencia (kW):Q", title="Potencia (kW)"),
        color=alt.Color(
            "Tipo de Potencia:N",
            scale=alt.Scale(
                domain=[
                    "Potencia Disponible (kW)",
                    "Límite de Betz (kW)",
                    "Potencia Útil (kW)",
                ],
                range=["#1F4E79", "#E67E22", "#1E8449"],
            ),
        ),
        tooltip=["Velocidad (m/s)", "Tipo de Potencia", "Potencia (kW)"],
    )
    .properties(height=380)
)

linea_actual = (
    alt.Chart(pd.DataFrame({"v": [velocidad]}))
    .mark_rule(color="#C0392B", strokeDash=[6, 4], strokeWidth=2)
    .encode(x="v:Q")
)

st.altair_chart(curvas + linea_actual, width="stretch")

# --- Interpretación automática y tabla descargable ---
col_interp, col_tabla = st.columns([1, 1])

with col_interp:
    st.subheader("Interpretación rápida")
    p_mas_20 = calcular_potencia_aerogenerador(
        diametro, velocidad * 1.2, densidad, cp, eta_m, eta_g
    ).potencia_util_kw
    st.markdown(
        f"""
        - **Aprovechamiento real:** De los **{res.potencia_disponible_kw:,.2f} kW** disponibles en el viento,
          el aerogenerador entrega **{res.potencia_util_kw:,.2f} kW** útiles (**{res.eficiencia_global*100:.2f} %**).
        - **Restricción física (Betz):** Ninguna turbina puede extraer más de **{res.potencia_betz_kw:,.2f} kW**
          (59.26 %) de esta corriente de aire.
        - **Sensibilidad cúbica ($v^3$):** Si la velocidad del viento aumenta un **20 %**
          (de {velocidad:.1f} a {velocidad*1.2:.1f} m/s), la potencia útil sube en un **72.8 %**,
          alcanzando **{p_mas_20:,.2f} kW**.
        """
    )

with col_tabla:
    st.subheader("Tabla de valores")
    st.dataframe(df_curva[df_curva["Velocidad (m/s)"] % 1 == 0], width="stretch", height=220)
    csv_bytes = df_curva.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Descargar tabla en CSV",
        data=csv_bytes,
        file_name="curva_potencia_aerogenerador.csv",
        mime="text/csv",
    )
