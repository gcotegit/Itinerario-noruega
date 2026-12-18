# Dibuja los numeros 5, 6 y 7 como los de la camiseta "TRI CAMPEONES":
# numeros angostos tipo camiseta, con dientito en la barra de arriba,
# 7 con tramo vertical a la derecha antes de la diagonal, 5 y 6 cuadrados
# con chanfles. Guarda los contornos en digitos.json (alto = 1), que usa
# estrellas_boca.py.
# Uso: python3 generar_digitos.py   (necesita: pip install shapely)
import json, os
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

W = 0.55      # ancho de cada numero (alto = 1)
T = 0.145     # grosor del trazo
DIENTE = 0.11 # cuanto baja el dientito de la barra de arriba
C = 0.12      # chanfle de las esquinas


def chanfle_rect(x0, y0, x1, y1, c, esquinas):
    """Rectangulo con chanfle en las esquinas pedidas: 'bl','br','tr','tl'."""
    pts = []
    for esq, (x, y), (dx0, dy0), (dx1, dy1) in (
            ("bl", (x0, y0), (0, c), (c, 0)),
            ("br", (x1, y0), (-c, 0), (0, c)),
            ("tr", (x1, y1), (0, -c), (-c, 0)),
            ("tl", (x0, y1), (c, 0), (0, -c))):
        if esq in esquinas:
            pts += [(x + dx0, y + dy0), (x + dx1, y + dy1)]
        else:
            pts.append((x, y))
    return Polygon(pts)


barra = box(0, 1 - T, W, 1)
DIG = {}

# 7: barra con diente a la izquierda, tramo vertical a la derecha y diagonal
Td = T * 1.2                      # ancho horizontal de la diagonal
y_codo = 0.70
DIG["7"] = unary_union([
    barra,
    box(0, 1 - T - DIENTE, T, 1),                     # diente izquierdo
    box(W - Td, y_codo, W, 1),                        # tramo vertical
    Polygon([(W - Td, y_codo), (W, y_codo),           # diagonal, corte plano abajo
             (0.10 + Td, 0), (0.10, 0)]),
])

# 5: barra con diente a la derecha, palo izquierdo y panza cuadrada
y_mid = 0.54
panza = chanfle_rect(0, 0, W, y_mid + T, C, {"br", "tr"}).difference(
    chanfle_rect(-1, T, W - T, y_mid, C * 0.5, {"br", "tr"}))
DIG["5"] = unary_union([
    barra,
    box(W - T, 1 - T - DIENTE, W, 1),                 # diente derecho
    box(0, y_mid, T, 1),                              # palo izquierdo
    panza,
    box(0, 0, T, T + 0.07),                           # remate abajo a la izquierda
])

# 6: palo izquierdo entero, barra con diente a la derecha y rulo cuadrado
alto_rulo = 0.56
rulo = chanfle_rect(0, 0, W, alto_rulo, C * 0.7, {"br", "tr", "bl"}).difference(
    box(T, T, W - T, alto_rulo - T))
DIG["6"] = unary_union([
    barra,
    box(W - T, 1 - T - DIENTE, W, 1),                 # diente derecho
    box(0, 0.1, T, 1),                                # palo izquierdo
    rulo,
])

CAJA = box(0, 0, W, 1)
datos = {"_ancho": W}
for k, g in DIG.items():
    g = g.intersection(CAJA).buffer(0)
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    datos[k] = [{"ext": [[round(v, 4) for v in p] for p in poly.exterior.coords[:-1]],
                 "huecos": [[[round(v, 4) for v in p] for p in h.coords[:-1]]
                            for h in poly.interiors]}
                for poly in polys]

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "digitos.json")
json.dump(datos, open(out, "w"))
print("OK", out)
