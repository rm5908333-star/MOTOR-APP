# PIA Máquinas Eléctricas - Simulación del campo magnético giratorio
# ------------------------------------------------------------------
# Genera en la carpeta "salida/":
#   tabla_valores.csv                 -> punto 2 (13 instantes: iA, iB, iC, ángulo y magnitud de B_neto)
#   cuadros/<modo>_<θ>.png            -> ondas + estator en cada instante (los cuadros del GIF)
#   estator/<modo>_<θ>.png            -> los 13 diagramas del estator solos (punto 3, para el PDF)
#   13_diagramas_<modo>.png           -> los 13 diagramas en una sola lámina
#   animacion_campo_giratorio.gif     -> puntos 4 y 5: giro normal ABC + las dos inversiones
#
# Uso:
#   python simulacion_campo_giratorio.py             abre la SIMULACIÓN INTERACTIVA: ondas, estator, tabla de los 13
#                                                    instantes, botones para invertir el giro, animar/pausa, paso de 30°
#   python simulacion_campo_giratorio.py --generar   solo genera los archivos de salida, sin abrir ventana
#
# Requiere: numpy, matplotlib (Pillow viene con matplotlib) y ondas_trifasicas.py en la misma carpeta.

import os
import sys
import csv
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from PIL import Image

from ondas_trifasicas import graficar_ondas

# ============================ CONFIGURACIÓN ============================
PASO = 30                 # grados eléctricos entre instantes (13 instantes de 0° a 360°)
RETRASO_ROTOR = 0         # grados que el rotor va detrás del campo (0 = alineado con B_neto, como pidió el equipo)
DURACION_CUADRO_MS = 600  # tiempo de cada cuadro del GIF
CARPETA = "salida"

# Opciones de la ventana interactiva
ANIMAR_CADA_30 = True     # True: la animación salta por los 13 instantes (0°, 30°, 60°...). False: giro suave
GRADOS_POR_TICK = 4       # giro suave: cuántos grados avanza θ en cada paso (más = más rápido)
INTERVALO_MS = 30         # giro suave: milisegundos entre pasos (menos = más rápido)
VALORES_EN_RANURAS = False  # True: muestra el valor de la corriente (+0.87, -0.50...) junto a cada ranura
RECUADRO_DATOS = False      # True: muestra el recuadro con θ, corrientes, |B_neto| y ∠B_neto debajo del estator
TAMANO_VENTANA = (13.0, 7.4)  # (ancho, alto) en pulgadas ≈ ×100 píxeles. Si no cabe en tu pantalla, baja los dos

# Modos de operación. Cada modo = (¿B y C cambiadas de ranura en el estator?, ¿L2 y L3 intercambiadas?)
# Con tres fases solo existen dos secuencias (ABC y ACB); lo que cambia es CÓMO se llega a ACB.
FLAGS = {
    "ABC":         (False, False),
    "ACB_estator": (True,  False),
    "ACB_lineas":  (False, True),
    "ABC_doble":   (True,  True),    # las dos inversiones juntas se cancelan: vuelve a girar normal
}
MODOS = {
    "ABC":         "Secuencia ABC – giro normal",
    "ACB_estator": "Secuencia ACB – inversión por terminales del ESTATOR (bobinas B y C cambiadas de ranura)",
    "ACB_lineas":  "Secuencia ACB – inversión por líneas de ALIMENTACIÓN (L2 ↔ L3)",
    "ABC_doble":   "Secuencia ABC – doble inversión (estator Y líneas): se cancelan y el giro vuelve a ser normal",
}
MODOS_GIF = ["ABC", "ACB_estator", "ACB_lineas"]      # lo que pide el entregable
ETIQUETA_CORTA = {"ABC": "ABC (giro normal)",
                  "ACB_estator": "ACB – cambio en estator (B↔C)",
                  "ACB_lineas": "ACB – cambio en líneas (L2↔L3)",
                  "ABC_doble": "ABC – doble inversión"}
TITULO_ONDAS = {
    "ABC":         "Corrientes por bobina – L1→A, L2→B, L3→C (secuencia ABC) – θ = {theta:.0f}°",
    "ACB_estator": "Corrientes por bobina – L1→A, L2→B, L3→C (las líneas NO cambian) – θ = {theta:.0f}°",
    "ACB_lineas":  "Corrientes por bobina – L1→A, L3→B, L2→C (L2 ↔ L3 → secuencia ACB) – θ = {theta:.0f}°",
    "ABC_doble":   "Corrientes por bobina – L1→A, L3→B, L2→C (L2 ↔ L3) – θ = {theta:.0f}°",
}


def modo_desde_flags(estator, lineas):
    for m, f in FLAGS.items():
        if f == (estator, lineas):
            return m

# Posición angular (°) de cada ranura, medida desde +x en sentido antihorario (igual que la figura de referencia)
RANURAS_BASE = {"A": 90, "C'": 30, "B": -30, "A'": -90, "C": 210, "B'": 150}
COLOR = {"A": "tab:blue", "B": "tab:red", "C": "tab:green"}
R_ESTATOR = 1.3
R_ROTOR = 0.5
ESCALA = 0.75             # longitud de flecha por cada 1 p.u.


# ============================ FÍSICA ============================
def corrientes(theta, modo):
    """Corriente (p.u.) que circula por cada bobina física A, B, C en el instante theta (°)."""
    r = np.radians(theta)
    iA = np.sin(r)
    iB = np.sin(r - np.radians(120))
    iC = np.sin(r - np.radians(240))
    if FLAGS[modo][1]:
        iB, iC = iC, iB   # L2 ↔ L3: la bobina B recibe la corriente de la línea 3 y la C la de la línea 2
    return {"A": iA, "B": iB, "C": iC}


def ranuras(modo):
    """Posición de las ranuras. En la inversión por estator, las bobinas B y C se intercambian de lugar."""
    r = dict(RANURAS_BASE)
    if FLAGS[modo][0]:
        r["B"], r["C"] = r["C"], r["B"]
        r["B'"], r["C'"] = r["C'"], r["B'"]
    return r


def eje_bobina(ran, fase):
    """Dirección (°) del campo de una bobina cuando su corriente es positiva.
    Regla de la mano derecha: corriente entrando (⊗) en la ranura sin prima y saliendo (⊙) en la
    ranura con prima produce en el centro un campo girado 90° antihorario respecto a la ranura sin prima."""
    return ran[fase] + 90


def campo(theta, modo):
    """Vectores de campo de cada fase y campo neto. Regresa (corrientes, vectores, neto, magnitud, ángulo°)."""
    i = corrientes(theta, modo)
    ran = ranuras(modo)
    vec = {}
    for f in "ABC":
        a = np.radians(eje_bobina(ran, f))
        vec[f] = np.array([i[f] * np.cos(a), i[f] * np.sin(a)])
    neto = vec["A"] + vec["B"] + vec["C"]
    mag = float(np.hypot(*neto))
    ang = round(float(np.degrees(np.arctan2(neto[1], neto[0]))), 6) % 360
    return i, vec, neto, mag, ang


def sentido_giro(modo):
    """+1 si B_neto gira antihorario, -1 si gira horario (se deduce de la física, no se fija a mano)."""
    a0 = campo(0, modo)[4]
    a1 = campo(5, modo)[4]
    d = ((a1 - a0 + 180) % 360) - 180
    return 1 if d > 0 else -1


# ============================ DIBUJO ============================
def _flecha(ax, origen, destino, color, lw, zorder=6):
    ax.annotate("", xy=destino, xytext=origen, zorder=zorder,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, mutation_scale=14 + 2 * lw))


def dibujar_estator(ax, theta, modo, compacto=False):
    """Dibuja el estator con sus 6 ranuras, el sentido de corriente, los vectores de fase, B_neto y el rotor."""
    for art in list(ax.patches) + list(ax.lines) + list(ax.texts):   # más rápido que ax.clear()
        art.remove()
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(-1.9, 1.9)
    ax.set_ylim(-2.45 if (RECUADRO_DATOS and not compacto) else -1.9, 1.9)

    i, vec, neto, mag, ang_neto = campo(theta, modo)
    ran = ranuras(modo)
    sentido = sentido_giro(modo)
    fs = 8 if compacto else 12

    # --- Estator y rotor ---
    ax.add_patch(Circle((0, 0), R_ESTATOR, fill=False, lw=2.5, color="black", zorder=2))
    ax.add_patch(Circle((0, 0), R_ROTOR, facecolor="#ececec", edgecolor="gray", lw=1.5, zorder=1))

    # --- Ranuras con sentido de corriente ---
    for nombre, pos in ran.items():
        fase, prima = nombre[0], nombre.endswith("'")
        corr = i[fase]
        x, y = R_ESTATOR * np.cos(np.radians(pos)), R_ESTATOR * np.sin(np.radians(pos))
        rr = 0.09 if compacto else 0.13
        ax.add_patch(Circle((x, y), rr, facecolor="white", edgecolor=COLOR[fase], lw=2, zorder=3))
        entra = (corr > 1e-6 and not prima) or (corr < -1e-6 and prima)
        sale = (corr < -1e-6 and not prima) or (corr > 1e-6 and prima)
        d = rr * 0.6
        if entra:    # ⊗
            ax.plot([x - d, x + d], [y - d, y + d], color=COLOR[fase], lw=2, zorder=4)
            ax.plot([x - d, x + d], [y + d, y - d], color=COLOR[fase], lw=2, zorder=4)
        elif sale:   # ⊙
            ax.plot(x, y, "o", ms=5 if compacto else 7, color=COLOR[fase], zorder=4)
        ax.text(1.2 * x, 1.2 * y, nombre, ha="center", va="center", fontsize=fs,
                fontweight="bold", color=COLOR[fase])
        if VALORES_EN_RANURAS and not compacto:   # valor de la corriente junto a la ranura
            ax.text(1.36 * x, 1.36 * y, f"{round(corr, 2) + 0.0:+.2f}", ha="center", va="center",
                    fontsize=8, color=COLOR[fase])

    # --- Vectores de campo de cada fase ---
    for f in "ABC":
        v = vec[f] * ESCALA
        if np.hypot(*v) > 1e-6:
            _flecha(ax, (0, 0), v, COLOR[f], 1.6, zorder=5)
            if not compacto:
                ax.text(*(v + 0.14 * v / np.hypot(*v)), f"B$_{f}$", color=COLOR[f], fontsize=9,
                        ha="center", va="center", zorder=5)

    # --- Campo neto ---
    n = neto * ESCALA
    _flecha(ax, (0, 0), n, "black", 3.2, zorder=7)
    u = n / np.hypot(*n)
    perp = np.array([-u[1], u[0]]) * sentido      # a un costado de la flecha, del lado hacia donde gira
    ax.text(*(0.72 * n + 0.24 * perp), "B$_{neto}$", fontsize=fs, fontweight="bold", ha="center", va="center",
            zorder=8, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9))

    # --- Rotor: barra N-S que sigue al campo + flecha de giro ---
    ang_rotor = np.radians(ang_neto - sentido * RETRASO_ROTOR)
    ux, uy = np.cos(ang_rotor), np.sin(ang_rotor)
    L = R_ROTOR * 0.8
    ax.plot([-L * ux, L * ux], [-L * uy, L * uy], color="#555555", lw=6 if compacto else 9,
            solid_capstyle="round", zorder=2)
    ax.text(L * ux, L * uy, "N", color="white", fontsize=7 if compacto else 9, fontweight="bold",
            ha="center", va="center", zorder=3)
    ax.text(-L * ux, -L * uy, "S", color="white", fontsize=7 if compacto else 9, fontweight="bold",
            ha="center", va="center", zorder=3)
    # flecha curva de giro, colocada del lado opuesto a B_neto para no encimarse
    c = np.radians(ang_neto + 180)
    arco = np.linspace(c - sentido * np.radians(60), c + sentido * np.radians(60), 40)
    r_arco = R_ROTOR + 0.14
    ax.plot(r_arco * np.cos(arco), r_arco * np.sin(arco), color="#333333", lw=1.6, zorder=2)
    _flecha(ax, (r_arco * np.cos(arco[-2]), r_arco * np.sin(arco[-2])),
            (r_arco * np.cos(arco[-1]), r_arco * np.sin(arco[-1])), "#333333", 1.6, zorder=2)

    # --- Textos ---
    giro = "antihorario" if sentido > 0 else "horario"
    if compacto:
        ax.set_title(f"θ = {theta:.0f}°   ∠B_neto = {ang_neto:.0f}°", fontsize=10)
    else:
        ax.set_title(f"{MODOS[modo]}\nθ = {theta:.0f}°   ∠B_neto = {ang_neto % 360:.0f}°   giro {giro}", fontsize=9.5)
    if RECUADRO_DATOS and not compacto:
        ax.text(0, -2.0,
                f"θ = {theta:.0f}°      i_A = {i['A']:+.3f}   i_B = {i['B']:+.3f}   i_C = {i['C']:+.3f}\n"
                f"|B_neto| = {mag:.2f} p.u.   ∠B_neto = {ang_neto % 360:.0f}°   "
                f"Giro del campo y del rotor: {giro}",
                fontsize=9, family="monospace", va="top", ha="center",
                bbox=dict(boxstyle="round,pad=0.35", fc="#f7f7f7", ec="gray"))
    return ax


def panel_ondas(ax, modo, theta=None):
    """Panel de ondas de la simulación: usa graficar_ondas y acomoda la leyenda adentro de la gráfica,
    para que no se encime con nada aunque la ventana se maximice o cambie de proporción."""
    ax.clear()
    titulo = TITULO_ONDAS[modo].format(theta=theta) if theta is not None else TITULO_ONDAS[modo].split(" – θ")[0]
    graficar_ondas(ax, theta_marca=theta, secuencia="ACB" if FLAGS[modo][1] else "ABC", titulo=titulo,
                   puntos_cada=PASO, etiquetas_picos=True)
    ax.set_ylim(-1.25, 1.6)
    ax.set_yticks([-1, -0.5, 0, 0.5, 1])
    ax.set_title(ax.get_title(), fontsize=9.5, fontweight="normal")
    ax.legend(loc="upper center", ncol=3, fontsize=7.5, frameon=False, columnspacing=0.8, handlelength=1.4)


def dibujar_cuadro(ax_ondas, ax_est, theta, modo):
    """Un cuadro completo: ondas arriba (sincronizadas) + estator abajo."""
    panel_ondas(ax_ondas, modo, theta)
    dibujar_estator(ax_est, theta, modo)


def nueva_figura():
    fig = plt.figure(figsize=(8, 10))
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 2.1], left=0.09, right=0.97, top=0.95, bottom=0.03, hspace=0.5)
    return fig, fig.add_subplot(gs[0]), fig.add_subplot(gs[1])


# ============================ SALIDAS ============================
def generar_tabla(instantes):
    os.makedirs(CARPETA, exist_ok=True)
    ruta = os.path.join(CARPETA, "tabla_valores.csv")
    filas = []
    for th in instantes:
        i, _, _, mag, ang = campo(th, "ABC")
        filas.append([th, round(i["A"], 3) + 0.0, round(i["B"], 3) + 0.0, round(i["C"], 3) + 0.0,
                      round(ang, 1) % 360, round(mag, 3)])
    with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Ángulo (°)", "i_A (p.u.)", "i_B (p.u.)", "i_C (p.u.)", "Ángulo de B_neto (°)", "Magnitud de B_neto (p.u.)"])
        w.writerows(filas)
    print("\nTabla de valores (secuencia ABC):")
    print(f"{'θ':>5} {'i_A':>8} {'i_B':>8} {'i_C':>8} {'∠B_neto':>9} {'|B_neto|':>9}")
    for fila in filas:
        print(f"{fila[0]:>5} {fila[1]:>+8.3f} {fila[2]:>+8.3f} {fila[3]:>+8.3f} {fila[4]:>9.1f} {fila[5]:>9.3f}")
    print(f"-> {ruta}")


def generar_todo():
    instantes = list(range(0, 361, PASO))
    os.makedirs(os.path.join(CARPETA, "cuadros"), exist_ok=True)
    os.makedirs(os.path.join(CARPETA, "estator"), exist_ok=True)

    generar_tabla(instantes)

    # Cuadros completos (ondas + estator) y GIF
    fig, ax_o, ax_e = nueva_figura()
    cuadros, duraciones = [], []
    for modo in MODOS_GIF:
        print(f"\nGenerando {ETIQUETA_CORTA[modo]} ...")
        for th in instantes:
            dibujar_cuadro(ax_o, ax_e, th, modo)
            ruta = os.path.join(CARPETA, "cuadros", f"{modo}_{th:03d}.png")
            fig.savefig(ruta, dpi=100)
            cuadros.append(Image.open(ruta).convert("RGB"))
            duraciones.append(DURACION_CUADRO_MS * (3 if th == 0 else 1))   # el primer cuadro dura más
    plt.close(fig)

    ruta_gif = os.path.join(CARPETA, "animacion_campo_giratorio.gif")
    cuadros[0].save(ruta_gif, save_all=True, append_images=cuadros[1:], duration=duraciones, loop=0, optimize=False)
    print(f"\nGIF listo ({len(cuadros)} cuadros, {sum(duraciones)/1000:.0f} s): {ruta_gif}")

    # 13 diagramas del estator solos + lámina con los 13 (para el PDF)
    for modo in MODOS_GIF:
        fig1, ax1 = plt.subplots(figsize=(6, 6))
        for th in instantes:
            dibujar_estator(ax1, th, modo)
            fig1.savefig(os.path.join(CARPETA, "estator", f"{modo}_{th:03d}.png"), dpi=130, bbox_inches="tight")
        plt.close(fig1)

        figm, axs = plt.subplots(4, 4, figsize=(14, 14))
        for k, th in enumerate(instantes):
            dibujar_estator(axs.flat[k], th, modo, compacto=True)
        for k in range(len(instantes), 16):
            axs.flat[k].axis("off")
        figm.suptitle(f"13 diagramas del estator – {MODOS[modo]}", fontsize=14)
        figm.tight_layout(rect=(0, 0, 1, 0.97))
        figm.savefig(os.path.join(CARPETA, f"13_diagramas_{modo}.png"), dpi=110)
        plt.close(figm)
    print(f"Diagramas del estator: {os.path.join(CARPETA, 'estator')}  y láminas 13_diagramas_<modo>.png")


# ============================ TABLA DE VALORES EN PANTALLA ============================
COLUMNAS_TABLA = ["θ", "i_A", "i_B", "i_C", "∠B_neto", "|B_neto|", "Δ∠ por paso"]
COLOR_FILA_ACTUAL = "#fff2b3"


def datos_tabla(modo):
    """Los 13 renglones (0°, 30°, ... 360°) para el modo dado. Δ∠ = cuánto giró B_neto respecto al renglón anterior."""
    filas, ang_prev = [], None
    for th in range(0, 361, PASO):
        i, _, _, mag, ang = campo(th, modo)
        if ang_prev is None:
            delta = "—"
        else:
            d = ((ang - ang_prev + 180) % 360) - 180
            delta = f"{d:+.0f}°"
        ang_prev = ang
        filas.append([f"{th}°", f"{round(i['A'], 3) + 0.0:+.3f}", f"{round(i['B'], 3) + 0.0:+.3f}",
                      f"{round(i['C'], 3) + 0.0:+.3f}", f"{ang:.0f}°", f"{mag:.2f}", delta])
    return filas


def crear_tabla(ax, modo):
    """Dibuja la tabla completa de una vez; después solo se cambia el color del renglón actual (rápido)."""
    ax.clear()
    ax.axis("off")
    tabla = ax.table(cellText=datos_tabla(modo), colLabels=COLUMNAS_TABLA, loc="center", cellLoc="center",
                     colColours=["#e4e4e4"] * len(COLUMNAS_TABLA))
    tabla.auto_set_font_size(False)
    tabla.set_fontsize(9)
    tabla.scale(1, 1.45)
    for j, c in enumerate(("tab:blue", "tab:red", "tab:green"), start=1):
        tabla[0, j].get_text().set_color(c)
    for j in range(len(COLUMNAS_TABLA)):
        tabla[0, j].get_text().set_fontweight("bold")
    ax.set_title(f"Tabla de valores – {ETIQUETA_CORTA[modo]}", fontsize=10)
    return tabla


def resaltar_fila(tabla, theta):
    """Pinta el renglón del instante actual (el múltiplo de 30° más cercano a θ)."""
    k = int(round(theta / PASO))
    k = max(0, min(k, 360 // PASO))
    for r in range(1, 360 // PASO + 2):
        color = COLOR_FILA_ACTUAL if r == k + 1 else "white"
        for c in range(len(COLUMNAS_TABLA)):
            tabla[r, c].set_facecolor(color)
            tabla[r, c].get_text().set_fontweight("bold" if r == k + 1 else "normal")


# ============================ SIMULACIÓN INTERACTIVA ============================
def simulacion_interactiva():
    """Ventana horizontal: ondas (arriba izq.), controles (arriba der.), estator (abajo izq.) y tabla (abajo der.)."""
    from matplotlib.widgets import Slider, Button

    fig = plt.figure(figsize=TAMANO_VENTANA)
    fig.canvas.manager.set_window_title("Simulación del campo magnético giratorio")
    ax_o = fig.add_axes([0.06, 0.63, 0.40, 0.31])      # ondas (más alta que ancha, como la figura de referencia)
    ax_e = fig.add_axes([0.02, 0.02, 0.44, 0.50])      # estator
    ax_t = fig.add_axes([0.49, 0.02, 0.49, 0.53])      # tabla, al lado del estator

    COLOR_OFF, COLOR_ON = "#dddddd", "#ffb347"
    estado = {"estator": False, "lineas": False, "animando": False, "cada30": ANIMAR_CADA_30}

    # --- Panel de controles (arriba a la derecha) ---
    ax_sl = fig.add_axes([0.60, 0.905, 0.32, 0.03])
    slider = Slider(ax_sl, "θ (°) ", 0, 360, valinit=0, valstep=1)
    ax_paso = fig.add_axes([0.54, 0.825, 0.14, 0.05]);  b_paso = Button(ax_paso, "")
    ax_play = fig.add_axes([0.69, 0.825, 0.14, 0.05]);  b_play = Button(ax_play, "▶ Animar")
    ax_next = fig.add_axes([0.84, 0.825, 0.13, 0.05]);  b_next = Button(ax_next, "Siguiente 30°")

    fig.text(0.54, 0.785, "INVERSIÓN DE GIRO (presiona para activar / desactivar):", fontsize=9, fontweight="bold")
    ax_b1 = fig.add_axes([0.54, 0.715, 0.21, 0.055])
    b_estator = Button(ax_b1, "Invertir en ESTATOR (B ↔ C)", color=COLOR_OFF, hovercolor="#ffd9a0")
    ax_b2 = fig.add_axes([0.76, 0.715, 0.21, 0.055])
    b_lineas = Button(ax_b2, "Invertir en LÍNEAS (L2 ↔ L3)", color=COLOR_OFF, hovercolor="#ffd9a0")
    ax_b0 = fig.add_axes([0.54, 0.65, 0.43, 0.05])
    b_normal = Button(ax_b0, "Giro normal (apagar las dos)", color=COLOR_OFF, hovercolor="#cccccc")
    txt_modo = fig.text(0.54, 0.615, "", fontsize=8, color="#b35900")

    def modo_actual():
        return modo_desde_flags(estado["estator"], estado["lineas"])

    def pintar_botones():
        for btn, activo in ((b_estator, estado["estator"]), (b_lineas, estado["lineas"])):
            btn.color = COLOR_ON if activo else COLOR_OFF
            btn.ax.set_facecolor(btn.color)
        m = modo_actual()
        giro = "antihorario" if sentido_giro(m) > 0 else "horario"
        txt_modo.set_text(f"Modo: {MODOS[m]}  →  giro {giro}")

    # Ondas y tabla se construyen UNA vez por modo; en cada instante solo se mueven la barra, los puntos y el resaltado
    marca = {}

    def construir_para_modo():
        modo = modo_actual()
        panel_ondas(ax_o, modo)
        ax_o.tick_params(labelsize=8)
        marca["linea"] = ax_o.axvline(0, color="black", lw=2.5)
        marca["puntos"] = [ax_o.plot([], [], "o", ms=8, color=c, mec="black", zorder=5)[0]
                           for c in ("tab:blue", "tab:red", "tab:green")]
        marca["tabla"] = crear_tabla(ax_t, modo)

    def actualizar_marca(theta):
        i = corrientes(theta, modo_actual())
        marca["linea"].set_xdata([theta, theta])
        for punto, f in zip(marca["puntos"], "ABC"):
            punto.set_data([theta], [i[f]])
        resaltar_fila(marca["tabla"], theta)

    def redibujar(_=None):
        actualizar_marca(slider.val)
        dibujar_estator(ax_e, slider.val, modo_actual())
        fig.canvas.draw_idle()

    def cambiar_modo():
        pintar_botones()
        construir_para_modo()
        redibujar()

    def alternar_estator(_):
        estado["estator"] = not estado["estator"]
        cambiar_modo()

    def alternar_lineas(_):
        estado["lineas"] = not estado["lineas"]
        cambiar_modo()

    def giro_normal(_):
        estado["estator"] = estado["lineas"] = False
        cambiar_modo()

    def tick():
        if estado["cada30"]:
            slider.set_val((slider.val // PASO * PASO + PASO) % 360)
        else:
            slider.set_val((slider.val + GRADOS_POR_TICK) % 360)

    timer = fig.canvas.new_timer(interval=DURACION_CUADRO_MS if ANIMAR_CADA_30 else INTERVALO_MS)
    timer.add_callback(tick)

    def pintar_paso():
        b_paso.label.set_text("Paso: cada 30°" if estado["cada30"] else "Paso: giro suave")

    def alternar_paso(_):
        estado["cada30"] = not estado["cada30"]
        timer.interval = DURACION_CUADRO_MS if estado["cada30"] else INTERVALO_MS
        if estado["animando"]:
            timer.stop(); timer.start()
        pintar_paso()
        fig.canvas.draw_idle()

    def animar(_):
        if estado["animando"]:
            timer.stop(); b_play.label.set_text("▶ Animar")
        else:
            timer.start(); b_play.label.set_text("❚❚ Pausa")
        estado["animando"] = not estado["animando"]
        fig.canvas.draw_idle()

    b_estator.on_clicked(alternar_estator)
    b_lineas.on_clicked(alternar_lineas)
    b_normal.on_clicked(giro_normal)
    b_play.on_clicked(animar)
    b_paso.on_clicked(alternar_paso)
    b_next.on_clicked(lambda _: slider.set_val((slider.val // PASO * PASO + PASO) % 360))
    slider.on_changed(redibujar)

    pintar_botones()
    pintar_paso()
    construir_para_modo()
    redibujar()
    plt.show()


if __name__ == "__main__":
    if "--generar" in sys.argv:
        generar_todo()
    else:
        simulacion_interactiva()
