"""Verificación obligatoria antes de entregar.

Vectorial (shapely):
  - separación entre redes distintas >= ISO
  - cobre de red dentro del área útil (borde EDGE) y fuera de la zona de la antena
  - agujeros de montaje y texto en cobre lejos de las redes
Raster (rejilla RES", etiquetado de regiones conectadas con scipy):
  1. cada red es UNA sola región continua (conectividad 4)
  2. ninguna red toca a otra ni al cobre flotante (conectividad 8, más estricta para cortos)
"""
import numpy as np
import shapely
from scipy import ndimage
from shapely.geometry import Point

import pcb_layout as L

RES = 0.002   # pulgadas por píxel


def _raster(geom, x0, y0, nx, ny):
    xs = x0 + (np.arange(nx) + 0.5) * RES
    ys = y0 + (np.arange(ny) + 0.5) * RES
    X, Y = np.meshgrid(xs, ys)
    shapely.prepare(geom)
    return shapely.contains_xy(geom, X, Y)


def run(G, verbose=True):
    errors, report = [], []
    nets = G["nets"]
    names = sorted(nets)

    # ---------------- vectorial
    min_gap, worst = 9.0, None
    tree = shapely.STRtree([nets[n] for n in names])
    for i, n in enumerate(names):
        for j in tree.query(nets[n].buffer(L.ISO * 2)):
            if j <= i:
                continue
            d = nets[n].distance(nets[names[j]])
            if d < min_gap:
                min_gap, worst = d, (n, names[j])
            if d < L.ISO - 1e-6:
                errors.append(f"SEPARACIÓN {d:.4f}\" < {L.ISO}\" entre {n} y {names[j]}")
    report.append(f"separación mínima entre redes: {min_gap:.4f}\" ({worst[0]} / {worst[1]})")

    inner = G["board"].buffer(-L.EDGE, join_style="mitre")
    for n in names:
        if not nets[n].within(inner):
            errors.append(f"BORDE: la red {n} invade el borde de {L.EDGE}\"")
        if nets[n].intersects(G["keepout"]):
            errors.append(f"ANTENA: la red {n} pasa bajo la antena del ESP32")
    for hx, hy in L.holes:
        d = Point(hx, hy).buffer(L.HOLE_MNT / 2).distance(G["all_nets"])
        if d < L.ISO:
            errors.append(f"AGUJERO ({hx},{hy}) a {d:.3f}\" de una red")
    if G["text"].distance(G["all_nets"]) < L.ISO:
        errors.append("TEXTO en cobre demasiado cerca de una red")

    # ---------------- raster
    nx, ny = int(L.BOARD_W / RES), int(L.BOARD_H / RES)
    copper = _raster(G["board"].difference(G["ablation"]), 0, 0, nx, ny)
    lab4, _ = ndimage.label(copper, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    lab8, _ = ndimage.label(copper, structure=np.ones((3, 3)))
    for n in names:
        g = G["copper"][n]
        bx0, by0, bx1, by1 = g.bounds
        i0, j0 = max(int(bx0 / RES) - 2, 0), max(int(by0 / RES) - 2, 0)
        i1, j1 = min(int(bx1 / RES) + 3, nx), min(int(by1 / RES) + 3, ny)
        m = _raster(g, i0 * RES, j0 * RES, i1 - i0, j1 - j0)
        full = np.zeros_like(copper)
        full[j0:j1, i0:i1] = m
        core = ndimage.binary_erosion(full)                       # ignora el borde aliasado
        ids4 = np.unique(lab4[core & copper])
        ids4 = ids4[ids4 > 0]
        if len(ids4) != 1:
            errors.append(f"RED CORTADA {n}: {len(ids4)} regiones")
        ids8 = np.unique(lab8[full & copper])
        ids8 = ids8[ids8 > 0]
        region = np.isin(lab8, ids8)
        extra = region & ~ndimage.binary_dilation(full, iterations=2)
        if extra.sum() > 0:
            errors.append(f"CORTO {n}: su región incluye {int(extra.sum())} px de otra red o "
                          f"de cobre flotante")
    report.append(f"raster {nx}x{ny} px a {RES}\"/px: {len(names)} redes revisadas")

    if verbose:
        for r in report:
            print("  ", r)
        for e in errors:
            print("  ERROR:", e)
        print(f"VERIFICACIÓN: {'OK' if not errors else str(len(errors)) + ' errores'}")
    return errors, report
