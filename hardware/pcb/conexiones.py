"""Hoja de conexiones del ESP32 (PDF + PNG) para recablear el banco de pruebas.

Toma los pines de pcb_layout.py (iguales a include/config.h) y los compara con la
asignación original del firmware, antes de la placa.

    hardware/pcb/.venv/Scripts/python.exe hardware/pcb/conexiones.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, Rectangle

import pcb_layout as L

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida")

# (red, función, GPIO anterior o None si es nueva, destino)
FUNCS = [
    ("DIR1", "Motor 1 DIR", 12, "ULN 1B -> CL42T 1 DIR- (J1)"),
    ("STEP1", "Motor 1 STEP / PUL", 14, "ULN 2B -> CL42T 1 PUL- (J1)"),
    ("EN1", "Motor 1 ENABLE", 25, "ULN 3B -> CL42T 1 ENA- (J1)"),
    ("DIR2", "Motor 2 DIR", 27, "ULN 7B -> CL42T 2 DIR- (J2)"),
    ("STEP2", "Motor 2 STEP / PUL", 15, "ULN 6B -> CL42T 2 PUL- (J2)"),
    ("EN2", "Motor 2 ENABLE", 4, "ULN 5B -> CL42T 2 ENA- (J2)"),
    ("LIM1", "Final de carrera M1", 13, "Switch NC a GND"),
    ("LIM2", "Final de carrera M2", 26, "Switch NO a GND"),
    ("HOME", "Botón HOME", 19, "Botón NO a GND"),
    ("EMERG", "Paro de emergencia", 18, "Botón NO a GND"),
    ("STOP", "Botón STOP", 17, "Botón NO a GND"),
    ("START", "Botón START", 16, "Botón NO a GND"),
    ("BTN_AC", "Botón motor AC (NUEVO)", None, "Botón NO a GND"),
    ("SSR", "Relé SSR motor AC (NUEVO)", None, "ULN 4B -> SSR- (nota 3)"),
    ("HMI_RX", "Pantalla Nextion: RX del ESP32 (NUEVO)", None, "TX de la pantalla (J6)"),
    ("HMI_TX", "Pantalla Nextion: TX del ESP32 (NUEVO)", None, "RX de la pantalla (J6)"),
]

COLORS = {"DIR1": "#1f77b4", "STEP1": "#1f77b4", "EN1": "#1f77b4",
          "DIR2": "#2ca02c", "STEP2": "#2ca02c", "EN2": "#2ca02c",
          "LIM1": "#9467bd", "LIM2": "#9467bd", "HOME": "#9467bd", "EMERG": "#d62728",
          "STOP": "#9467bd", "START": "#9467bd", "BTN_AC": "#bcbd22", "SSR": "#bcbd22",
          "HMI_RX": "#17becf", "HMI_TX": "#17becf",
          "GND": "#333333", "3V3": "#e377c2", "5V": "#ff7f0e"}


def gpio_of(net):
    for name, n in L.PINOUT.items():
        if n == net and name.startswith("IO"):
            return int(name[2:])
    raise KeyError(net)


def draw_esp32(ax):
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 23)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((2.9, 0.6), 4.2, 21.0, boxstyle="round,pad=0.1", fc="#2b2b2b", ec="black"))
    ax.add_patch(Rectangle((3.75, 18.9), 2.5, 2.4, fc="#c9a227", ec="none"))          # antena
    ax.text(5, 20.1, "ANTENA", color="black", ha="center", va="center", fontsize=7, weight="bold")
    ax.add_patch(Rectangle((4.4, 0.25), 1.2, 0.8, fc="#aaaaaa", ec="black"))          # USB
    ax.text(5, 0.1, "USB", ha="center", va="top", fontsize=7)
    ax.text(5, 10.0, "ESP32 DevKitC 38 pines  ·  vista desde arriba", color="#bbbbbb",
            ha="center", va="center", fontsize=8, rotation=90)

    def label(net, name):
        if net == "NC":
            return None, "#bbbbbb"
        if net in ("3V3", "5V"):
            return net, COLORS[net]
        return f"{net}", COLORS.get(net, "black")

    for side, names, x in (("L", L.ESP_LEFT, 3.1), ("R", L.ESP_RIGHT, 6.9)):
        for i, name in enumerate(names, 1):
            y = 18.6 - (i - 1) * 0.95
            net = L.PINOUT.get(name, "NC")
            if name == "GND":
                net = "GND"
            text, col = label(net, name)
            used = net != "NC"
            ax.plot([x], [y], "o", ms=7, mfc="#e0b04a" if used else "#777777", mec="black", mew=0.5)
            pin_name = name.replace("IO", "GPIO ")
            if side == "L":
                ax.text(x + 0.25, y, pin_name, color="white", fontsize=6.5, va="center", ha="left")
                if text:
                    ax.plot([x - 0.15, x - 0.9], [y, y], color=col, lw=2)
                    ax.text(x - 1.0, y, text, color=col, fontsize=8, va="center", ha="right", weight="bold")
            else:
                ax.text(x - 0.25, y, pin_name, color="white", fontsize=6.5, va="center", ha="right")
                if text:
                    ax.plot([x + 0.15, x + 0.9], [y, y], color=col, lw=2)
                    ax.text(x + 1.0, y, text, color=col, fontsize=8, va="center", ha="left", weight="bold")


def draw_table(ax):
    ax.axis("off")
    rows = []
    colors = []
    for net, func, old, dest in FUNCS:
        new = gpio_of(net)
        if old is None:
            change = "NUEVO"
        elif old == new:
            change = "igual"
        else:
            change = "MOVER"
        rows.append([func, "—" if old is None else str(old), str(new), change, dest])
        colors.append(change)
    t = ax.table(cellText=rows, colLabels=["Función", "GPIO antes", "GPIO ahora", "", "Va a"],
                 colWidths=[0.29, 0.14, 0.14, 0.10, 0.33], loc="upper center", cellLoc="left")
    t.auto_set_font_size(False)
    t.set_fontsize(8.2)
    t.scale(1, 1.55)
    for (r, c), cell in t.get_celld().items():
        cell.set_linewidth(0.4)
        if r == 0:
            cell.set_facecolor("#333333")
            cell.get_text().set_color("white")
            cell.get_text().set_weight("bold")
            continue
        ch = colors[r - 1]
        if c in (2, 3):
            cell.get_text().set_weight("bold")
        if ch == "MOVER":
            cell.set_facecolor("#ffe0e0" if c == 3 else "#fff5f5")
        elif ch == "NUEVO":
            cell.set_facecolor("#fff6c8" if c == 3 else "#fffdf0")
        else:
            cell.set_facecolor("#eef7ee" if c == 3 else "white")


NOTES = [
    "1. Recablea TODO antes de subir el firmware nuevo: varios GPIO cambiaron de función.",
    "   Ojo con GPIO4 (antes ENABLE motor 2, ahora RX de la pantalla), GPIO5 (botón AC), GPIO12 (relé SSR) y GPIO14.",
    "2. Los DOS motores son CL42T vía ULN2003 (ánodo común +5V). ENABLE LOW = habilitado. Sin SLEEP.",
    "   Finales: M1 activo en HIGH (NC a GND), M2 activo en LOW (NO a GND). Todos con pull-up interno.",
    "3. Relé SSR: en la placa va GPIO12 -> ULN2003 -> SSR-, con SSR+ a +5V. En pruebas sin ULN2003:",
    "   GPIO12 -> SSR+ y SSR- -> GND (3.3 V, justo en el mínimo de 3 V del relé). Nunca pongas pull-up en GPIO12:",
    "   si está en HIGH al encender, el ESP32 no arranca.",
    "4. GND común: ESP32, ULN2003 (pin 8), buck, botones y finales deben compartir GND.",
    "5. Firmware: platformio run --target upload  ·  Página web: platformio run --target uploadfs",
]


def build():
    fig = plt.figure(figsize=(11, 8.5))
    fig.text(0.5, 0.965, "CORTE DE BOBINAS — Conexiones del ESP32 (firmware nuevo)",
             ha="center", fontsize=15, weight="bold")
    fig.text(0.5, 0.935, "Para recablear el banco de pruebas. Mismos pines que include/config.h "
             "y la placa hardware/pcb.", ha="center", fontsize=9, color="#555")
    draw_esp32(fig.add_axes([0.01, 0.03, 0.40, 0.88]))
    draw_table(fig.add_axes([0.42, 0.30, 0.57, 0.62]))
    ax = fig.add_axes([0.42, 0.02, 0.57, 0.27])
    ax.axis("off")
    ax.text(0, 1, "Notas", fontsize=10, weight="bold", va="top")
    for k, n in enumerate(NOTES):
        ax.text(0, 0.88 - k * 0.105, n, fontsize=7.6, va="top",
                color="#b00000" if k in (0, 1) else "black")
    return fig


def write():
    fig = build()
    with PdfPages(os.path.join(OUT, "conexiones_esp32.pdf")) as pdf:
        pdf.savefig(fig)
    fig.savefig(os.path.join(OUT, "conexiones_esp32.png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write()
    print("conexiones_esp32.pdf / .png en", OUT)
