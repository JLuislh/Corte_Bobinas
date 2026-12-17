"""
Placa "Corte de Bobinas" V5 — una cara, para GRABADO LÁSER (aislamiento por contorno).

UNIDADES: PULGADAS. VISTA DESDE COMPONENTES (arriba), origen abajo-izquierda.
El cobre está en la cara inferior; aquí se dibuja "en transparencia".

Si cambias pines en include/config.h, actualiza PINOUT y las rutas T(...) y corre:
    hardware/pcb/.venv/Scripts/python.exe hardware/pcb/generar_pcb.py
La verificación (shapely + raster) rechaza la salida si algo queda cortado, en corto o
a menos de 0.03" de otra red.

Distribución (una cara, sin puentes):
  - Arriba: ULN2803 a la izquierda del ESP32, sus canales en el MISMO orden que los pines del
    ESP32 -> las 7 señales van rectas. Borneras de los drivers a la izquierda, entradas a la derecha.
  - Abajo: módulo LM2596 SOBRE la placa (IN a la izquierda junto a J3, OUT a la derecha), corrido
    a la izquierda para no estorbar al conector USB del ESP32.
  - GND recorre el borde exterior (abajo, izquierda hasta el ULN2803, derecha hasta J4) y 5V va
    por dentro (banda sobre el módulo -> borde izquierdo a J1/J2/J7, -> D1 -> ESP32, -> J6).
"""

BOARD_W, BOARD_H = 3.81, 3.55
P = 0.1                         # paso de headers

# ---------------------------------------------------------------- reglas
ISO = 0.030          # canal de aislamiento alrededor de cada red
EDGE = 0.040         # borde sin cobre
GUIDE = 0.024        # agujero guía en cada pad con taladro
SLIVER = 0.012       # cobre flotante más angosto que esto también se quema

W_PWR = 0.060        # 24 V, 5 V principal, GND (hasta ~1.5 A)
W_SIG = 0.040        # señal / lógica (mínimo)
LANE = 0.075         # separación entre carriles paralelos de señal (0.04 + 0.03 + margen)

# pads: (diámetro, broca)
PAD_HDR = (0.070, 0.039)    # headers 0.1" (ESP32, ULN2803, J6)
PAD_TB = (0.120, 0.051)     # borneras 0.2"
PAD_MOD = (0.130, 0.051)    # pines del módulo LM2596 (header 0.025" cuadrado o alambre)
PAD_DIO = (0.130, 0.059)    # 1N58xx
HOLE_MNT = 0.125            # agujeros de montaje

# ---------------------------------------------------------------- posiciones
XL, XR = 2.00, 2.90         # columnas ESP32 (separación 0.9" = 22.86 mm)
ESP_TOP = 3.25              # y de L1/R1
X_TB_L, X_TB_R = 0.30, 3.60 # borneras
X_GND_L = 0.075             # GND por el borde izquierdo (exterior)
X_5V_L = 0.16               # 5V de los optos por el borde izquierdo (interior, ~0.1 A)
X_GND_R = 3.73              # GND por el borde derecho
Y_RUN = 0.075               # GND por el borde inferior
Y_TOP = 3.43                # GND por el borde superior (hasta el ULN2803)
Y_5V = 1.05                 # banda de 5V sobre el módulo
ULN_XW, ULN_XE = 0.85, 1.15 # ULN2803 (girado 180°): salidas al oeste, entradas al este
D1_X, D1_YK, D1_YA = 1.70, 1.45, 1.15   # D1 vertical, paso 0.3", cátodo arriba (hacia el 5V del ESP32)
ANTENNA_KEEPOUT = (XL + 0.05, ESP_TOP - 0.15, XR - 0.05, BOARD_H)   # sin cobre bajo la antena

# Módulo LM2596S (el azul de ~43 x 21 mm). Centros de sus 4 agujeros, MEDIR antes de grabar:
# MOD_DX = de IN+ a OUT+ (a lo largo), MOD_DY = de IN+ a IN- (a lo ancho).
MOD_DX, MOD_DY = 1.55, 0.65
MOD_X, MOD_Y = 0.55, 0.20   # agujero IN- (abajo-izquierda)
MOD_W, MOD_H = 1.69, 0.83   # contorno del módulo (solo para el dibujo de montaje)


def esp_y(i):
    return round(ESP_TOP - (i - 1) * P, 4)


ESP_LEFT = ["3V3", "EN", "VP", "VN", "IO34", "IO35", "IO32", "IO33", "IO25", "IO26",
            "IO27", "IO14", "IO12", "GND", "IO13", "SD2", "SD3", "CMD", "5V"]
ESP_RIGHT = ["GND", "IO23", "IO22", "TX", "RX", "IO21", "GND", "IO19", "IO18", "IO5",
             "IO17", "IO16", "IO4", "IO0", "IO2", "IO15", "SD1", "SD0", "CLK"]

# ¡Debe coincidir con include/config.h!
PINOUT = {
    "IO32": "DIR1", "IO33": "STEP1", "IO25": "EN1",            # -> ULN2803 -> CL42T motor 1
    "IO26": "DIR2", "IO27": "STEP2", "IO14": "EN2",            # -> ULN2803 -> CL42T motor 2
    "IO12": "SSR",                                             # -> ULN2803 -> relé SSR (motor AC)
    "IO23": "LIM1", "IO22": "LIM2",
    "IO19": "HOME", "IO18": "EMERG", "IO17": "STOP", "IO16": "START", "IO5": "BTN_AC",
    "IO4": "HMI_RX", "IO15": "HMI_TX",                         # pantalla Nextion (UART2) -> J6
    "5V": "5V_ESP",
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
# U1 ESP32 38 pines, filas a 0.9" (antena arriba, USB abajo)
for i, name in enumerate(ESP_LEFT, 1):
    net = PINOUT.get(name, "GND" if ("L", i) in ESP_GND_USED else "NC")
    pads.append(Pad("U1", f"L{i}", XL, esp_y(i), *PAD_HDR, net, label=name))
for i, name in enumerate(ESP_RIGHT, 1):
    net = PINOUT.get(name, "GND" if ("R", i) in ESP_GND_USED else "NC")
    pads.append(Pad("U1", f"R{i}", XR, esp_y(i), *PAD_HDR, net, label=name))
parts.append(Part("U1", "ESP32 38p (0.9\")", rect=(XL - 0.05, esp_y(19) - 0.18, XR + 0.05, ESP_TOP + 0.17)))


# U5 ULN2803A DIP-18 girado 180° (pin 1 abajo a la derecha):
#   columna este (entradas) de arriba abajo = pines 9 (GND), 8, 7, ..., 1
#   columna oeste (salidas) de arriba abajo = pines 10 (COM), 11, 12, ..., 18
# El pin 9 queda a la altura de L6 del ESP32: las entradas 8..2 quedan a la altura de L7..L13.
ULN_TOP = esp_y(6)


def uln_xy(pin):
    if pin <= 9:
        return ULN_XE, round(ULN_TOP - (9 - pin) * P, 4)
    return ULN_XW, round(ULN_TOP - (pin - 10) * P, 4)


# Canal = (entrada, salida 19 - entrada). Mismo orden que el ESP32: L7 DIR1 ... L13 SSR.
ULN_CH = [("DIR1", 8, "DIR-"), ("STEP1", 7, "PUL-"), ("EN1", 6, "ENA-"),
          ("DIR2", 5, "DIR2-"), ("STEP2", 4, "PUL2-"), ("EN2", 3, "ENA2-"), ("SSR", 2, "SSR-")]
ULN_NETS = {9: "GND"}
for net, pin, out in ULN_CH:
    ULN_NETS[pin] = net
    ULN_NETS[19 - pin] = out
ULN_NAMES = {**{k: f"{k}B" for k in range(1, 9)}, 9: "GND", 10: "COM",
             **{k: f"{19 - k}C" for k in range(11, 19)}}
for pin in range(1, 19):
    x, y = uln_xy(pin)
    pads.append(Pad("U5", str(pin), x, y, *PAD_HDR, ULN_NETS.get(pin, "NC"), label=ULN_NAMES[pin]))
parts.append(Part("U5", "ULN2803A", rect=(ULN_XW + 0.05, uln_xy(1)[1] - 0.06, ULN_XE - 0.05, ULN_TOP + 0.06)))


def bornera(ref, x, ys, nets, labels, title):
    for k, (y, n, lab) in enumerate(zip(ys, nets, labels), 1):
        pads.append(Pad(ref, str(k), x, y, *PAD_TB, n, label=lab))
    left = x < BOARD_W / 2
    parts.append(Part(ref, title, rect=(x - (0.18 if left else 0.13), min(ys) - 0.1,
                                        x + (0.13 if left else 0.18), max(ys) + 0.1)))


# Izquierda, de arriba abajo, en el orden de las salidas del ULN2803 (+5V de cada uno arriba)
J1_Y = [3.20, 3.00, 2.80, 2.60]
J2_Y = [2.40, 2.20, 2.00, 1.80]
J7_Y = [1.60, 1.40]
J3_V, J3_G = 0.75, 0.55
bornera("J1", X_TB_L, J1_Y, ["5V", "DIR-", "PUL-", "ENA-"], ["+5V", "DIR-", "PUL-", "ENA-"], "CL42T M1")
bornera("J2", X_TB_L, J2_Y, ["5V", "DIR2-", "PUL2-", "ENA2-"], ["+5V", "DIR-", "PUL-", "ENA-"], "CL42T M2")
bornera("J7", X_TB_L, J7_Y, ["5V", "SSR-"], ["SSR+", "SSR-"], "RELÉ SSR")
bornera("J3", X_TB_L, [J3_V, J3_G], ["VMOT", "GND"], ["+24V", "GND"], "24V")

# Derecha, de arriba abajo, en el orden de los pines del ESP32
J4_Y = [3.30, 3.10, 2.90]
J5_Y = [2.70, 2.50, 2.30, 2.10, 1.90, 1.70]
bornera("J4", X_TB_R, J4_Y, ["LIM1", "LIM2", "GND"], ["LIM1", "LIM2", "GND"], "FINALES")
bornera("J5", X_TB_R, J5_Y, ["GND", "HOME", "EMERG", "BTN_AC", "STOP", "START"],
        ["GND", "HOME", "EMER", "AC", "STOP", "START"], "BOTONES")

# J6: header 4 pines 0.1" para la pantalla Nextion. Las etiquetas son los pines DE LA PANTALLA:
# su TX va al RX del ESP32 (GPIO4) y su RX al TX del ESP32 (GPIO15).
# De arriba abajo: GND, TX, RX, +5V (el cable de la pantalla, rojo-azul-amarillo-negro, al revés).
J6_Y = [1.50, 1.40, 1.30, 1.20]
for k, (y, n, lab) in enumerate(zip(J6_Y, ["GND", "HMI_RX", "HMI_TX", "5V"],
                                    ["GND", "TX", "RX", "+5V"]), 1):
    pads.append(Pad("J6", str(k), X_TB_R, y, *PAD_HDR, n, label=lab))
parts.append(Part("J6", "NEXTION", rect=(X_TB_R - 0.05, J6_Y[-1] - 0.06, X_TB_R + 0.05, J6_Y[0] + 0.06)))

# U4: módulo LM2596S montado sobre la placa (componentes hacia arriba, con pines de 0.1"
# o alambre). IN- y OUT- son el mismo nodo dentro del módulo; aquí también van unidos por GND.
MOD = {"IN+": (MOD_X, MOD_Y + MOD_DY, "VMOT"), "IN-": (MOD_X, MOD_Y, "GND"),
       "OUT+": (MOD_X + MOD_DX, MOD_Y + MOD_DY, "5V"), "OUT-": (MOD_X + MOD_DX, MOD_Y, "GND")}
for name, (x, y, n) in MOD.items():
    pads.append(Pad("U4", name, x, y, *PAD_MOD, n, label=name))
_mx = (MOD_W - MOD_DX) / 2
_my = (MOD_H - MOD_DY) / 2
parts.append(Part("U4", "LM2596S", rect=(MOD_X - _mx, MOD_Y - _my, MOD_X + MOD_DX + _mx, MOD_Y + MOD_DY + _my)))

# D1 1N5819 vertical (cátodo arriba, hacia el pin 5V del ESP32): el USB no alimenta los 5V de la placa
pads.append(Pad("D1", "A", D1_X, D1_YA, *PAD_DIO, "5V", label="A"))
pads.append(Pad("D1", "K", D1_X, D1_YK, *PAD_DIO, "5V_ESP", label="K"))
parts.append(Part("D1", "1N5819", rect=(D1_X - 0.05, D1_YA + 0.09, D1_X + 0.05, D1_YK - 0.09)))

holes.extend([(0.35, 0.25), (3.20, 0.50), (1.55, 3.20), (3.30, 3.44)])

# ================================================================ rutas
# ---- 24 V: J3 -> IN+ del módulo
T("VMOT", W_PWR, (X_TB_L, J3_V), MOD["IN+"][:2])

# ---- GND por el borde: inferior (J3, IN-, OUT-) -> izquierdo -> superior -> ULN2803 pin 9
#      y -> derecho (J6, J5, J4). El ESP32 se une por R7 -> J5.1.
T("GND", W_PWR, (X_GND_L, Y_TOP), (X_GND_L, Y_RUN), (X_GND_R, Y_RUN), (X_GND_R, J4_Y[2]))
T("GND", W_SIG, (X_GND_L, Y_TOP), (ULN_XE, Y_TOP), uln_xy(9))
T("GND", W_PWR, (X_TB_L, J3_G), (X_GND_L, J3_G))
T("GND", W_PWR, MOD["IN-"][:2], (MOD_X, Y_RUN))
T("GND", W_PWR, MOD["OUT-"][:2], (MOD_X + MOD_DX, Y_RUN))
for y in (J6_Y[0], J5_Y[0], J4_Y[2]):
    T("GND", W_SIG, (X_TB_R, y), (X_GND_R, y))

# ---- 5V: OUT+ -> banda -> borde izquierdo (J7, J2, J1) / D1 / J6
T("5V", W_PWR, MOD["OUT+"][:2], (MOD_X + MOD_DX, Y_5V))
T("5V", W_SIG, (X_5V_L, J1_Y[0]), (X_5V_L, Y_5V), (X_TB_L, Y_5V))
T("5V", W_PWR, (X_TB_L, Y_5V), (X_TB_R, Y_5V), (X_TB_R, J6_Y[3]))
for y in (J1_Y[0], J2_Y[0], J7_Y[0]):
    T("5V", W_SIG, (X_5V_L, y), (X_TB_L, y))
T("5V", W_PWR, (D1_X, Y_5V), (D1_X, D1_YA))
T("5V_ESP", W_SIG, (D1_X, D1_YK), (XL, esp_y(19)))

# ---- ESP32 -> ULN2803: rectas (mismo orden y misma altura)
for net, pin, _ in ULN_CH:
    x, y = uln_xy(pin)
    T(net, W_SIG, (XL, y), (x, y))

# ---- ULN2803 -> borneras izquierdas. Carriles verticales: el que sale más arriba y sube
#      (o más abajo y baja) va más pegado al ULN2803, así no se cruzan.
LANE0 = ULN_XW - 0.10
dest = {"DIR-": J1_Y[1], "PUL-": J1_Y[2], "ENA-": J1_Y[3],
        "DIR2-": J2_Y[1], "PUL2-": J2_Y[2], "ENA2-": J2_Y[3], "SSR-": J7_Y[1]}
outs = [(out, uln_xy(19 - pin)[1]) for _, pin, out in ULN_CH]
up = [o for o in outs if dest[o[0]] > o[1]]                  # de arriba abajo
down = [o for o in outs if dest[o[0]] <= o[1]][::-1]         # de abajo arriba
for group in (up, down):
    for k, (out, y) in enumerate(group):
        xl = LANE0 - k * LANE
        T(out, W_SIG, (ULN_XW, y), (xl, y), (xl, dest[out]), (X_TB_L, dest[out]))

# ---- ESP32 (columna derecha) -> J4 / J5 / J6, con el mismo esquema de carriles
RLANE0 = XR + 0.125
right = [("LIM1", 2, J4_Y[0]), ("LIM2", 3, J4_Y[1]), ("GND", 7, J5_Y[0]),
         ("HOME", 8, J5_Y[1]), ("EMERG", 9, J5_Y[2]), ("BTN_AC", 10, J5_Y[3]),
         ("STOP", 11, J5_Y[4]), ("START", 12, J5_Y[5]),
         ("HMI_RX", 13, J6_Y[1]), ("HMI_TX", 16, J6_Y[2])]
r_up = [r for r in right if r[2] > esp_y(r[1])]                       # de arriba abajo
r_down = [r for r in right if r[2] <= esp_y(r[1])][::-1]              # de abajo arriba
for group in (r_up, r_down):
    for k, (net, i, yd) in enumerate(group):
        xl = RLANE0 + k * LANE
        T(net, W_SIG, (XR, esp_y(i)), (xl, esp_y(i)), (xl, yd), (X_TB_R, yd))

# Texto grabado en el cobre flotante (se lee desde el lado del cobre)
COPPER_TEXT = ("CORTE BOBINAS V5", 2.30, 0.78, 0.075)   # texto, x, y, alto (vista componentes)
