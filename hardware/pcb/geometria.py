"""Geometría de la placa para grabado láser (pulgadas, vista desde componentes).

cobre de cada red  = pads (círculos) + pistas (engrosadas, puntas redondas) - agujeros guía
aislamiento        = (unión de redes engrosada ISO) - redes  + borde + antena + guías + texto
                     + astillas de cobre flotante más angostas que SLIVER
cobre flotante     = placa - aislamiento - redes
"""
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

import pcb_layout as L

QS = 24   # segmentos por cuarto de círculo (resolución de arcos)

# Fuente de trazos 4x6 para el texto en cobre
FONT = {
    "C": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1)]],
    "O": [[(1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)]],
    "R": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)], [(2, 3), (4, 0)]],
    "T": [[(0, 6), (4, 6)], [(2, 6), (2, 0)]],
    "E": [[(4, 6), (0, 6), (0, 0), (4, 0)], [(0, 3), (3, 3)]],
    "B": [[(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)],
          [(3, 3), (4, 2), (4, 1), (3, 0), (0, 0)]],
    "I": [[(1, 6), (3, 6)], [(2, 6), (2, 0)], [(1, 0), (3, 0)]],
    "N": [[(0, 0), (0, 6), (4, 0), (4, 6)]],
    "A": [[(0, 0), (0, 4), (2, 6), (4, 4), (4, 0)], [(0, 3), (4, 3)]],
    "S": [[(4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3), (3, 3), (4, 2), (4, 1), (3, 0),
           (1, 0), (0, 1)]],
    "V": [[(0, 6), (2, 0), (4, 6)]],
    "1": [[(1, 5), (2, 6), (2, 0)], [(1, 0), (3, 0)]],
    "2": [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (0, 0), (4, 0)]],
    "3": [[(0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (1, 3)],
          [(3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)]],
    "4": [[(3, 0), (3, 6), (0, 2), (4, 2)]],
    "5": [[(4, 6), (0, 6), (0, 3), (3, 3), (4, 2), (4, 1), (3, 0), (0, 0)]],
    " ": [],
}


def net_key(p):
    return p.net if p.net != "NC" else f"NC:{p.ref}.{p.pin}"


def build():
    """Devuelve dict con: nets {red: geom sin guías}, copper {red: geom con guías},
    guides, text, ablation, floating, board."""
    shapes = {}
    for p in L.pads:
        shapes.setdefault(net_key(p), []).append(Point(p.x, p.y).buffer(p.size / 2, quad_segs=QS))
    for t in L.tracks:
        shapes.setdefault(t.net, []).append(
            LineString(t.pts).buffer(t.width / 2, quad_segs=QS, cap_style="round", join_style="round"))
    nets = {n: unary_union(g) for n, g in shapes.items()}

    guides_by_net = {}
    for p in L.pads:
        if p.drill:
            guides_by_net.setdefault(net_key(p), []).append(Point(p.x, p.y).buffer(L.GUIDE / 2, quad_segs=QS))
    guides = unary_union([g for gs in guides_by_net.values() for g in gs])
    copper = {n: g.difference(unary_union(guides_by_net.get(n, []))) for n, g in nets.items()}

    board = box(0, 0, L.BOARD_W, L.BOARD_H)
    inner = box(L.EDGE, L.EDGE, L.BOARD_W - L.EDGE, L.BOARD_H - L.EDGE)
    all_nets = unary_union(list(nets.values()))

    text = copper_text()
    channels = all_nets.buffer(L.ISO, quad_segs=QS).difference(all_nets)
    keepout = box(*L.ANTENNA_KEEPOUT)
    abl = unary_union([channels, board.difference(inner), keepout, guides, text]).intersection(board)

    # cobre flotante: quitar astillas angostas e islas diminutas (se despegan y causan cortos)
    floating = board.difference(abl).difference(all_nets)
    r = L.SLIVER / 2
    solid = floating.buffer(-r, quad_segs=QS).buffer(r, quad_segs=QS)
    solid = unary_union([g for g in getattr(solid, "geoms", [solid]) if g.area > 0.0025])
    slivers = floating.difference(solid)
    abl = unary_union([abl, slivers]).intersection(board)
    floating = board.difference(abl).difference(all_nets)
    return dict(nets=nets, copper=copper, guides=guides, text=text, ablation=abl,
                floating=floating, board=board, all_nets=all_nets, keepout=keepout)


def copper_text():
    """Texto grabado (quitado del cobre flotante). Se dibuja espejado en vista componentes
    para que se lea bien desde el lado del cobre."""
    s, x0, y0, h = L.COPPER_TEXT
    k = h / 6.0
    adv = 6 * k
    width = len(s) * adv - 2 * k
    strokes = []
    for i, ch in enumerate(s.upper()):
        for line in FONT.get(ch, []):
            pts = []
            for gx, gy in line:
                xc = x0 + i * adv + gx * k          # posición leída desde el lado cobre
                xt = x0 + width - (xc - x0)          # espejo -> vista componentes
                pts.append((xt, y0 + gy * k))
            strokes.append(LineString(pts).buffer(0.006, quad_segs=8))
    return unary_union(strokes)


def mirror_x(geom):
    from shapely.affinity import scale
    return scale(geom, xfact=-1, yfact=1, origin=(L.BOARD_W / 2, 0))
