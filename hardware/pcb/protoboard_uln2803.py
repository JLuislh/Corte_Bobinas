"""Hoja de conexiones para protoboard CON ULN2803 (PDF + PNG).

Canales de prueba: 1-3 motor 1, 4 relé SSR, 5-7 motor 2, 8 libre (la placa V5 usa otro orden, 8..2).
CL42T en ÁNODO COMÚN: +5V a PUL+/DIR+/ENA+ y SSR+; las salidas del ULN2803 a los "-".
El firmware no cambia. Los GPIO salen de pcb_layout.PINOUT (iguales a include/config.h).

    hardware/pcb/.venv/Scripts/python.exe hardware/pcb/protoboard_uln2803.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch

import protoboard as PB
from protoboard import C_GND, C_IN, C_M1, C_M2, C_SSR, dot, gpio, switch

OUT = PB.OUT
X_ESP0, X_ESP1 = PB.X_ESP0, 49
X_U0, X_U1 = 59, 69              # ULN2803
X_D0, X_D1 = 79, 99              # drivers
X_5V = 104
C_5V = "#ff7f0e"
Y_5V, Y_GND_L = 17, 16


def uy(pin):
    """y del pin de entrada 1..9 (las salidas 18..10 quedan enfrente)."""
    return 77 - (pin - 1) * 6.2


# (canal, red, color, dispositivo, terminal)
CHANNELS = [
    (1, "DIR1", C_M1, "M1", "DIR"),
    (2, "STEP1", C_M1, "M1", "PUL"),
    (3, "EN1", C_M1, "M1", "ENA"),
    (4, "SSR", C_SSR, "SSR", ""),
    (5, "EN2", C_M2, "M2", "ENA"),
    (6, "STEP2", C_M2, "M2", "PUL"),
    (7, "DIR2", C_M2, "M2", "DIR"),
]


def dev_box(ax, y0, y1, title, fc):
    ax.add_patch(FancyBboxPatch((X_D0, y0), X_D1 - X_D0, y1 - y0, boxstyle="round,pad=0.3",
                                fc=fc, ec="black", lw=1))
    ax.text((X_D0 + X_D1) / 2, (y0 + y1) / 2, title, ha="center", va="center", fontsize=8.5,
            weight="bold", linespacing=1.3)


def build():
    fig = plt.figure(figsize=(11, 8.5))
    fig.text(0.5, 0.965, "CORTE DE BOBINAS — Protoboard CON ULN2803 (ánodo común)",
             ha="center", fontsize=15, weight="bold")
    fig.text(0.5, 0.937, "El firmware no cambia: GPIO en HIGH -> el ULN "
             "jala el \"-\" a GND -> opto encendido.", ha="center", fontsize=9, color="#555")
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.89])
    ax.set_xlim(0, 110)
    ax.set_ylim(0, 85)
    ax.axis("off")

    # ESP32
    ax.add_patch(FancyBboxPatch((X_ESP0, 13), X_ESP1 - X_ESP0, 71, boxstyle="round,pad=0.3",
                                fc="#2b2b2b", ec="black"))
    ax.text((X_ESP0 + X_ESP1) / 2, 83, "▲ antena", ha="center", va="center", fontsize=7, color="#c9a227",
            weight="bold")
    ax.text((X_ESP0 + X_ESP1) / 2, 50, "ESP32 DevKitC\n(alimentado por USB)", ha="center", va="center",
            color="#dddddd", fontsize=9, rotation=90)

    # ULN2803
    ax.add_patch(FancyBboxPatch((X_U0, uy(9) - 3), X_U1 - X_U0, uy(1) - uy(9) + 6,
                                boxstyle="round,pad=0.3", fc="#3a3a3a", ec="black"))
    ax.add_patch(matplotlib.patches.Wedge(((X_U0 + X_U1) / 2, uy(1) + 3.3), 1.2, 180, 360, fc="#bbbbbb"))
    ax.text((X_U0 + X_U1) / 2, uy(5), "ULN2803", ha="center", va="center", color="white",
            fontsize=10, weight="bold", rotation=90)
    ax.text((X_U0 + X_U1) / 2, uy(1) + 5.2, "muesca", ha="center", fontsize=6.5, color="#555")
    for pin in range(1, 10):
        y = uy(pin)
        ax.text(X_U0 + 0.6, y, str(pin), color="white", va="center", fontsize=7.5, weight="bold")
        ax.text(X_U1 - 0.6, y, str(19 - pin), color="white", va="center", ha="right", fontsize=7.5,
                weight="bold")

    # canales
    for ch, net, col, dev, term in CHANNELS:
        y = uy(ch)
        ax.text(X_ESP1 - 0.6, y, f"GPIO{gpio(net)}", ha="right", va="center", fontsize=8, weight="bold")
        ax.plot([X_ESP1, X_U0], [y, y], color=col, lw=2.2)
        dot(ax, X_ESP1, y, col)
        dot(ax, X_U0, y, col)
        ax.text((X_ESP1 + X_U0) / 2, y + 0.8, net, ha="center", fontsize=6.8, color=col, weight="bold")
        ax.plot([X_U1, X_D0], [y, y], color=col, lw=2.2)
        dot(ax, X_U1, y, col)
        dot(ax, X_D0, y, col)
        ax.text(X_D0 + 0.8, y, f"{term}−", va="center", fontsize=8, weight="bold")
        ax.text(X_D1 - 0.8, y, f"{term}+", va="center", ha="right", fontsize=8, weight="bold")
        ax.plot([X_D1, X_5V], [y, y], color=C_5V, lw=1.6)
        dot(ax, X_D1, y, C_5V)
        dot(ax, X_5V, y, C_5V)

    dev_box(ax, uy(3) - 3, uy(1) + 3, "CL42T\nmotor 1", "#fffbe6")
    dev_box(ax, uy(4) - 2.2, uy(4) + 2.2, "", "#fff6c8")
    ax.text((X_D0 + X_D1) / 2, uy(4), "Relé SSR", ha="center", va="center", fontsize=8.5, weight="bold")
    dev_box(ax, uy(7) - 3, uy(5) + 3, "CL42T\nmotor 2", "#fffbe6")
    ax.text((X_D0 + X_D1) / 2, uy(9) - 2, "Cada CL42T: su fuente, motor y encoder directo.\n"
            "Entradas en modo 5 V.  SSR: lado AC 110 VAC -> motor.", ha="center", va="top", fontsize=6.5,
            color="#555")

    # canal 8 sin usar: entrada a GND; pin 9 GND; pin 10 COM sin conectar
    y8, y9 = uy(8), uy(9)
    ax.plot([X_U0, X_U0 - 3, X_U0 - 3], [y8, y8, y9], color=C_GND, lw=1.6)
    dot(ax, X_U0, y8, C_GND)
    ax.text(X_U0 - 3.5, y8 + 1.2, "8: a GND", ha="right", va="center", fontsize=6.8, color=C_GND)
    ax.plot([X_U1, X_U1 + 3], [y8, y8], color="#999", lw=1, ls=":")
    ax.text(X_U1 + 3.5, y8, "11: libre", va="center", fontsize=6.8, color="#777")
    ax.plot([X_U1, X_U1 + 3], [y9, y9], color="#999", lw=1, ls=":")
    ax.text(X_U1 + 3.5, y9, "10 COM: sin conectar", va="center", fontsize=6.8, color="#777")
    # GND: ESP32 -> pin 9
    ax.plot([X_ESP1, X_U0], [y9, y9], color=C_GND, lw=1.8)
    dot(ax, X_U0, y9, C_GND)
    dot(ax, X_ESP1, y9, C_GND)
    ax.text(X_ESP1 - 0.6, y9, "GND", ha="right", va="center", fontsize=8, weight="bold")
    # +5V: ESP32 pin 5V -> bus de los "+"
    ax.plot([X_ESP1, X_5V, X_5V], [Y_5V, Y_5V, uy(1)], color=C_5V, lw=1.8)
    dot(ax, X_ESP1, Y_5V, C_5V)
    ax.text(X_ESP1 - 0.6, Y_5V, "5V", ha="right", va="center", fontsize=8, weight="bold")
    ax.text((X_ESP1 + X_5V) / 2, Y_5V + 0.8, "+5V (pin 5V del ESP32 con USB, o salida del buck)",
            ha="center", fontsize=7, color=C_5V, weight="bold")
    ax.text(X_5V + 0.9, 60, "+5V a todos los \"+\"", rotation=90, va="center", fontsize=7.5,
            color=C_5V, weight="bold")

    # entradas: igual que sin ULN
    switch(ax, 80, "LIM1", "Final M1 (NC)", nc=True)
    switch(ax, 73, "LIM2", "Final M2 (NC)")
    switch(ax, 64, "HOME", "HOME")
    switch(ax, 57, "EMERG", "EMERGENCIA")
    switch(ax, 50, "STOP", "STOP")
    switch(ax, 43, "START", "START")
    switch(ax, 36, "BTN_AC", "Motor AC")
    ax.plot([PB.X_BUS_L, PB.X_BUS_L, X_ESP0], [80, Y_GND_L, Y_GND_L], color=C_GND, lw=1.8)
    dot(ax, X_ESP0, Y_GND_L, C_GND)
    ax.text(X_ESP0 + 0.6, Y_GND_L, "GND", ha="left", va="center", fontsize=8, weight="bold")
    ax.text(PB.X_BUS_L - 1.5, 50, "GND", rotation=90, va="center", fontsize=7.5, color=C_GND, weight="bold")
    ax.text(20.5, 27, "Botones y finales:\nsin resistencias\n(pull-up interno)", ha="center", va="center",
            fontsize=7, color="#555")

    notes = [
        "1. Quita el cableado de cátodo común: ningún GPIO va directo al CL42T y los \"-\" ya NO van a GND, van a las salidas del ULN2803.",
        "2. ULN2803 pin 9 (GND) unido al GND del ESP32. Pin 10 (COM) sin conectar. Entrada 8 sin usar: a GND.",
        "3. Salida = 19 - entrada: canal 1 entra por el pin 1 y sale por el 18 ... canal 7 entra por el 7 y sale por el 12.",
        "4. Firmware y sentido de giro sin cambios (DIR1/DIR2_FORWARD_LEVEL igual que antes). GPIO12 sin pull-up.",
        "5. La placa V5 también lleva ULN2803, con los canales 8..2 en el orden de los pines del ESP32 (ver la guía de montaje).",
    ]
    for k, n in enumerate(notes):
        ax.text(1, 10.5 - k * 2.3, n, fontsize=7.6, va="top", color="#b00000" if k == 0 else "black")
    return fig


def write():
    fig = build()
    with PdfPages(os.path.join(OUT, "protoboard_uln2803.pdf")) as pdf:
        pdf.savefig(fig)
    fig.savefig(os.path.join(OUT, "protoboard_uln2803.png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write()
    print("protoboard_uln2803.pdf / .png en", OUT)
