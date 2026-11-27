# app.py - Versión web (Streamlit) de la simulación del campo magnético giratorio
# ------------------------------------------------------------------------------
# Esta app reutiliza TODA la física y el dibujo del estator/ondas que ya estaban
# en simulacion_campo_giratorio.py y ondas_trifasicas.py (no se tocó esa lógica).
# Lo único que cambia es la "ventana": en vez de botones/slider de matplotlib
# (que solo funcionan en una ventana de escritorio), aquí se usan los widgets
# de Streamlit, que sí funcionan en un navegador y se pueden publicar en la red.
#
# Ejecutar en local:   streamlit run app.py
# Desplegar:           ver README.md (GitHub + Streamlit Community Cloud)

import time

import matplotlib.pyplot as plt
import streamlit as st

from simulacion_campo_giratorio import (
    PASO,
    MODOS,
    ETIQUETA_CORTA,
    modo_desde_flags,
    sentido_giro,
    dibujar_estator,
    panel_ondas,
    corrientes,
    crear_tabla,
    resaltar_fila,
)

# ============================ CONFIGURACIÓN DE LA PÁGINA ============================
st.set_page_config(
    page_title="Campo magnético giratorio",
    layout="wide",
)
st.title("Simulación del campo magnético giratorio")
st.caption("PIA Máquinas Eléctricas")

# ============================ ESTADO ============================
if "theta" not in st.session_state:
    st.session_state["theta"] = 0
if "animando" not in st.session_state:
    st.session_state["animando"] = False


def _avanzar():
    st.session_state["theta"] = (st.session_state["theta"] + PASO) % 360


def _reiniciar():
    st.session_state["theta"] = 0


# IMPORTANTE: si veníamos animando, el avance debe hacerse AQUÍ, antes de crear
# el slider (widget con key="theta"). Streamlit no permite escribir en
# st.session_state["theta"] después de que ese widget ya fue instanciado en la
# misma ejecución (eso es lo que causaba el StreamlitWidgetAlreadyInstantiatedError).
if st.session_state["animando"]:
    time.sleep(0.6)
    _avanzar()

# ============================ CONTROLES ============================
with st.sidebar:
    st.header("Controles")

    invertir_estator = st.toggle("Invertir en ESTATOR (B ↔ C)", value=False)
    invertir_lineas = st.toggle("Invertir en LÍNEAS (L2 ↔ L3)", value=False)

    modo = modo_desde_flags(invertir_estator, invertir_lineas)
    giro = "antihorario" if sentido_giro(modo) > 0 else "horario"
    st.info(f"**Modo:** {MODOS[modo]}\n\n**Giro:** {giro}")

    st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        st.button("⏮ Reiniciar", on_click=_reiniciar, use_container_width=True)
    with col_b:
        st.button("Siguiente 30° ▶", on_click=_avanzar, use_container_width=True)

    st.toggle("▶ Animar automáticamente", key="animando")

# El slider es la fuente de verdad de theta (también se mueve con los botones
# de arriba, porque estos escriben directamente en st.session_state["theta"]).
theta = st.slider("θ (ángulo eléctrico, en grados)", 0, 360, step=PASO, key="theta")

# ============================ FIGURAS (se crean UNA sola vez por sesión) ============================
# Recrear las 3 figuras de matplotlib en cada interacción (como hacía la versión
# anterior) es lo que volvía la app lenta: reconstruía toda la onda y toda la
# tabla de 13 renglones en cada paso de theta. Aquí se reutilizan las mismas
# figuras durante toda la sesión y solo se reconstruye lo que de verdad cambió
# (igual que hace la ventana de escritorio: una vez por modo, no una vez por θ).
if "fig_o" not in st.session_state:
    st.session_state["fig_o"], st.session_state["ax_o"] = plt.subplots(figsize=(6, 4.2))
if "fig_e" not in st.session_state:
    st.session_state["fig_e"], st.session_state["ax_e"] = plt.subplots(figsize=(6, 6))
if "fig_t" not in st.session_state:
    st.session_state["fig_t"], st.session_state["ax_t"] = plt.subplots(figsize=(9, 5.2))

fig_o, ax_o = st.session_state["fig_o"], st.session_state["ax_o"]
fig_e, ax_e = st.session_state["fig_e"], st.session_state["ax_e"]
fig_t, ax_t = st.session_state["fig_t"], st.session_state["ax_t"]

cambio_de_modo = st.session_state.get("modo_anterior") != modo
st.session_state["modo_anterior"] = modo

col_ondas, col_estator = st.columns(2)

with col_ondas:
    # La onda (líneas, leyenda, títulos) solo se reconstruye si cambió el modo.
    # En cada θ solo se mueve la barra vertical y los 3 puntos sobre las curvas.
    if cambio_de_modo or "marca" not in st.session_state:
        panel_ondas(ax_o, modo, theta=None)  # construye la gráfica estática
        linea = ax_o.axvline(0, color="black", lw=2.5)
        puntos = [
            ax_o.plot([], [], "o", ms=8, color=c, mec="black", zorder=5)[0]
            for c in ("tab:blue", "tab:red", "tab:green")
        ]
        st.session_state["marca"] = {"linea": linea, "puntos": puntos}

    marca = st.session_state["marca"]
    i = corrientes(theta, modo)
    marca["linea"].set_xdata([theta, theta])
    for punto, f in zip(marca["puntos"], "ABC"):
        punto.set_data([theta], [i[f]])

    st.pyplot(fig_o)

with col_estator:
    # El estator sí se redibuja en cada θ (igual que en la versión de escritorio);
    # internamente ya solo reemplaza los artistas, no recrea la figura entera.
    dibujar_estator(ax_e, theta, modo)
    st.pyplot(fig_e)

st.subheader(f"Tabla de valores – {ETIQUETA_CORTA[modo]}")
if cambio_de_modo or "tabla" not in st.session_state:
    st.session_state["tabla"] = crear_tabla(ax_t, modo)
resaltar_fila(st.session_state["tabla"], theta)
st.pyplot(fig_t)

# ============================ ANIMACIÓN AUTOMÁTICA ============================
# El avance de theta ya se hizo arriba (antes del slider). Aquí solo forzamos
# el siguiente rerun para que el ciclo continúe mientras el toggle siga activo.
if st.session_state["animando"]:
    st.rerun()
