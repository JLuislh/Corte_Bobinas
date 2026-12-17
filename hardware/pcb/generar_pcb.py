"""
Genera los archivos para GRABADO LÁSER de la placa (una cara, aislamiento por contorno).

    hardware/pcb/.venv/Scripts/python.exe hardware/pcb/generar_pcb.py

(el entorno .venv tiene shapely, ezdxf, numpy, scipy, matplotlib; ver README para crearlo)

Salida en hardware/pcb/salida/:
    corte_bobinas_espejado.dxf  vista desde el COBRE -> la que se graba
    corte_bobinas_normal.dxf    vista desde componentes (referencia)
    corte_bobinas_montaje.pdf   guía de montaje 2:1 + tablas (brocas, cables, partes)
    corte_bobinas_cobre.png     vista previa del cobre (lado cobre)
    esquema.svg / netlist.txt
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import ezdxf  # noqa: E402
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Circle, PathPatch, Rectangle  # noqa: E402
from matplotlib.path import Path  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402
from shapely.geometry.polygon import orient  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

import esquema  # noqa: E402
import geometria  # noqa: E402
import pcb_layout as L  # noqa: E402
import verificar  # noqa: E402

OUT = os.path.join(HERE, "salida")
NAME = "corte_bobinas"
MM = 25.4

WIRE = [  # red / borne, corriente, calibre
    ("J3: 24 V de la fuente de los CL42T -> módulo LM2596S (en la placa)", "< 1 A", "AWG 20-22"),
    ("Pantalla Nextion (J6): su cable de 4 hilos, máx. ~1 m, lejos de motores y 110 V", "0.5 A", "el del kit"),
    ("CL42T motor 1: +5V, PUL-, DIR-, ENA- (J1)", "20 mA", "AWG 24-26"),
    ("CL42T motor 2: +5V, PUL-, DIR-, ENA- (J2)", "20 mA", "AWG 24-26"),
    ("Fuente y motores de los CL42T: directo a cada driver, no por esta placa", "según motor", "AWG 18"),
    ("Relé SSR: J7 SSR+ -> SSR+ (3-32 VDC), J7 SSR- -> SSR-", "< 20 mA", "AWG 24"),
    ("110 VAC del motor: SOLO por el relé SSR, nunca por esta placa", "según motor", "AWG 14-16"),
    ("Finales y botones (J4, J5)", "< 1 mA", "AWG 24 (blindado si > 2 m)"),
]
BOM = [
    ("U1", "ESP32 38 pines, filas a 0.9\" (22.86 mm) + 2 headers hembra 1x19"),
    ("U5", "ULN2803A DIP-18 + zócalo DIP-18"),
    ("U4", "Módulo LM2596S (azul ~43x21 mm) SOBRE la placa con 4 pines. Ajustar a 5.1 V ANTES de montar"),
    ("D1", "1N5819 Schottky (el USB no alimenta la placa)"),
    ("J1", "Bornera 4 pines paso 0.2\" -> CL42T motor 1"),
    ("J2", "Bornera 4 pines paso 0.2\" -> CL42T motor 2"),
    ("J7", "Bornera 2 pines paso 0.2\" -> relé SSR"),
    ("J3", "Bornera 2 pines paso 0.2\" -> 24 V"),
    ("J4", "Bornera 3 pines paso 0.2\" -> finales"),
    ("J5", "Bornera 6 pines paso 0.2\" -> botones (incluye AC)"),
    ("J6", "Header macho 1x4 paso 0.1\" (o JST-XH 4p) -> pantalla Nextion NX8048P070"),
    ("SSR", "Relé de estado sólido DC->AC (entrada 3-32 VDC), con disipador, EXTERNO"),
]


# ====================================================================== utilidades
def polys(g):
    if g.is_empty:
        return
    if isinstance(g, Polygon):
        yield g
    else:
        for sub in g.geoms:
            yield from polys(sub)


def to_path(g, fx=lambda x: x):
    verts, codes = [], []
    for p in polys(g):
        p = orient(p)
        for ring in [p.exterior, *p.interiors]:
            cs = [(fx(x), y) for x, y in ring.coords]
            verts += cs
            codes += [Path.MOVETO] + [Path.LINETO] * (len(cs) - 2) + [Path.CLOSEPOLY]
    return Path(verts, codes) if verts else None


def draw(ax, g, fx=lambda x: x, **kw):
    path = to_path(g, fx)
    if path is not None:
        ax.add_patch(PathPatch(path, **kw))


# ====================================================================== DXF
def write_dxf(G, mirror, path):
    doc = ezdxf.new("R2010", setup=False)
    doc.units = ezdxf.units.IN
    doc.header["$INSUNITS"] = 1
    doc.header["$MEASUREMENT"] = 0
    for name, color in (("AISLAMIENTO", 1), ("COBRE", 30), ("TALADROS", 3), ("CONTORNO", 7)):
        doc.layers.add(name, color=color)
    msp = doc.modelspace()
    fx = (lambda x: L.BOARD_W - x) if mirror else (lambda x: x)

    def add(g, layer):
        for p in polys(g):
            for ring in [p.exterior, *p.interiors]:
                msp.add_lwpolyline([(round(fx(x), 5), round(y, 5)) for x, y in ring.coords[:-1]],
                                   close=True, dxfattribs={"layer": layer})

    add(G["ablation"], "AISLAMIENTO")
    add(unary_union(list(G["copper"].values())), "COBRE")
    for p in L.pads:
        if p.drill:
            msp.add_circle((fx(p.x), p.y), p.drill / 2, dxfattribs={"layer": "TALADROS"})
    for hx, hy in L.holes:
        msp.add_circle((fx(hx), hy), L.HOLE_MNT / 2, dxfattribs={"layer": "TALADROS"})
    msp.add_lwpolyline([(0, 0), (L.BOARD_W, 0), (L.BOARD_W, L.BOARD_H), (0, L.BOARD_H)],
                       close=True, dxfattribs={"layer": "CONTORNO"})
    doc.saveas(path)


# ====================================================================== PNG
def write_png(G, path):
    W, H, m = L.BOARD_W, L.BOARD_H, 0.25
    fig = plt.figure(figsize=((W + 2 * m) * 2, (H + 2 * m) * 2 + 0.5), dpi=150)
    ax = fig.add_axes([0, 0, 1, (H + 2 * m) * 2 / ((H + 2 * m) * 2 + 0.5)])
    ax.set_xlim(-m, W + m)
    ax.set_ylim(-m, H + m)
    ax.set_aspect("equal")
    ax.axis("off")
    fx = lambda x: W - x  # noqa: E731  vista desde el cobre
    ax.add_patch(Rectangle((0, 0), W, H, color="#2b2b2b"))
    draw(ax, G["floating"], fx, color="#a8794f", lw=0)
    for n, g in G["copper"].items():
        draw(ax, g, fx, color="#e08a3c" if not n.startswith("NC:") else "#c98a5a", lw=0)
    for hx, hy in L.holes:
        ax.add_patch(Circle((fx(hx), hy), L.HOLE_MNT / 2, color="white"))
    fig.text(0.5, 0.985, "COBRE visto desde el lado del cobre (así se graba)  ·  oscuro = se quema  ·  "
             f"{W:.2f}\" x {H:.2f}\"", ha="center", va="top", fontsize=11)
    fig.savefig(path)
    plt.close(fig)


# ====================================================================== PDF montaje 2:1
def silk(ax, fs):
    """Dibujo de montaje en vista componentes (unidades: pulgadas de placa)."""
    def txt(x, y, s, size=fs, **kw):
        ax.text(x, y, s, fontsize=size, ha=kw.pop("ha", "center"), va=kw.pop("va", "center"), **kw)

    for p in L.parts:
        if p.rect:
            x0, y0, x1, y1 = p.rect
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, lw=0.9, ec="black"))
        if p.circle:
            cx, cy, r = p.circle
            ax.add_patch(Circle((cx, cy), r, fill=False, lw=0.9, ec="black"))
    for p in L.pads:
        if p.drill:
            ax.add_patch(Circle((p.x, p.y), p.size / 2, fc="#d9a066", ec="#8a5a2b", lw=0.4))
            ax.add_patch(Circle((p.x, p.y), p.drill / 2, fc="white", ec="none"))
        else:
            ax.add_patch(Circle((p.x, p.y), p.size / 2, fc="none", ec="#8a5a2b", lw=0.4, ls=":"))
    for hx, hy in L.holes:
        ax.add_patch(Circle((hx, hy), L.HOLE_MNT / 2, fc="white", ec="black", lw=0.6))

    # nombres de pads
    small = fs * 0.62
    for p in L.pads:
        if p.ref == "U1" and p.net != "NC":
            name = p.label.replace("IO", "")
            if p.pin.startswith("L"):
                txt(p.x + 0.06, p.y, name, small, ha="left")
            else:
                txt(p.x - 0.06, p.y, name, small, ha="right")
        elif p.ref == "U5" and p.net != "NC":
            east = p.x > (L.ULN_XW + L.ULN_XE) / 2
            txt(p.x + (0.06 if east else -0.06), p.y, p.label, small, ha="left" if east else "right")
        elif p.ref == "J6":   # header angosto: etiquetas a la derecha
            txt(p.x + 0.06, p.y, p.label, small * 0.9, ha="left", weight="bold")
        elif p.ref.startswith("J"):
            dx = 0.1 if p.x < 1 else -0.1
            txt(p.x + dx, p.y, p.label, small, ha="left" if dx > 0 else "right", weight="bold")
        elif p.ref == "U4":   # etiquetas hacia dentro del módulo
            west = p.x < L.MOD_X + L.MOD_DX / 2
            txt(p.x + (0.1 if west else -0.1), p.y, p.label, small, weight="bold",
                ha="left" if west else "right")

    cx = (L.XL + L.XR) / 2
    txt(cx, L.esp_y(5), "U1  ESP32\n38 pines", fs * 1.2, weight="bold")
    txt(cx, L.ESP_TOP + 0.1, "▲ ANTENA (sin cobre debajo) ▲", small)
    txt(cx, L.esp_y(19) - 0.11, "▼ USB ▼", small)
    txt((L.ULN_XW + L.ULN_XE) / 2, L.uln_xy(5)[1], "U5\nULN2803A", small, weight="bold", rotation=90)
    # módulo LM2596S
    mx, my = L.MOD_X + L.MOD_DX / 2, L.MOD_Y + L.MOD_DY / 2
    txt(mx, my + 0.08, "U4  LM2596S  (24 V -> 5.1 V)", fs, weight="bold")
    txt(mx, my - 0.06, "componentes hacia arriba", small)
    txt(mx, my - 0.15, "ajustar a 5.1 V ANTES de soldarlo", small, color="#c00")
    # muesca del pin 1 (abajo, girado 180°)
    ax.add_patch(matplotlib.patches.Wedge(((L.ULN_XW + L.ULN_XE) / 2, L.uln_xy(1)[1] - 0.06), 0.035,
                                          0, 180, fc="black"))
    txt(L.uln_xy(1)[0] + 0.07, L.uln_xy(1)[1] - 0.05, "pin 1", small, ha="left")
    # D1 con banda en el cátodo (arriba, hacia el ESP32)
    ax.add_patch(Rectangle((L.D1_X - 0.05, L.D1_YK - 0.12), 0.1, 0.03, color="black"))
    txt(L.D1_X - 0.11, (L.D1_YA + L.D1_YK) / 2, "D1 1N5819", small, rotation=90)
    # borneras
    for ys, s in ((L.J1_Y, "J1 → CL42T M1"), (L.J2_Y, "J2 → CL42T M2"), (L.J7_Y, "J7 SSR"),
                  ([L.J3_V, L.J3_G], "J3 24V")):
        txt(-0.12, sum(ys) / len(ys), s, small, weight="bold", rotation=90)
    txt(L.X_TB_R, max(L.J4_Y) + 0.13, "J4 FINALES", small, weight="bold")
    txt(L.BOARD_W - 0.07, sum(L.J5_Y) / len(L.J5_Y), "J5 BOTONES", small, weight="bold", rotation=90)
    txt(L.BOARD_W - 0.07, sum(L.J6_Y) / len(L.J6_Y), "J6 NEXTION", small * 0.9, weight="bold", rotation=90)
    ax.add_patch(Rectangle((0, 0), L.BOARD_W, L.BOARD_H, fill=False, lw=1.2, ec="black"))


def write_pdf(G, report, path):
    with PdfPages(path) as pdf:
        # ---- pág. 1: montaje 2:1
        fig = plt.figure(figsize=(11, 8.5))
        m = 0.25
        wx, wy = (L.BOARD_W + 2 * m) * 2, (L.BOARD_H + 2 * m) * 2
        ax = fig.add_axes([(11 - wx) / 2 / 11, 0.3 / 8.5, wx / 11, wy / 8.5])
        ax.set_xlim(-m, L.BOARD_W + m)
        ax.set_ylim(-m, L.BOARD_H + m)
        ax.axis("off")
        draw(ax, G["all_nets"], color="#f6dcc0", lw=0)
        silk(ax, 7)
        # regla de escala: 1" de placa = 2" de papel
        ax.plot([0, 1], [-0.2, -0.2], color="black", lw=1)
        for x in (0, 0.5, 1):
            ax.plot([x, x], [-0.23, -0.17], color="black", lw=1)
        ax.text(1.05, -0.2, "1\" de placa (debe medir 2\" = 50.8 mm impreso al 100%)", fontsize=7, va="center")
        fig.text(0.5, 0.965, "CORTE DE BOBINAS v5 — Guía de montaje, escala 2:1, vista desde COMPONENTES",
                 ha="center", fontsize=14, weight="bold")
        fig.text(0.5, 0.94, "Motores 1 y 2: CL42T externos (vía ULN2803)  ·  LM2596S sobre la placa: "
                 "24 V -> 5 V para todo, también el ESP32  ·  Motor AC 110 V por relé SSR externo",
                 ha="center", fontsize=9)
        pdf.savefig(fig)
        plt.close(fig)

        # ---- pág. 2: tablas
        fig = plt.figure(figsize=(11, 8.5))
        fig.text(0.05, 0.95, "Tablas de fabricación", fontsize=14, weight="bold")
        drills = {}
        for p in L.pads:
            if p.drill:
                drills.setdefault(p.drill, []).append(p.ref)
        drills.setdefault(L.HOLE_MNT, []).extend(["MNT"] * len(L.holes))
        rows = [[f"{d:.3f}\"", f"{d * MM:.2f} mm", str(len(r)), ", ".join(sorted(set(r)))]
                for d, r in sorted(drills.items())]
        y = 0.9
        y = table(fig, y, "Brocas", ["Diámetro", "mm", "Agujeros", "Componentes"], rows,
                  [0.12, 0.12, 0.1, 0.5])
        y = table(fig, y - 0.03, "Cable sugerido por red", ["Red / borne", "Corriente", "Calibre"],
                  [list(r) for r in WIRE], [0.4, 0.15, 0.3])
        y = table(fig, y - 0.03, "Lista de partes", ["Ref", "Componente"], [list(r) for r in BOM],
                  [0.08, 0.76])
        lines = ["Verificación (shapely + raster):"] + [f"  {r}" for r in report] + [
            "  cada red = 1 región continua · sin cortos · sin cobre flotante unido a redes: OK",
            "Antes de grabar: importar el DXF en LightBurn/EzCad EN PULGADAS y comprobar que la placa mida "
            f"{L.BOARD_W:.2f}\" x {L.BOARD_H:.2f}\" ({L.BOARD_W * MM:.1f} x {L.BOARD_H * MM:.1f} mm).",
            "Grabar SOLO la capa AISLAMIENTO del archivo _espejado (relleno, par-impar).",
            "Medir pasos reales: borneras 0.2\", filas ESP32 0.9\", ULN2803 0.3\", D1 0.3\",",
            f"agujeros del LM2596S {L.MOD_DX:.2f}\" x {L.MOD_DY:.2f}\" ({L.MOD_DX * MM:.1f} x "
            f"{L.MOD_DY * MM:.1f} mm) entre centros (IN+ a OUT+ y IN+ a IN-).",
        ]
        fig.text(0.05, y - 0.03, "\n".join(lines), fontsize=8, va="top", family="monospace")
        pdf.savefig(fig)
        plt.close(fig)


def table(fig, y, title, header, rows, widths):
    fig.text(0.05, y, title, fontsize=11, weight="bold", va="top")
    h = 0.022 * (len(rows) + 1)
    ax = fig.add_axes([0.05, y - 0.02 - h, sum(widths), h])
    ax.axis("off")
    t = ax.table(cellText=rows, colLabels=header, colWidths=[w / sum(widths) for w in widths],
                 loc="upper left", cellLoc="left")
    t.auto_set_font_size(False)
    t.set_fontsize(8)
    t.scale(1, 1.0)
    return y - 0.03 - h


# ====================================================================== netlist
def write_netlist(path):
    d = {}
    for p in L.pads:
        if p.net != "NC" and not p.pin.startswith("SJ"):
            d.setdefault(p.net, []).append(f"{p.ref}.{p.label}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("# Generado por generar_pcb.py\n")
        for n, ps in sorted(d.items()):
            f.write(f"{n:10s} {', '.join(ps)}\n")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    G = geometria.build()
    errors, report = verificar.run(G)
    if errors:
        print("La verificación falló: no se generan archivos.")
        sys.exit(1)
    write_dxf(G, True, os.path.join(OUT, f"{NAME}_espejado.dxf"))
    write_dxf(G, False, os.path.join(OUT, f"{NAME}_normal.dxf"))
    write_png(G, os.path.join(OUT, f"{NAME}_cobre.png"))
    write_pdf(G, report, os.path.join(OUT, f"{NAME}_montaje.pdf"))
    write_netlist(os.path.join(OUT, "netlist.txt"))
    esquema.write(os.path.join(OUT, "esquema.svg"))
    print("Archivos en", OUT)
    for fn in sorted(os.listdir(OUT)):
        print("  ", fn, os.path.getsize(os.path.join(OUT, fn)), "bytes")
