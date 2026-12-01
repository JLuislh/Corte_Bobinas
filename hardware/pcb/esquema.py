"""Diagrama eléctrico (estilo etiquetas de red) generado desde pcb_layout.py.
Dos pines con la misma etiqueta de red están conectados."""
import pcb_layout as L

NET_COLORS = {"GND": "#333333", "VMOT": "#d62728", "5V": "#ff7f0e", "5V_BUCK": "#ff7f0e",
              "5V_IN": "#ff7f0e", "5V_HMI": "#ff7f0e"}


def net_color(n):
    if n in NET_COLORS:
        return NET_COLORS[n]
    if n in ("DIR1", "STEP1", "EN1", "PUL-", "DIR-", "ENA-"):
        return "#1f77b4"
    if n in ("DIR2", "STEP2", "EN2", "PUL2-", "DIR2-", "ENA2-"):
        return "#2ca02c"
    if n in ("HMI_RX", "HMI_TX"):
        return "#17becf"
    if n in ("SSR", "SSR-"):
        return "#bcbd22"
    if n in ("LIM1", "LIM2", "HOME", "EMERG", "STOP", "START", "BTN_AC"):
        return "#9467bd"
    return "#7f7f7f"


PITCH = 6.0
STUB = 7.0


def _pins(ref):
    return [p for p in L.pads if p.ref == ref and not p.pin.startswith("SJ")]


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Sheet:
    def __init__(self, w, h):
        self.w, self.h, self.o = w, h, []

    def box(self, x, y, w, title, sub, left, right):
        """left/right: lista de (nombre_pin, red)."""
        n = max(len(left), len(right), 1)
        h = n * PITCH + 8
        o = self.o
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fffbe6" stroke="#000" stroke-width="0.4"/>')
        o.append(f'<text x="{x + w / 2}" y="{y - 4.5}" font-size="3.6" font-weight="bold" text-anchor="middle">{_esc(title)}</text>')
        if sub:
            o.append(f'<text x="{x + w / 2}" y="{y - 1.2}" font-size="2.6" fill="#555" text-anchor="middle">{_esc(sub)}</text>')
        for side, pins in (("L", left), ("R", right)):
            for k, (pin, net) in enumerate(pins):
                py = y + 6 + k * PITCH
                if side == "L":
                    x0, x1, tx, anchor, nx, na = x, x - STUB, x + 1.5, "start", x - STUB - 1, "end"
                else:
                    x0, x1, tx, anchor, nx, na = x + w, x + w + STUB, x + w - 1.5, "end", x + w + STUB + 1, "start"
                col = net_color(net) if net else "#bbb"
                o.append(f'<line x1="{x0}" y1="{py}" x2="{x1}" y2="{py}" stroke="#000" stroke-width="0.35"/>')
                o.append(f'<text x="{tx}" y="{py + 1}" font-size="2.7" text-anchor="{anchor}">{_esc(pin)}</text>')
                if net:
                    o.append(f'<circle cx="{x1}" cy="{py}" r="0.7" fill="{col}"/>')
                    o.append(f'<text x="{nx}" y="{py + 1}" font-size="2.8" font-weight="bold" fill="{col}" '
                             f'text-anchor="{na}">{_esc(net)}</text>')
                else:
                    o.append(f'<text x="{nx}" y="{py + 1}" font-size="2.4" fill="#bbb" text-anchor="{na}">nc</text>')
        return h

    def text(self, x, y, s, size=3.0, bold=False, color="#000", anchor="start"):
        fw = ' font-weight="bold"' if bold else ""
        self.o.append(f'<text x="{x}" y="{y}" font-size="{size}"{fw} fill="{color}" '
                      f'text-anchor="{anchor}">{_esc(s)}</text>')

    def save(self, path):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w * 3.2}" height="{self.h * 3.2}" '
                f'viewBox="0 0 {self.w} {self.h}" font-family="Arial, Helvetica, sans-serif">'
                f'<rect width="{self.w}" height="{self.h}" fill="#fff"/>'
                f'<rect x="3" y="3" width="{self.w - 6}" height="{self.h - 6}" fill="none" stroke="#000" stroke-width="0.5"/>')
        with open(path, "w", encoding="utf-8") as f:
            f.write(head + "\n".join(self.o) + "</svg>")


def _net(n):
    return None if n == "NC" else n


def write(path):
    s = Sheet(420, 297)
    s.text(10, 13, "CORTE DE BOBINAS - Diagrama eléctrico", 6, True)
    s.text(10, 19, "Generado desde hardware/pcb/pcb_layout.py — pines iguales a include/config.h. "
                   "Mismo nombre de red = conectado.", 3, color="#555")

    # --- ESP32: sólo pines usados
    pins = {p.label + p.pin: p for p in _pins("U1")}
    left = [(f"{p.label} ({p.pin})", p.net) for p in _pins("U1") if p.pin.startswith("L") and p.net != "NC"]
    right = [(f"{p.label} ({p.pin})", p.net) for p in _pins("U1") if p.pin.startswith("R") and p.net != "NC"]
    s.box(205, 40, 46, "U1  ESP32 DevKitC (38 pines)", "resto de pines sin conectar", left, right)
    del pins

    # --- U5 ULN2003 + CL42T
    ps = {int(p.pin): p for p in _pins("U5")}
    s.box(110, 40, 30, "U5  ULN2003A", "optos de los dos CL42T y relé SSR",
          [(f"{ps[k].label} ({k})", _net(ps[k].net)) for k in (1, 2, 3, 4, 5, 6, 7, 8)],
          [(f"{ps[k].label} ({k})", _net(ps[k].net)) for k in (16, 15, 14, 13, 12, 11, 10, 9)])
    s.box(25, 40, 22, "J1", "hacia CL42T motor 1 y SSR", [],
          [(f"{k + 1}: {p.label}", p.net) for k, p in enumerate(_pins("J1"))])
    for n, (y, sfx) in enumerate(((95, ""), (165, "2"))):
        cl = [("PUL+", "5V_BUCK"), ("PUL-", f"PUL{sfx}-"), ("DIR+", "5V_BUCK"), ("DIR-", f"DIR{sfx}-"),
              ("ENA+", "5V_BUCK"), ("ENA-", f"ENA{sfx}-")]
        s.box(25, y, 22, f"CL42T (motor {n + 1})", "driver externo, fuera de la placa", [], cl)
    s.text(25, 213, "Motor, encoder y fuente de cada", 2.4, color="#555")
    s.text(25, 216.5, "CL42T van directo al driver.", 2.4, color="#555")
    s.box(175, 125, 24, "Relé SSR (externo)", "DC->AC, entrada 3-32 VDC", [("+", "5V_BUCK"), ("-", "SSR-")],
          [("L1/L2", None)])
    s.text(175, 153, "110 VAC: línea -> SSR -> motor AC.", 2.4, color="#c00")
    s.text(175, 156.5, "Nunca pasa por esta placa.", 2.4, color="#c00")

    # --- Borneras
    def jbox(ref, x, y, title):
        ps = _pins(ref)
        left = [(f"{k + 1}: {p.label}", p.net) for k, p in enumerate(ps)]
        s.box(x, y, 22, f"{ref}", title, [], left) if x < 100 else s.box(x, y, 22, ref, title, left, [])

    jbox("J2", 110, 135, "hacia CL42T motor 2")
    jbox("J3", 25, 230, "Entrada 12-24 V")
    jbox("J4", 330, 45, "Finales de carrera")
    jbox("J5", 330, 85, "Botones (a GND)")
    jbox("J6", 330, 125, "Pantalla Nextion (pines de la pantalla)")

    # --- Potencia
    buck = [(p.label, p.net) for p in _pins("U4")]
    s.box(120, 230, 30, "U4  Buck LM2596 (externo)", "por cable, ajustar a 5.1 V",
          [b for b in buck if b[0] in ("IN+", "GND")], [b for b in buck if b[0].startswith("OUT")])
    s.box(205, 230, 16, "D1  1N5819", "Schottky", [("A", "5V_IN")], [("K", "5V")])
    s.text(120, 268, "OUT+, OUT+ ESP y OUT+ HMI: tres cables desde el OUT+ del buck (5V_BUCK = 5V_IN = 5V_HMI).", 2.4, color="#555")

    # --- Notas
    notes = [
        "Motores 1 y 2 = CL42T (lazo cerrado, externos): ESP32 -> ULN2003 -> optos en ánodo común a +5V.",
        "  GPIO en HIGH = opto encendido. EN en HIGH = CL42T deshabilitado.",
        "  El ULN2003 tiene pull-down interno: al arrancar el ESP32 los optos quedan apagados.",
        "  Motor 1: canales 1-3 -> J1.  Motor 2: canales 7/6/5 (DIR/PUL/ENA) -> J2.",
        "  Pulsos por vuelta (PPR) en los DIP de cada CL42T: deben coincidir con config.h.",
        "El GND del ESP32 (L14/R7) se une dentro del módulo. Entradas con pull-up interno.",
        "D1 evita que el USB alimente el buck y viceversa.",
        "Motor AC: botón AC (GPIO5) enciende/apaga; GPIO12 -> ULN2003 canal 4 -> SSR-.",
        "  GPIO12 es pin de arranque: el ULN2003 lo mantiene en LOW, relé apagado al encender.",
        "  El paro de emergencia (botón, web u OTA) siempre apaga el motor AC.",
        "Pantalla Nextion (J6, UART2 a 3.3 V): GPIO4 = RX <- TX pantalla, GPIO15 = TX -> RX pantalla.",
        "  GPIO15 es pin de arranque: en reposo queda en HIGH (su valor por defecto).",
    ]
    s.text(250, 140, "Notas", 3.6, True)
    for k, n in enumerate(notes):
        s.text(250, 147 + k * 5, n, 2.6)
    s.save(path)
