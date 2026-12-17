"""
Pantallas de la Nextion NX8048P070 (800x480) para "Corte de Bobinas".

Genera, desde UNA sola definición (abajo):
  salida/<página>.png      fondo normal (botones sueltos)
  salida/<página>_on.png   fondo con todos los botones presionados
  salida/vista_previa.png  las tres páginas juntas
  GUIA.md                  paso a paso para Nextion Editor: cada objeto con x, y, w, h,
                           atributos y código de eventos

En Nextion Editor los botones van con sta = "crop image": muestran el recorte de
<página>.png en reposo y el de <página>_on.png al presionarlos. Los textos que escribe el
ESP32 recortan el fondo normal. Así todo el aspecto vive en las imágenes.

Uso (no hay Python del sistema; sirve el venv de la PCB):
    hardware/pcb/.venv/Scripts/python.exe hmi/generar_pantallas.py

Los nombres de páginas y de objetos tienen que coincidir con src/hmi.cpp.
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "salida")
W, H = 800, 480

FONT_BOLD = "C:/Windows/Fonts/arialbd.ttf"
FONT_REG = "C:/Windows/Fonts/arial.ttf"

# ---------------------------------------------------------------- estilo
BG = (22, 26, 31)
PANEL = (38, 44, 52)
FIELD = (10, 12, 15)
TXT = (236, 239, 243)
MUTED = (150, 160, 172)
AMBER = (255, 196, 40)
COLORS = {
    "verde": (40, 150, 72), "naranja": (222, 132, 24), "rojo": (200, 36, 36),
    "azul": (30, 108, 182), "morado": (120, 72, 178), "gris": (70, 82, 96),
}

# Fuentes que hay que crear en Nextion (Tools > Font Generator), en este orden
NEXTION_FONTS = [(0, 24, "textos y avisos"), (1, 32, "campos y estado"), (2, 48, "posición en main")]


def rgb565(c):
    r, g, b = c
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def cmd(s):
    return f'prints "{s}",0\nprinth 0A'


# ---------------------------------------------------------------- modelo
class Button:
    def __init__(self, name, label, x, y, w, h, color, release=None, press=None):
        self.name, self.label, self.color = name, label, color
        self.x, self.y, self.w, self.h = x, y, w, h
        self.release, self.press = release, press


class Text:
    def __init__(self, name, x, y, w, h, font, init="", maxl=24, color=TXT, keyboard=False,
                 glob=False, xcen=1, field=True):
        self.name, self.font, self.init, self.maxl, self.color = name, font, init, maxl, color
        self.x, self.y, self.w, self.h = x, y, w, h
        self.keyboard, self.glob, self.xcen, self.field = keyboard, glob, xcen, field


class Page:
    def __init__(self, name, pid, title, postinit=None):
        self.name, self.id, self.title, self.postinit = name, pid, title, postinit
        self.buttons, self.texts, self.labels, self.panels, self.timers = [], [], [], [], []

    @property
    def pic(self):
        return self.id * 2           # imágenes importadas en orden: main, main_on, manual, ...

    @property
    def pic_on(self):
        return self.id * 2 + 1


# ================================================================ main
main = Page("main", 0, "CORTE DE BOBINAS", postinit=(
    "if(arrancado==0)\n{\n  arrancado=1\n  " + cmd("HELLO").replace("\n", "\n  ") + "\n}\n" + cmd("PAGE main")))
main.texts += [
    Text("tEstado", 330, 10, 450, 44, 1, "LISTO", color=AMBER),
    Text("tPos1", 40, 112, 330, 84, 2, "0.0000"),
    Text("tPos2", 430, 112, 330, 84, 2, "0.0000"),
    Text("tMsg", 20, 222, 560, 34, 0, "", field=False, xcen=0, color=AMBER),
    Text("tAC", 640, 222, 140, 34, 0, "APAGADO"),
]
main.panels += [(20, 70, 370, 140), (410, 70, 370, 140), (20, 218, 560, 42), (590, 218, 190, 42)]
main.labels += [(40, 78, "MOTOR 1  (pulg)", 22, MUTED), (430, 78, "MOTOR 2  (pulg)", 22, MUTED),
                (600, 228, "AC:", 22, MUTED)]
main.buttons += [
    Button("bStart", "START", 20, 272, 245, 92, "verde", release=cmd("START")),
    Button("bStop", "STOP", 277, 272, 245, 92, "naranja", release=cmd("STOP")),
    Button("bHome", "HOME", 534, 272, 246, 92, "azul", release=cmd("HOME")),
    Button("bManual", "MANUAL", 20, 376, 150, 92, "gris", release="page manual"),
    Button("bAjustes", "AJUSTES", 180, 376, 150, 92, "gris", release="page ajustes"),
    Button("bAC", "MOTOR AC", 340, 376, 200, 92, "morado", release=cmd("AC")),
    Button("bEstop", "PARO DE\nEMERGENCIA", 552, 376, 228, 92, "rojo", press=cmd("ESTOP")),
]

# ================================================================ manual
manual = Page("manual", 1, "MOVIMIENTO MANUAL", postinit=cmd("PAGE manual"))
manual.buttons.append(Button("bVolver", "VOLVER", 640, 8, 145, 48, "gris", release="page main"))
for m, x0 in ((1, 20), (2, 410)):
    manual.panels.append((x0, 68, 370, 66))
    manual.labels.append((x0 + 14, 88, f"MOTOR {m}", 26, MUTED))
    manual.texts.append(Text(f"tPos{m}", x0 + 150, 74, 210, 54, 1, "0.0000"))
    manual.timers.append((f"tmJog{m}", 200, cmd(f"K{m}")))
    manual.buttons += [
        Button(f"b{m}Atras", "<<  ATRÁS", x0, 146, 180, 104, "azul",
               press=cmd(f"J{m}B") + f"\ntmJog{m}.en=1", release=f"tmJog{m}.en=0\n" + cmd(f"J{m}S")),
        Button(f"b{m}Adelante", "ADELANTE  >>", x0 + 190, 146, 180, 104, "azul",
               press=cmd(f"J{m}F") + f"\ntmJog{m}.en=1", release=f"tmJog{m}.en=0\n" + cmd(f"J{m}S")),
        Button(f"b{m}Menos", "-  PASO", x0, 266, 120, 80, "gris",
               release=f'prints "MOV{m} -",0\nprints tPaso{m}.txt,0\nprinth 0A'),
        Button(f"b{m}Mas", "+  PASO", x0 + 250, 266, 120, 80, "gris",
               release=f'prints "MOV{m} ",0\nprints tPaso{m}.txt,0\nprinth 0A'),
        Button(f"bHome{m}", f"HOME MOTOR {m}", x0, 360, 370, 62, "azul", release=cmd(f"HOME{m}")),
    ]
    manual.texts.append(Text(f"tPaso{m}", x0 + 128, 278, 114, 56, 1, "0.100", maxl=8,
                             keyboard=True, glob=True))
    manual.labels.append((x0 + 145, 250, "paso (pulg)", 15, MUTED))
manual.panels.append((20, 432, 760, 40))
manual.texts.append(Text("tMsg", 30, 435, 740, 34, 0, "", field=False, xcen=0, color=AMBER))

# ================================================================ ajustes
ajustes = Page("ajustes", 2, "AJUSTES")
ajustes.buttons.append(Button("bVolver", "VOLVER", 640, 8, 145, 48, "gris", release="page main"))
ajustes.texts.append(Text("tMsg", 250, 12, 380, 40, 0, "", field=False, xcen=0, color=AMBER, glob=True))
ajustes.labels += [(330, 70, "MOTOR 1", 24, MUTED), (580, 70, "MOTOR 2", 24, MUTED)]
ROWS = [("D", "Distancia (pulg)", "0.5000"), ("R", "Retroceso (pulg)", "0.0000"),
        ("V", "Velocidad (µs)", "400"), ("PI", "Pausa al inicio (ms)", "0"),
        ("PF", "Pausa al final (ms)", "0")]
FINE = ("D", "R")      # en pulgadas: con botones - / + de media milésima a los lados
STEP_IN = "0.0005"
for i, (k, label, init) in enumerate(ROWS):
    y = 100 + i * 56
    ajustes.panels.append((20, y, 760, 50))
    ajustes.labels.append((34, y + 13, label, 22, TXT))
    for m, x in ((1, 290), (2, 540)):
        if k in FINE:
            # El ESP32 suma (la Nextion no tiene decimales), guarda y reenvía el campo
            ajustes.buttons += [
                Button(f"b{k}{m}Menos", "−", x, y, 52, 50, "gris", release=cmd(f"ADJ {k}{m} -{STEP_IN}")),
                Button(f"b{k}{m}Mas", "+", x + 178, y, 52, 50, "gris", release=cmd(f"ADJ {k}{m} {STEP_IN}")),
            ]
            ajustes.texts.append(Text(f"t{k}{m}", x + 56, y + 4, 118, 42, 1, init, maxl=8,
                                      keyboard=True, glob=True))
        else:
            ajustes.texts.append(Text(f"t{k}{m}", x, y + 4, 230, 42, 1, init, maxl=8,
                                      keyboard=True, glob=True))

SET_LINE = []
for m in (1, 2):
    for k, _, _ in ROWS:
        sep = "SET " if not SET_LINE else " "
        SET_LINE.append(f'prints "{sep}{k}{m}=",0\nprints t{k}{m}.txt,0')
ajustes.buttons += [
    Button("bGuardar", "GUARDAR", 20, 388, 180, 84, "verde", release="\n".join(SET_LINE) + "\nprinth 0A"),
    Button("bDescartar", "DESCARTAR", 210, 388, 170, 84, "gris", release=cmd("PAGE ajustes")),
]
ajustes.labels += [(392, 398, "Guardar", 20, MUTED), (392, 440, "Cargar", 20, MUTED)]
for n in (1, 2, 3):
    x = 470 + (n - 1) * 105
    ajustes.buttons += [
        Button(f"bMemG{n}", f"MEM {n}", x, 388, 98, 38, "morado", release=cmd(f"SAVE {n}")),
        Button(f"bMemC{n}", f"MEM {n}", x, 432, 98, 38, "azul", release=cmd(f"LOAD {n}")),
    ]

PAGES = [main, manual, ajustes]


# ================================================================ dibujo
def font(size, bold=True):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def fit_font(d, text, w, h, start):
    size = start
    while size > 12:
        f = font(size)
        b = d.multiline_textbbox((0, 0), text, font=f, align="center", spacing=4)
        if b[2] - b[0] <= w - 16 and b[3] - b[1] <= h - 12:
            return f
        size -= 2
    return font(12)


def draw_page(p, pressed):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # cabecera
    d.rectangle((0, 0, W, 64), fill=(14, 17, 21))
    d.text((20, 18), p.title, font=font(26), fill=TXT)
    for x, y, w, h in p.panels:
        d.rounded_rectangle((x, y, x + w - 1, y + h - 1), 10, fill=PANEL)
    for x, y, text, size, color in p.labels:
        d.text((x, y), text, font=font(size, bold=size >= 22), fill=color)
    for t in p.texts:
        if t.field:
            d.rounded_rectangle((t.x, t.y, t.x + t.w - 1, t.y + t.h - 1), 8, fill=FIELD,
                                outline=(70, 80, 92) if t.keyboard else None, width=2)
    for b in p.buttons:
        base = COLORS[b.color]
        c = shade(base, 0.6) if pressed else base
        r = (b.x, b.y, b.x + b.w - 1, b.y + b.h - 1)
        d.rounded_rectangle(r, 12, fill=c)
        if not pressed:   # borde inferior en relieve
            d.rounded_rectangle((r[0], r[3] - 8, r[2], r[3]), 8, fill=shade(base, 0.7))
            d.rounded_rectangle((r[0], r[1], r[2], r[3] - 5), 12, fill=base)
        f = fit_font(d, b.label, b.w, b.h, 30 if b.h >= 80 else 22)
        off = 3 if pressed else 0
        d.multiline_text((b.x + b.w / 2 + off, b.y + b.h / 2 + off - (0 if pressed else 2)), b.label,
                         font=f, fill=TXT if not pressed else shade(TXT, 0.85), anchor="mm",
                         align="center", spacing=4)
    return img


def check_overlaps(p):
    objs = [(b.name, b.x, b.y, b.w, b.h) for b in p.buttons] + [(t.name, t.x, t.y, t.w, t.h) for t in p.texts]
    for i, a in enumerate(objs):
        assert a[1] >= 0 and a[2] >= 0 and a[1] + a[3] <= W and a[2] + a[4] <= H, f"{p.name}.{a[0]} fuera"
        for b in objs[i + 1:]:
            if a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]:
                raise SystemExit(f"{p.name}: {a[0]} se encima con {b[0]}")


# ================================================================ guía
def code_block(s):
    return "```\n" + s + "\n```"


def write_guide(path):
    L = []
    a = L.append
    a("# Guía para Nextion Editor (generada)\n")
    a("> Archivo generado por `hmi/generar_pantallas.py`. No lo edites a mano: cambia el script "
      "y vuelve a correrlo. El protocolo está en [docs/nextion.md](../docs/nextion.md).\n")
    a("## 1. Proyecto nuevo\n")
    a("1. **File → New**, guarda como `hmi/corte_bobinas.HMI`.")
    a("2. Dispositivo: pestaña **Intelligent**, modelo **NX8048P070_011**. "
      "Display: **0° (horizontal)**, Character encoding: **iso-8859-1**.")
    a("3. Ya viene la página `page0`: renómbrala `main` (atributo `objname`). "
      "Agrega dos páginas más y nómbralas `manual` y `ajustes`, en ese orden (ids 0, 1, 2).\n")
    a("## 2. Fuentes\n")
    a("**Tools → Font Generator**, fuente **Arial**, *Bold*, código **iso-8859-1**. Crea estas, "
      "y agrégalas al proyecto **en este orden** para que tengan estos ids:\n")
    a("| id | Alto | Para |\n|---|---|---|")
    for fid, hgt, use in NEXTION_FONTS:
        a(f"| {fid} | {hgt} | {use} |")
    a("\n## 3. Imágenes\n")
    a("En el panel **Picture** (abajo a la izquierda) pulsa **+** y agrega desde `hmi/salida/`, "
      "**en este orden** (el id debe quedar como en la tabla):\n")
    a("| id | Archivo |\n|---|---|")
    for p in PAGES:
        a(f"| {p.pic} | `{p.name}.png` |")
        a(f"| {p.pic_on} | `{p.name}_on.png` |")
    a("\n## 4. Program.s\n")
    a("En la pestaña **Program.s**, deja así el contenido:\n")
    a(code_block("int sys0=0,sys1=0,sys2=0\nint arrancado=0\nbaud=115200\npage 0"))
    a("\n## 5. Páginas\n")
    a("### Dónde va cada cosa en Nextion Editor\n")
    a("| Zona del editor | Para qué |\n|---|---|")
    a("| **Toolbox** (izquierda) | Clic en **Button**, **Text** o **Timer** agrega ese objeto a la página abierta |")
    a("| **Page** (derecha, arriba) | Lista de páginas: clic en una para abrirla |")
    a("| **Attribute** (derecha, abajo) | Propiedades del objeto seleccionado: `objname`, `x`, `y`, `w`, `h`, `sta`, `picc`, `font`… "
      "Las **tablas** de abajo van aquí |")
    a("| **Event** (abajo, en medio) | El **código**. Tiene pestañas: *Preinitialize*, *Postinitialize*, "
      "*Touch Press Event*, *Touch Release Event*… Los **bloques de código** de abajo van aquí |")
    a("")
    a("- **Código de la página** (Postinitialize): haz clic en una zona **vacía** de la pantalla "
      "(sin objeto), y en **Event** elige la pestaña **Postinitialize Event**.")
    a("- **Código de un botón**: selecciona el botón y en **Event** elige **Touch Press Event** o "
      "**Touch Release Event**, según diga la guía.")
    a("- **Código de un timer**: el Timer aparece en la franja de abajo de la pantalla; "
      "selecciónalo y escribe en su pestaña **Timer Event**.")
    a("- Ejemplo, `bStart`: Toolbox → **Button**. En Attribute: `objname` = `bStart`, `x` = 20, "
      "`y` = 272, `w` = 245, `h` = 92, `sta` = crop image, `picc` = 0, `picc2` = 1 y `txt` vacío. "
      "En Event → **Touch Release Event**, pega las dos líneas `prints \"START\",0` y `printh 0A`.\n")
    a("Reglas para todos los objetos:\n")
    a("- **Botones** (componente *Button*): `sta` = **crop image**, `picc` = fondo normal, "
      "`picc2` = fondo presionado, `txt` **vacío** (el texto ya está en la imagen). "
      "En los eventos, **desmarca \"Send Component ID\"**.")
    a("- **Textos** (componente *Text*): `sta` = **crop image**, `picc` = fondo normal, "
      f"`pco` = el color indicado, `xcen`/`ycen` como se indica.")
    a("- Escribe `x`, `y`, `w`, `h` exactos en el panel de atributos.")
    a("- Los campos con **teclado**: atributo `key` = el teclado numérico (**keybdB**; si al "
      "probarlo no tiene punto decimal, usa **keybdA**) y `vscope` = **global**.\n")
    for p in PAGES:
        a(f"### Página `{p.name}` (id {p.id})\n")
        a(f"Atributos de la página: `sta` = **image**, `pic` = **{p.pic}**.\n")
        if p.postinit:
            a("Evento **Postinitialize** de la página:\n")
            a(code_block(p.postinit) + "\n")
        else:
            a("La página **no** manda nada al cargarse: sus campos son globales y conservan lo "
              "que se tecleó.\n")
        if p is ajustes:
            a(f"Los botones **-** y **+** de distancia y retroceso suman o restan {STEP_IN}\" al "
              "valor **guardado** y lo guardan al momento (como los de la web), sin tocar GUARDAR. "
              "Si ese campo tenía algo tecleado sin guardar, se reemplaza por el resultado.\n")
        a("**Textos:**\n")
        a("| objname | x | y | w | h | font | pco | xcen | txt inicial | txt_maxl | teclado / vscope |")
        a("|---|---|---|---|---|---|---|---|---|---|---|")
        for t in p.texts:
            kb = "keybdB · global" if t.keyboard else ("global" if t.glob else "—")
            a(f"| `{t.name}` | {t.x} | {t.y} | {t.w} | {t.h} | {t.font} | {rgb565(t.color)} | "
              f"{t.xcen} | `{t.init}` | {t.maxl} | {kb} |")
        a(f"\nTodos con `picc` = {p.pic}, `ycen` = 1.\n")
        a(f"**Botones** (todos con `picc` = {p.pic}, `picc2` = {p.pic_on}):\n")
        a("| objname | x | y | w | h | Se ve como |\n|---|---|---|---|---|---|")
        for b in p.buttons:
            a(f"| `{b.name}` | {b.x} | {b.y} | {b.w} | {b.h} | {b.label.replace(chr(10), ' ')} |")
        a("")
        for b in p.buttons:
            if b.press:
                a(f"`{b.name}`: **Touch Press Event**\n")
                a(code_block(b.press) + "\n")
            if b.release:
                a(f"`{b.name}`: **Touch Release Event**\n")
                a(code_block(b.release) + "\n")
        if p.timers:
            a("**Timers** (componente *Timer*, no se ve en pantalla):\n")
            for name, tim, code in p.timers:
                a(f"`{name}`: `tim` = {tim}, `en` = **0**. Evento **Timer**:\n")
                a(code_block(code) + "\n")
    a("## 6. Probar y compilar\n")
    a("1. **Debug** (simulador): toca los botones. En la ventana *Simulator Return* deben "
      "aparecer los textos de los comandos (`START`, `J1F`…) seguidos de `0A`.")
    a("2. **File → TFT file output** y copia el `.tft` a una microSD (FAT32, sin otros `.tft`).")
    a("3. Con la pantalla apagada mete la SD, enciende, espera a que termine, apaga y saca la SD.")
    a("4. Conecta J6 y enciende todo: al arrancar el ESP32 llena posiciones, estado y ajustes.\n")
    a("Si los jog no se detienen al soltar: revisa que el Touch Release de `b1Atras`, "
      "`b1Adelante`, `b2Atras` y `b2Adelante` tenga su código. Aun sin él, el firmware los "
      "detiene en 1 s porque deja de recibir `K1`/`K2`.")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    previews = []
    for p in PAGES:
        check_overlaps(p)
        n = draw_page(p, False)
        n.save(os.path.join(OUT, f"{p.name}.png"))
        draw_page(p, True).save(os.path.join(OUT, f"{p.name}_on.png"))
        previews.append(n)
    sheet = Image.new("RGB", (W, H * len(previews) + 10 * (len(previews) - 1)), (255, 255, 255))
    for i, im in enumerate(previews):
        sheet.paste(im, (0, i * (H + 10)))
    sheet.save(os.path.join(OUT, "vista_previa.png"))
    write_guide(os.path.join(HERE, "GUIA.md"))
    print("Listo:", OUT)
