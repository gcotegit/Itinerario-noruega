# Dibuja los numeros 5, 6 y 7 como los de la camiseta "TRI CAMPEONES":
# numeros angostos tipo camiseta, con dientito en la barra de arriba,
# 7 con tramo vertical a la derecha antes de la diagonal, 5 y 6 cuadrados
# con chanfles. Guarda los contornos en digitos.json (alto = 1), que usa
# estrellas_boca.py.
# Uso: python3 generar_digitos.py   (necesita: pip install shapely)
import json, os
import math
from shapely.geometry import LineString, Polygon, box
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

# 7: mas ancho que el 5 y el 6. Barra con diente a la izquierda; a la
#    derecha un tramo vertical cortito que se curva ("pancita") y sigue en
#    diagonal hasta abajo, donde termina cortado plano.
W7 = 0.66
s = T / 2
def fillet(pts, i, r, n=16):
    """Redondea la esquina pts[i] de una polilinea con radio r."""
    (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
    a = (x0 - x1, y0 - y1); b = (x2 - x1, y2 - y1)
    la, lb = math.hypot(*a), math.hypot(*b)
    a = (a[0] / la, a[1] / la); b = (b[0] / lb, b[1] / lb)
    ang = math.acos(a[0] * b[0] + a[1] * b[1])
    d = r / math.tan(ang / 2)
    p1 = (x1 + a[0] * d, y1 + a[1] * d); p2 = (x1 + b[0] * d, y1 + b[1] * d)
    bx, by = a[0] + b[0], a[1] + b[1]; lbis = math.hypot(bx, by)
    c = (x1 + bx / lbis * r / math.sin(ang / 2), y1 + by / lbis * r / math.sin(ang / 2))
    t1 = math.atan2(p1[1] - c[1], p1[0] - c[0]); t2 = math.atan2(p2[1] - c[1], p2[0] - c[0])
    dt = (t2 - t1 + math.pi) % (2 * math.pi) - math.pi
    arco = [(c[0] + r * math.cos(t1 + dt * k / n), c[1] + r * math.sin(t1 + dt * k / n))
            for k in range(n + 1)]
    return pts[:i] + arco + pts[i + 1:]

# El tramo vertical baja hasta la altura de la barra del medio del 5 y ahi
# se curva hacia la diagonal, que termina abajo a la izquierda (x = X_PIE).
Y_CODO, X_PIE, R_CODO = 0.56, 0.13, 0.22
_dx, _dy = X_PIE - (W7 - s), -Y_CODO               # direccion de la diagonal
palo = fillet([(W7 - s, 1.0), (W7 - s, Y_CODO),
               (W7 - s + _dx * 1.3, Y_CODO + _dy * 1.3)], 1, R_CODO)
DIG["7"] = unary_union([
    box(0, 1 - T, W7, 1),                             # barra
    box(0, 1 - T - DIENTE, T, 1),                     # diente izquierdo
    LineString(palo).buffer(s * 1.1, cap_style="flat", join_style="round"),
])

# 5: mismo ancho que el 7. Barra con un dientito mas chico a la derecha,
#    palo izquierdo hasta el medio, y abajo la barra del medio que en la
#    punta derecha (en punta, sin tramo vertical) baja en diagonal hasta
#    abajo a la izquierda, donde termina cortada plana.
W5 = W7
y_mid = 0.54
DIENTE5 = 0.06
X_PIE5 = 0.05
y_top5 = y_mid + T
Td5 = T
for _ in range(5):   # ancho horizontal de la diagonal para que su grosor real sea T
    ang = math.atan2(y_top5, W5 - X_PIE5 - Td5)
    Td5 = T / math.sin(ang)
# Panza: en vez de recta, el borde de afuera es una curva (bezier) que sale
# de la punta derecha de la barra del medio y llega a la punta de abajo,
# abombada hacia afuera PANZA5. El borde de adentro es paralelo (grosor T).
PANZA5 = 0.09
A5 = (W5, y_top5); B5 = (X_PIE5 + Td5, 0.0)
_dx, _dy = B5[0] - A5[0], B5[1] - A5[1]; _l = math.hypot(_dx, _dy)
C5 = ((A5[0] + B5[0]) / 2 - _dy / _l * PANZA5 * 2, (A5[1] + B5[1]) / 2 + _dx / _l * PANZA5 * 2)
# Curva cubica: arranca igual que antes (misma direccion desde la punta de la
# barra del medio) y llega abajo con la inclinacion de la diagonal del 7, asi
# el pie queda como el del 7: una rayita horizontal corta, sin punta larga.
_d7 = (X_PIE - (W7 - s), -Y_CODO); _l7 = math.hypot(*_d7); _d7 = (_d7[0] / _l7, _d7[1] / _l7)
P1 = (A5[0] + (C5[0] - A5[0]) * 2 / 3, A5[1] + (C5[1] - A5[1]) * 2 / 3)
P2 = (B5[0] - _d7[0] * 0.22, B5[1] - _d7[1] * 0.22)
def _c(t):
    return tuple((1 - t) ** 3 * a0 + 3 * (1 - t) ** 2 * t * a1 + 3 * (1 - t) * t ** 2 * a2 + t ** 3 * a3
                 for a0, a1, a2, a3 in zip(A5, P1, P2, B5))
afuera = [_c(i / 48) for i in range(49)]
# se prolonga un poco por abajo con la inclinacion del 7, para cortar plano en y = 0
afuera.append((B5[0] + _d7[0] * 0.3, B5[1] + _d7[1] * 0.3))
borde = LineString(afuera)
adentro = borde.offset_curve(T, join_style="round")
if adentro.centroid.x > borde.centroid.x:
    adentro = borde.offset_curve(-T, join_style="round")
ad = list(adentro.coords)
if math.dist(ad[0], afuera[0]) > math.dist(ad[-1], afuera[0]):
    ad.reverse()
panza5 = Polygon(afuera + ad[::-1]).buffer(0)
# la barra del medio se recorta con la misma curva: termina en punta arriba
# a la derecha, sin esquina que sobresalga
izquierda_curva = Polygon(afuera + [(-1, afuera[-1][1]), (-1, 2), (A5[0], 2)]).buffer(0)
barra_mid5 = box(0, y_mid, W5, y_top5).intersection(izquierda_curva)
DIG["5"] = unary_union([
    box(0, 1 - T, W5, 1),                             # barra
    box(W5 - T, 1 - T - DIENTE5, W5, 1),              # dientito derecho
    box(0, y_mid, T, 1),                              # palo izquierdo
    barra_mid5,                                       # barra del medio
    panza5.intersection(box(-1, 0, W5, y_top5)),
])

# 6: palo izquierdo entero, barra con diente a la derecha y rulo cuadrado
alto_rulo = 0.56
rulo = chanfle_rect(0, 0, W, alto_rulo, C * 0.7, {"tr"}).difference(
    box(T, T, W - T, alto_rulo - T))
DIG["6"] = unary_union([
    barra,
    box(W - T, 1 - T - DIENTE, W, 1),                 # diente derecho
    box(0, 0.1, T, 1),                                # palo izquierdo
    rulo,
])

ANCHO = {"5": W5, "6": W, "7": W7}
datos = {"_ancho": W, "_anchos": ANCHO}
for k, g in DIG.items():
    g = g.intersection(box(0, 0, ANCHO[k], 1)).buffer(0)
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    datos[k] = [{"ext": [[round(v, 4) for v in p] for p in poly.exterior.coords[:-1]],
                 "huecos": [[[round(v, 4) for v in p] for p in h.coords[:-1]]
                            for h in poly.interiors]}
                for poly in polys]

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "digitos.json")
json.dump(datos, open(out, "w"))
print("OK", out)
