# PIA Máquinas Eléctricas - Punto 1: corrientes trifásicas (estilo de la figura de referencia)
# Requiere: pip install numpy matplotlib

import numpy as np
import matplotlib.pyplot as plt

# ---------- CONFIGURACIÓN de la gráfica suelta (la que va al PDF) ----------
GRADOS = 360          # hasta qué ángulo graficar: 360 = un ciclo (lo que pide la tarea); 990 = igual que la figura del inge
PUNTOS_CADA = 10      # cada cuántos grados poner un punto sobre las curvas (None = sin puntos)
TAMANO = (8, 5.5)     # (ancho, alto) en pulgadas: más alto que ancho para que las ondas no se vean estiradas


def graficar_ondas(ax=None, theta_marca=None, secuencia="ABC", titulo=None,
                   grados=360, puntos_cada=10, etiquetas_picos=True):
    """Dibuja las tres corrientes en p.u. con líneas verticales cada 30°.

    ax              : ejes de matplotlib donde dibujar (si es None crea una figura nueva)
    theta_marca     : ángulo (°) donde poner la barra de "instante actual" (para la animación)
    secuencia       : "ABC" normal o "ACB" (líneas L2 y L3 intercambiadas: B y C cambian de onda)
    titulo          : texto del título; si es None se arma uno automático
    grados          : ángulo final del eje x (360 = un ciclo, 990 = como la figura de referencia)
    puntos_cada     : cada cuántos grados dibujar un punto sobre cada curva (None = sin puntos)
    etiquetas_picos : True = pone la letra A, B o C arriba de cada máximo, como en la figura de referencia
    """
    if ax is None:
        fig, ax = plt.subplots(figsize=TAMANO)

    theta = np.linspace(0, grados, int(grados * 2) + 1)   # ángulo eléctrico (grados), paso de 0.5°
    rad = np.radians(theta)
    iA = np.sin(rad)
    iB = np.sin(rad - np.radians(120))
    iC = np.sin(rad - np.radians(240))
    etq_B, etq_C = "i_B = sen(θ − 120°)", "i_C = sen(θ − 240°)"
    if secuencia == "ACB":
        iB, iC = iC, iB
        etq_B, etq_C = "i_B = sen(θ − 240°)  [L3]", "i_C = sen(θ − 120°)  [L2]"

    # Colores iguales a la figura de referencia: A azul, B rojo, C verde
    curvas = ((iA, "tab:blue", "A", "i_A = sen(θ)"), (iB, "tab:red", "B", etq_B), (iC, "tab:green", "C", etq_C))
    for curva, color, letra, etiqueta in curvas:
        ax.plot(theta, curva, color=color, lw=2, label=etiqueta)
        if puntos_cada:
            k = np.arange(0, len(theta), int(puntos_cada * 2))
            ax.plot(theta[k], curva[k], "o", ms=3.5, color=color)
        if etiquetas_picos:                       # letra arriba de cada máximo
            picos = np.where((curva[1:-1] > curva[:-2]) & (curva[1:-1] >= curva[2:]) & (curva[1:-1] > 0.99))[0] + 1
            for p in picos:
                ax.text(theta[p], 1.1, letra, color=color, fontsize=11, fontweight="bold", ha="center", va="bottom")

    # Líneas verticales cada 30° y eje horizontal
    for ang in range(0, int(grados) + 1, 30):
        ax.axvline(ang, color="gray", ls="--", lw=0.7)
    ax.axhline(0, color="black", lw=1)

    # Barra del instante actual y puntos grandes sobre cada onda (los usa la animación)
    if theta_marca is not None:
        ax.axvline(theta_marca, color="black", lw=2.5)
        k = int(round(theta_marca * 2)) % len(theta)
        for curva, color, _, _ in curvas:
            ax.plot(theta_marca, curva[k], "o", ms=8, color=color, mec="black", zorder=5)

    if titulo is None:
        titulo = f"Corrientes trifásicas balanceadas – secuencia {secuencia}"
        if theta_marca is not None:
            titulo += f" – θ = {theta_marca:.0f}°"
    ax.set_title(titulo, fontweight="bold")

    ax.set_xlim(0, grados)
    ax.set_ylim(-1.2, 1.25)
    ax.set_xticks(range(0, int(grados) + 1, 30))
    ax.set_yticks(np.arange(-1.2, 1.21, 0.2))
    ax.tick_params(axis="x", labelsize=8 if grados <= 360 else 6.5)
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(True, color="#dddddd", lw=0.6)
    ax.set_xlabel("Ángulo eléctrico θ (°)")
    ax.set_ylabel("Corriente (p.u.)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3, frameon=False, fontsize=9)
    return ax


if __name__ == "__main__":
    ax = graficar_ondas(grados=GRADOS, puntos_cada=PUNTOS_CADA)
    plt.tight_layout()
    plt.savefig("ondas_trifasicas.png", dpi=200, bbox_inches="tight")
    plt.show()
