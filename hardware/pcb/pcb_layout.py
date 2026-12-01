"""
Placa "Corte de Bobinas" — una cara, para GRABADO LÁSER (aislamiento por contorno).

UNIDADES: PULGADAS. Rejilla 0.05". VISTA DESDE COMPONENTES (arriba), origen abajo-izquierda.
El cobre está en la cara inferior; aquí se dibuja "en transparencia".

Si cambias pines en include/config.h, actualiza PINOUT y las rutas T(...) y corre:
    hardware/pcb/.venv/Scripts/python.exe hardware/pcb/generar_pcb.py
La verificación (shapely + raster) rechaza la salida si algo queda cortado, en corto o
a menos de 0.03" de otra red.
"""

BOARD_W, BOARD_H = 3.60, 2.60
P = 0.1                         # paso de headers

# ---------------------------------------------------------------- reglas
ISO = 0.030          # canal de aislamiento alrededor de cada red
EDGE = 0.040         # borde sin cobre
GUIDE = 0.024        # agujero guía en cada pad con taladro
SLIVER = 0.012       # cobre flotante más angosto que esto también se quema

W_PWR = 0.060        # VMOT, GND de motor, fases (1–2 A)
W_SIG = 0.040        # señal / lógica (mínimo)

# pads: (diámetro, broca)
PAD_HDR = (0.070, 0.039)    # headers 0.1" (ESP32, ULN2003)
PAD_TB = (0.120, 0.051)     # borneras 0.2"
PAD_WIRE = (0.110, 0.047)   # pads para cable (módulo buck externo)
PAD_DIO = (0.130, 0.059)    # 1N58xx
PAD_CAP = (0.100, 0.039)    # electrolítico
SJ_PAD = 0.060              # puentes de soldadura (sin taladro)
HOLE_MNT = 0.125            # agujeros de montaje

# ---------------------------------------------------------------- posiciones
XL, XR = 1.95, 2.95         # columnas ESP32 (separación 1.0")
ESP_TOP = 2.35              # y de L1/R1
X_TB_L, X_TB_R = 0.30, 3.30 # borneras
X_GND_R = 3.50
X_GND_U = 0.90              # GND que baja entre las columnas del ULN2003
X_5V_L = 0.12               # +5V de los optos por el borde izquierdo
Y_RUN = 0.075               # GND por el borde inferior
ULN_XW, ULN_XE = 0.75, 1.05 # ULN2003 (girado 180°): salidas al oeste, entradas al este
ULN_TOP = 0.90              # y de la fila superior (pines 9 / 8)
D1_X, D1_YK, D1_YA = 1.80, 0.65, 0.95   # D1 vertical, paso 0.3"
ANTENNA_KEEPOUT = (XL + 0.05, 2.20, XR - 0.05, BOARD_H)   # sin cobre bajo la antena


def esp_y(i):
    return round(ESP_TOP - (i - 1) * P, 4)


ESP_LEFT = ["3V3", "EN", "VP", "VN", "IO34", "IO35", "IO32", "IO33", "IO25", "IO26",
            "IO27", "IO14", "IO12", "GND", "IO13", "SD2", "SD3", "CMD", "5V"]
ESP_RIGHT = ["GND", "IO23", "IO22", "TX", "RX", "IO21", "GND", "IO19", "IO18", "IO5",
             "IO17", "IO16", "IO4", "IO0", "IO2", "IO15", "SD1", "SD0", "CLK"]

# ¡Debe coincidir con include/config.h!
PINOUT = {
    "IO32": "DIR1", "IO33": "STEP1", "IO25": "EN1",            # -> ULN2003 -> CL42T motor 1
    "IO26": "DIR2", "IO27": "STEP2", "IO14": "EN2",            # -> ULN2003 -> CL42T motor 2
    "IO23": "LIM1", "IO22": "LIM2",
    "IO19": "HOME", "IO18": "EMERG", "IO17": "STOP", "IO16": "START",
    "IO5": "BTN_AC", "IO12": "SSR",                            # motor AC 110 V (relé SSR)
    "IO4": "HMI_RX", "IO15": "HMI_TX",                         # pantalla Nextion (UART2) -> J6
    "5V": "5V",
}
ESP_GND_USED = {("R", 7)}


class Pad:
    def __init__(self, ref, pin, x, y, size, drill, net, label=None):
        self.ref, self.pin, self.x, self.y = ref, pin, round(x, 4), round(y, 4)
        self.size, self.drill, self.net = size, drill, net
        self.label = label or pin


class Track:
    def __init__(self, net, width, pts):
        self.net, self.width, self.pts = net, width, pts


class Part:
    def __init__(self, ref, value, rect=None, circle=None):
        self.ref, self.value, self.rect, self.circle = ref, value, rect, circle


pads, tracks, parts, holes = [], [], [], []


def T(net, width, *pts):
    tracks.append(Track(net, width, [(round(x, 4), round(y, 4)) for x, y in pts]))


# ================================================================ componentes
# U1 ESP32 DevKitC 38 pines (antena arriba, USB abajo)
for i, name in enumerate(ESP_LEFT, 1):
    net = PINOUT.get(name, "GND" if ("L", i) in ESP_GND_USED else "NC")
    pads.append(Pad("U1", f"L{i}", XL, esp_y(i), *PAD_HDR, net, label=name))
for i, name in enumerate(ESP_RIGHT, 1):
    net = PINOUT.get(name, "GND" if ("R", i) in ESP_GND_USED else "NC")
    pads.append(Pad("U1", f"R{i}", XR, esp_y(i), *PAD_HDR, net, label=name))
parts.append(Part("U1", "ESP32 DevKitC 38p", rect=(XL - 0.05, esp_y(19) - 0.18, XR + 0.05, ESP_TOP + 0.17)))

# U5 ULN2003A DIP-16 girado 180°: columna este = pines 8..1 (arriba->abajo), oeste = 9..16
def uln_xy(pin):
    if pin <= 8:
        return ULN_XE, round(ULN_TOP - (8 - pin) * P, 4)
    return ULN_XW, round(ULN_TOP - (pin - 9) * P, 4)


ULN_NETS = {1: "DIR1", 2: "STEP1", 3: "EN1", 4: "SSR", 5: "EN2", 6: "STEP2", 7: "DIR2", 8: "GND",
            10: "DIR2-", 11: "PUL2-", 12: "ENA2-", 13: "SSR-", 14: "ENA-", 15: "PUL-", 16: "DIR-"}
ULN_NAMES = {**{k: f"{k}B" for k in range(1, 8)}, 8: "GND", 9: "COM",
             **{k: f"{17 - k}C" for k in range(10, 17)}}
for pin in range(1, 17):
    x, y = uln_xy(pin)
    pads.append(Pad("U5", str(pin), x, y, *PAD_HDR, ULN_NETS.get(pin, "NC"), label=ULN_NAMES[pin]))
parts.append(Part("U5", "ULN2003A", rect=(ULN_XW + 0.05, uln_xy(1)[1] - 0.06, ULN_XE - 0.05, ULN_TOP + 0.06)))


def bornera(ref, x, ys, nets, labels, title):
    for k, (y, n, lab) in enumerate(zip(ys, nets, labels), 1):
        pads.append(Pad(ref, str(k), x, y, *PAD_TB, n, label=lab))
    left = x < BOARD_W / 2
    parts.append(Part(ref, title, rect=(x - (0.18 if left else 0.13), min(ys) - 0.1,
                                        x + (0.13 if left else 0.18), max(ys) + 0.1)))


J2_Y = [1.20, 1.40, 1.60, 1.80]
J3_V, J3_G = 2.30, 2.10
J1_Y = [1.00, 0.80, 0.60, 0.40, 0.20]
J4_Y = [2.40, 2.20, 2.00]
J5_Y = [1.80, 1.60, 1.40, 1.20, 1.00, 0.80]
bornera("J2", X_TB_L, J2_Y, ["5V_BUCK", "ENA2-", "PUL2-", "DIR2-"], ["+5V", "ENA-", "PUL-", "DIR-"],
        "CL42T M2")
bornera("J3", X_TB_L, [J3_V, J3_G], ["VMOT", "GND"], ["+V", "GND"], "12-24V")
bornera("J1", X_TB_L, J1_Y, ["5V_BUCK", "SSR-", "ENA-", "PUL-", "DIR-"],
        ["+5V", "SSR-", "ENA-", "PUL-", "DIR-"], "CL42T M1 + SSR")
bornera("J4", X_TB_R, J4_Y, ["LIM1", "LIM2", "GND"], ["LIM1", "LIM2", "GND"], "FINALES")
bornera("J5", X_TB_R, J5_Y, ["GND", "HOME", "EMERG", "BTN_AC", "STOP", "START"],
        ["GND", "HOME", "EMER", "AC", "STOP", "START"], "BOTONES")

# J6: header 4 pines 0.1" para la pantalla Nextion, en el orden de su cable
# (+5V rojo, TX azul, RX amarillo, GND negro). Las etiquetas son los pines DE LA PANTALLA:
# su TX va al RX del ESP32 (GPIO4) y su RX al TX del ESP32 (GPIO15).
J6_Y = [0.62, 0.52, 0.42, 0.32]
for k, (y, n, lab) in enumerate(zip(J6_Y, ["5V_HMI", "HMI_RX", "HMI_TX", "GND"],
                                    ["+5V", "TX", "RX", "GND"]), 1):
    pads.append(Pad("J6", str(k), X_TB_R, y, *PAD_HDR, n, label=lab))
parts.append(Part("J6", "NEXTION", rect=(X_TB_R - 0.05, J6_Y[-1] - 0.06, X_TB_R + 0.05, J6_Y[0] + 0.06)))

# U4: módulo buck LM2596 EXTERNO, conectado por cable.
# En el LM2596 IN- y OUT- son el mismo nodo: basta un solo cable de GND.
# OUT+ lleva TRES cables: uno a "OUT+" (optos de los CL42T y relé SSR, J1/J2 +5V) y otro a
# "OUT+ ESP" (junto a D1) y otro a "OUT+ HMI" (junto a J6, la pantalla consume ~0.5 A).
# En la placa no se pueden unir sin cruzar las entradas del ULN2003.
BUCK = {"IN+": (0.55, J3_V, "VMOT"), "GND": (0.55, J3_G, "GND"),
        "OUT+": (0.55, 1.95, "5V_BUCK"), "OUT+ ESP": (1.50, 0.70, "5V_IN"),
        "OUT+ HMI": (3.17, 0.64, "5V_HMI")}
for name, (x, y, n) in BUCK.items():
    pads.append(Pad("U4", name, x, y, *PAD_WIRE, n, label=name))

# D1 1N5819 vertical (cátodo abajo, hacia el pin 5V del ESP32)
pads.append(Pad("D1", "A", D1_X, D1_YA, *PAD_DIO, "5V_IN", label="A"))
pads.append(Pad("D1", "K", D1_X, D1_YK, *PAD_DIO, "5V", label="K"))
parts.append(Part("D1", "1N5819", rect=(D1_X - 0.05, D1_YK + 0.09, D1_X + 0.05, D1_YA - 0.09)))

holes.extend([(0.15, 2.45), (1.75, 2.48), (3.08, 2.50), (2.60, 0.22)])

# ================================================================ rutas
# ---- GND (red única): J3 -> buck -> baja entre columnas del ULN2003 -> borde inferior -> J4/J5/R7
T("GND", W_PWR, (X_TB_L, J3_G), (X_GND_U, J3_G), (X_GND_U, Y_RUN), (X_GND_R, Y_RUN))
T("GND", W_SIG, (X_GND_R, Y_RUN), (X_GND_R, J5_Y[0]), (X_TB_R, J5_Y[0]))
T("GND", W_SIG, (X_GND_U, ULN_TOP), uln_xy(8))                                # ULN pin 8
T("GND", W_SIG, (XR, esp_y(7)), (3.05, esp_y(7)), (3.10, J5_Y[0]), (X_TB_R, J5_Y[0]))  # R7 -> J5.1
T("GND", W_SIG, (X_TB_R, J5_Y[0]), (X_TB_R, J4_Y[2]))                          # J5.1 -> J4.3

# ---- VMOT: J3 -> buck IN+ (los CL42T toman su propia alimentación)
T("VMOT", W_PWR, (X_TB_L, J3_V), BUCK["IN+"][:2])

# ---- 5V optos: buck OUT+ -> borde izquierdo -> J2 +5V -> J1 +5V
T("5V_BUCK", W_SIG, BUCK["OUT+"][:2], (X_5V_L, 1.95), (X_5V_L, J2_Y[0]), (X_TB_L, J2_Y[0]), (X_TB_L, J1_Y[0]))
# ---- 5V ESP32: buck OUT+ ESP -> D1 -> pin 5V
T("5V_IN", W_SIG, BUCK["OUT+ ESP"][:2], (D1_X - 0.05, D1_YA), (D1_X, D1_YA))
T("5V", W_SIG, (D1_X, D1_YK), (D1_X + 0.10, esp_y(19)), (XL, esp_y(19)))

# ---- Motor 2 (CL42T): ESP32 L10/L11/L12 -> ULN2003 canales 7/6/5 (a 45°) -> J2
for net, li, pin, c in (("DIR2", 10, 7, 0.30), ("STEP2", 11, 6, 0.45), ("EN2", 12, 5, 0.60)):
    x, y = uln_xy(pin)
    ye = esp_y(li)
    T(net, W_SIG, (x, y), (y + c, y), (ye + c, ye), (XL, ye))     # recta, 45° (x - y = c), recta
for net, pin, c, xv, yj in (("ENA2-", 12, 1.30, 0.45, J2_Y[1]), ("PUL2-", 11, 1.40, 0.55, J2_Y[2]),
                            ("DIR2-", 10, 1.50, 0.65, J2_Y[3])):
    x, y = uln_xy(pin)
    T(net, W_SIG, (x, y), (c - y, y), (xv, c - xv), (xv, yj), (X_TB_L, yj))

# ---- Motor 1 (CL42T) y relé SSR: ESP32 -> por dentro del ESP32 -> bajo el USB -> ULN2003 -> J1
# Bajo el ESP32 van a 0.08" entre sí (cabe una pista más bajo el pin 5V); al oeste
# suben a 45° hasta las alturas de los pines del ULN2003.
# (red, pin ESP32, x vertical, y bajo el ESP32, x donde sube, pin ULN2003)
for net, li, xv, yu, xj, pin in (("DIR1", 7, 2.35, 0.20, 1.50, 1), ("STEP1", 8, 2.25, 0.28, 1.60, 2),
                                 ("EN1", 9, 2.15, 0.36, 1.70, 3), ("SSR", 13, 2.05, 0.44, 1.78, 4)):
    x, y = uln_xy(pin)
    T(net, W_SIG, (XL, esp_y(li)), (xv, esp_y(li)), (xv, yu), (xj, yu), (xj - (y - yu), y), (x, y))
T("SSR-", W_SIG, uln_xy(13), (0.65, uln_xy(13)[1]), (0.40, 0.75), (X_TB_L, J1_Y[1]))
T("ENA-", W_SIG, uln_xy(14), (0.60, uln_xy(14)[1]), (0.40, J1_Y[2]), (X_TB_L, J1_Y[2]))
T("PUL-", W_SIG, uln_xy(15), (0.55, uln_xy(15)[1]), (0.45, J1_Y[3]), (X_TB_L, J1_Y[3]))
T("DIR-", W_SIG, uln_xy(16), (X_TB_L, J1_Y[4]))

# ---- Entradas: columna derecha ESP32 -> J4 / J5 (tramos a 45°)
T("LIM1", W_SIG, (XR, esp_y(2)), (3.10, esp_y(2)), (3.25, J4_Y[0]), (X_TB_R, J4_Y[0]))
T("LIM2", W_SIG, (XR, esp_y(3)), (X_TB_R, J4_Y[1]))
T("HOME", W_SIG, (XR, esp_y(8)), (3.15, esp_y(8)), (3.20, J5_Y[1]), (X_TB_R, J5_Y[1]))
T("EMERG", W_SIG, (XR, esp_y(9)), (3.05, esp_y(9)), (3.20, J5_Y[2]), (X_TB_R, J5_Y[2]))
# AC (R10) entra a 45° directo a J5.4; STOP y START bajan por x = 3.18 / 3.11 (paso 0.07").
T("BTN_AC", W_SIG, (XR, esp_y(10)), (3.05, esp_y(10)), (X_TB_R, J5_Y[3]))
T("STOP", W_SIG, (XR, esp_y(11)), (3.05, esp_y(11)), (3.18, 1.22), (3.18, J5_Y[4]), (X_TB_R, J5_Y[4]))
T("START", W_SIG, (XR, esp_y(12)), (3.05, esp_y(12)), (3.11, 1.19), (3.11, J5_Y[5]), (X_TB_R, J5_Y[5]))

# ---- Pantalla Nextion (J6): RX baja pegado a la columna derecha y pasa bajo J5.6;
#      TX sale hacia DENTRO del ESP32 (entre sus filas), baja y pasa bajo R19.
T("HMI_RX", W_SIG, (XR, esp_y(13)), (3.04, esp_y(13)), (3.04, J6_Y[1]), (X_TB_R, J6_Y[1]))
T("HMI_TX", W_SIG, (XR, esp_y(16)), (2.86, esp_y(16)), (2.86, J6_Y[2]), (X_TB_R, J6_Y[2]))
T("5V_HMI", W_SIG, BUCK["OUT+ HMI"][:2], (X_TB_R, J6_Y[0]))
T("GND", W_SIG, (X_TB_R, J6_Y[3]), (X_TB_R, Y_RUN))

# Texto grabado en el cobre flotante (se lee desde el lado del cobre)
COPPER_TEXT = ("CORTE BOBINAS V4", 0.40, 2.44, 0.075)   # texto, x, y, alto (vista componentes)
