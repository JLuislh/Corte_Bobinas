"""Hoja de conexiones para probar en protoboard SIN el ULN2003 (PDF + PNG).

Los CL42T van en CÁTODO COMÚN: GPIO -> PUL+/DIR+/ENA+ y PUL-/DIR-/ENA- -> GND.
Así un GPIO en HIGH enciende el opto, igual que con el ULN2003: el firmware no cambia.
Los GPIO salen de pcb_layout.PINOUT (iguales a include/config.h).

    hardware/pcb/.venv/Scripts/python.exe hardware/pcb/protoboard.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch

import pcb_layout as L

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")
C_M1, C_M2, C_SSR, C_IN, C_GND = "#1f77b4", "#2ca02c", "#b8a000", "#9467bd", "#333333"
X_ESP0, X_ESP1 = 33, 54          # caja del ESP32
X_DEV0, X_DEV1 = 72, 88          # cajas de CL42T y SSR
X_BUS_R, X_BUS_L = 96, 8         # buses de GND
Y_GND = 16


def gpio(net):
    for name, n in L.PINOUT.items():
        if n == net and name.startswith("IO"):
            return int(name[2:])
    raise KeyError(net)


def dot(ax, x, y, c):
    ax.plot([x], [y], "o", ms=4.5, color=c, zorder=5)


def box(ax, x0, y0, x1, y1, title, sub, fc="#fffbe6"):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0.3", fc=fc, ec="black", lw=1))
    ax.text((x0 + x1) / 2, y1 + 2.2, title, ha="center", fontsize=10, weight="bold")
    if sub:
        ax.text((x0 + x1) / 2, y1 + 0.8, sub, ha="center", fontsize=6.5, color="#555")


def output(ax, y, net, term, color, desc):
    """GPIO (lado derecho del ESP32) -> terminal + del dispositivo; terminal - -> bus GND."""
    ax.text(X_ESP1 - 0.6, y, f"GPIO{gpio(net)}", ha="right", va="center", fontsize=8, weight="bold")
    ax.plot([X_ESP1, X_DEV0], [y, y], color=color, lw=2.2)
    dot(ax, X_ESP1, y, color)
    dot(ax, X_DEV0, y, color)
    ax.text((X_ESP1 + X_DEV0) / 2, y + 0.7, desc, ha="center", fontsize=7, color=color, weight="bold")
    ax.text(X_DEV0 + 0.8, y, f"{term}+", va="center", fontsize=8, weight="bold")
    ax.text(X_DEV1 - 0.8, y, f"{term}-", va="center", ha="right", fontsize=8, weight="bold")
    ax.plot([X_DEV1, X_BUS_R], [y, y], color=C_GND, lw=1.6)
    dot(ax, X_DEV1, y, C_GND)
    dot(ax, X_BUS_R, y, C_GND)


def switch(ax, y, net, label, nc=False):
    """Botón/final: GPIO (lado izquierdo) -> contacto -> bus GND izquierdo."""
    ax.text(X_ESP0 + 0.6, y, f"GPIO{gpio(net)}", ha="left", va="center", fontsize=8, weight="bold")
    ax.plot([X_ESP0, 24], [y, y], color=C_IN, lw=2)
    dot(ax, X_ESP0, y, C_IN)
    # contacto
    ax.plot([24], [y], "o", ms=4, mfc="white", mec="black", zorder=6)
    ax.plot([17], [y], "o", ms=4, mfc="white", mec="black", zorder=6)
    if nc:
        ax.plot([17, 24], [y - 0.05, y - 0.05], color="black", lw=1.4)        # cerrado en reposo
    else:
        ax.plot([17, 23.6], [y, y + 2.2], color="black", lw=1.4)            # abierto en reposo
    ax.plot([X_BUS_L, 17], [y, y], color=C_GND, lw=1.6)
    dot(ax, X_BUS_L, y, C_GND)
    ax.text(20.5, y - 1.6, label, ha="center", fontsize=7, color=C_IN, weight="bold")


def build():
    fig = plt.figure(figsize=(11, 8.5))
    fig.text(0.5, 0.965, "CORTE DE BOBINAS — Protoboard SIN ULN2003 (cátodo común)",
             ha="center", fontsize=15, weight="bold")
    fig.text(0.5, 0.937, "Mismo firmware que la placa: GPIO en HIGH = opto encendido. "
             "Los CL42T se conectan al revés que en la placa: el GPIO va al +, el - va a GND.",
             ha="center", fontsize=9, color="#555")
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.89])
    ax.set_xlim(0, 110)
    ax.set_ylim(0, 85)
    ax.axis("off")

    # ESP32
    ax.add_patch(FancyBboxPatch((X_ESP0, 13), X_ESP1 - X_ESP0, 71, boxstyle="round,pad=0.3",
                                fc="#2b2b2b", ec="black"))
    ax.text((X_ESP0 + X_ESP1) / 2, 83, "▲ antena", ha="center", va="center", fontsize=7, color="#c9a227",
            weight="bold")
    ax.text((X_ESP0 + X_ESP1) / 2, 48, "ESP32 DevKitC\n(alimentado por USB)", ha="center", va="center",
            color="#dddddd", fontsize=9, rotation=90)

    # --- salidas: CL42T 1, CL42T 2, SSR
    box(ax, X_DEV0, 62.5, X_DEV1, 83, "CL42T motor 1", "entradas en modo 5 V")
    output(ax, 80, "STEP1", "PUL", C_M1, "STEP1 / PUL")
    output(ax, 76, "DIR1", "DIR", C_M1, "DIR1")
    output(ax, 72, "EN1", "ENA", C_M1, "EN1")
    ax.text((X_DEV0 + X_DEV1) / 2, 66.5, "V+ / GND: su fuente\nA+ A- B+ B-: motor\nencoder: cable del motor",
            ha="center", va="center", fontsize=6.3, color="#555")

    box(ax, X_DEV0, 34, X_DEV1, 57, "CL42T motor 2 (cremallera)", "entradas en modo 5 V")
    output(ax, 54, "STEP2", "PUL", C_M2, "STEP2 / PUL")
    output(ax, 50, "DIR2", "DIR", C_M2, "DIR2")
    output(ax, 46, "EN2", "ENA", C_M2, "EN2")
    ax.text((X_DEV0 + X_DEV1) / 2, 38.5, "V+ / GND: su fuente\nA+ A- B+ B-: motor\nencoder: cable del motor",
            ha="center", va="center", fontsize=6.3, color="#555")

    box(ax, X_DEV0, 20, X_DEV1, 28, "Relé SSR (DC -> AC)", "entrada 3-32 VDC", fc="#fff6c8")
    output(ax, 24, "SSR", "", C_SSR, "SSR (motor AC)")
    ax.text((X_DEV0 + X_DEV1) / 2, 21.3, "lado AC: 110 VAC -> motor", ha="center", fontsize=6.3, color="#c00")

    # bus GND derecho -> GND del ESP32
    ax.plot([X_BUS_R, X_BUS_R, X_ESP1], [80, Y_GND, Y_GND], color=C_GND, lw=1.8)
    dot(ax, X_ESP1, Y_GND, C_GND)
    ax.text(X_ESP1 - 0.6, Y_GND, "GND", ha="right", va="center", fontsize=8, weight="bold")
    ax.text(X_BUS_R + 0.8, 50, "GND común (todos los \"-\")", rotation=90, va="center", fontsize=7.5,
            color=C_GND, weight="bold")

    # --- entradas: finales y botones (pull-up interno, contacto a GND)
    switch(ax, 80, "LIM1", "Final M1 (NC)", nc=True)
    switch(ax, 73, "LIM2", "Final M2 (NC)")
    switch(ax, 64, "HOME", "HOME")
    switch(ax, 57, "EMERG", "EMERGENCIA")
    switch(ax, 50, "STOP", "STOP")
    switch(ax, 43, "START", "START")
    switch(ax, 36, "BTN_AC", "Motor AC")
    ax.plot([X_BUS_L, X_BUS_L, X_ESP0], [80, Y_GND, Y_GND], color=C_GND, lw=1.8)
    dot(ax, X_ESP0, Y_GND, C_GND)
    ax.text(X_ESP0 + 0.6, Y_GND, "GND", ha="left", va="center", fontsize=8, weight="bold")
    ax.text(X_BUS_L - 1.5, 50, "GND", rotation=90, va="center", fontsize=7.5, color=C_GND, weight="bold")
    ax.text(20.5, 27, "Botones y finales:\nsin resistencias\n(pull-up interno)", ha="center", va="center",
            fontsize=7, color="#555")

    notes = [
        "1. NO conectes +5V a los \"+\" del CL42T sin el ULN2003: con 3.3 V el GPIO no apaga bien el opto (pasos falsos).",
        "2. Entradas del CL42T en modo 5 V (no 24 V). Con 3.3 V el opto recibe ~7-10 mA; si pierde pasos, usa el ULN2003 o un NPN por señal.",
        "3. GPIO12 (SSR): sin pull-up. Si está en HIGH al encender, el ESP32 no arranca. 110 VAC solo por el lado AC del relé.",
        "4. Si un motor gira al revés: DIR1_FORWARD_LEVEL / DIR2_FORWARD_LEVEL en include/config.h (sigue igual al pasar a la placa).",
        "5. Al montar la placa con ULN2803 se vuelve a ánodo común: +5V a los \"+\" y J1/J2/J7 a los \"-\" (ver README).",
    ]
    for k, n in enumerate(notes):
        ax.text(1, 10.5 - k * 2.3, n, fontsize=7.6, va="top", color="#b00000" if k == 0 else "black")
    return fig


def write():
    fig = build()
    with PdfPages(os.path.join(OUT, "protoboard_sin_uln.pdf")) as pdf:
        pdf.savefig(fig)
    fig.savefig(os.path.join(OUT, "protoboard_sin_uln.png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write()
    print("protoboard_sin_uln.pdf / .png en", OUT)
