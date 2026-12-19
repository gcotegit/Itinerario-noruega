# Estrellas de Boca 2026 (75 - 77 - 76) para colgar en el arbolito.
# Uso:  blender -b -P estrellas_boca.py -- <carpeta_salida>
# Genera: estrella_75.stl, estrella_77.stl, estrella_76.stl, estrellas_juntas.stl
#
# Impresion a 2 colores: la base (0 a 3 mm) en amarillo y en z = 3.0 mm
# se cambia a azul (borde, numeros, leyenda y gorrito). Pausa / M600 en esa capa.
import bpy, bmesh, math, sys, os, json

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else os.path.dirname(os.path.abspath(__file__)))
os.makedirs(OUT, exist_ok=True)

FONT_CANDIDATES = [
    # Audiowide (SIL OFL): la mas parecida a la tipografia de la camiseta 2026
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audiowide-Regular.ttf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]
FONT = next((f for f in FONT_CANDIDATES if os.path.exists(f)), None)
# letra negrita y simple para el "2026" del ala del gorro (trazos gruesos)
FONT_ANIO = next((f for f in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                               "C:/Windows/Fonts/arialbd.ttf",
                               "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]
                  if os.path.exists(f)), FONT)

# Numeros dibujados a mano como los de la camiseta (ver generar_digitos.py)
DIGITOS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "digitos.json")))
# Escudo de Boca (contorno, letras CABJ y 32 estrellas), alto 1, x centrado,
# y = 0 en la punta de abajo
ESCUDO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "escudo_boca.json")))
# Variante sin estrellas: franja dorada horizontal con CABJ en azul
ESCUDO_FRANJA = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "escudo_boca_franja.json")))

BASE = 3.0      # espesor amarillo (mm)
RELIEVE = 1.4   # alto del borde y del numero (mm)
H = BASE + RELIEVE
BORDE = 2.6     # ancho del borde (mm)
RATIO = 0.5     # radio interior / exterior de la estrella

SMALL, BIG = 30.0, 38.0
DATOS = {"75": ("EN", "LA BOCA"), "77": ("EN", "ARGENTINA"), "76": ("EN", "SUDAMÉRICA")}


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def star_points(R, cx=0.0, cy=0.0, rot=0.0):
    pts = []
    for i in range(10):
        r = R if i % 2 == 0 else R * RATIO
        a = math.radians(90 + rot) + i * math.pi / 5
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def inset_star(R, cx, cy, rot, d):
    # estrella con los bordes corridos d mm hacia adentro
    (x0, y0), (x1, y1) = star_points(R, cx, cy, rot)[:2]
    dist = abs((x1 - x0) * (cy - y0) - (y1 - y0) * (cx - x0)) / math.hypot(x1 - x0, y1 - y0)
    return star_points(R * (dist - d) / dist, cx, cy, rot)


def circle_points(r, cx, cy, n=64):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n))
            for i in range(n)]


def ccw(pts):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return pts if a > 0 else list(reversed(pts))


def prism(pts, z0, z1, name="p"):
    pts = ccw(pts)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in pts]
    top = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def boolean(a, b, op):
    m = a.modifiers.new("b", "BOOLEAN")
    m.object = b; m.operation = op; m.solver = "EXACT"
    bpy.context.view_layer.objects.active = a
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(b, do_unlink=True)
    return a


def text(body, size, x, y, z0, z1, rot=0.0, font=None):
    bpy.ops.object.text_add(location=(0, 0, 0))
    t = bpy.context.object
    t.data.body = body
    if FONT:
        t.data.font = bpy.data.fonts.load(font or FONT, check_existing=True)
    t.data.size = size
    t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
    t.data.extrude = (z1 - z0) / 2
    bpy.ops.object.convert(target="MESH")
    t = bpy.context.object
    t.rotation_euler.z = math.radians(rot)
    t.location = (x, y, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return t


PUNTA_GORRO = (0.40, 1.14)   # punta del gorro (pompon/argolla), en unidades de R


def numero(cuerpo, num, alto, x, y, z0, z1, rot=0.0, sep=0.12):
    """Agrega en relieve el numero dibujado (digitos.json), centrado en (x, y)."""
    anchos = DIGITOS.get("_anchos", {})
    ws = [anchos.get(d, DIGITOS["_ancho"]) for d in num]
    total = sum(ws) + (len(num) - 1) * sep
    a = math.radians(rot)
    for i, d in enumerate(num):
        ox = -total / 2 + sum(ws[:i]) + i * sep
        def tr(px, py):
            u, v = (ox + px) * alto, (py - 0.5) * alto
            return (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
        for k, poly in enumerate(DIGITOS[d]):
            pieza_ = prism([tr(*q) for q in poly["ext"]], z0, z1)
            for h in poly["huecos"]:
                pieza_ = boolean(pieza_, prism([tr(*q) for q in h], z0 - 1, z1 + 1), "DIFFERENCE")
            cuerpo = boolean(cuerpo, pieza_, "UNION")
    return cuerpo


class Estrella:
    def __init__(self, R, num, cx=0.0, cy=0.0, rot=0.0, gorro=False):
        self.R, self.num, self.cx, self.cy, self.rot = R, num, cx, cy, rot
        self.gorro = gorro

    def p(self, dx, dy):
        a = math.radians(self.rot)
        return (self.cx + dx * math.cos(a) - dy * math.sin(a),
                self.cy + dx * math.sin(a) + dy * math.cos(a))

    def ring_center(self):
        if self.gorro:
            return self.p(*[v * self.R for v in PUNTA_GORRO])
        return self.p(0, self.R + 2.4)

    def gorro_polys(self):
        """Gorrito inclinado sobre la punta de arriba: cono curvo + ala."""
        R = self.R
        def bez(p0, p1, p2, p3, n=16):
            out = []
            for i in range(n):
                t = i / n
                out.append(tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b
                                 + 3 * (1 - t) * t ** 2 * c + t ** 3 * d
                                 for a, b, c, d in zip(p0, p1, p2, p3)))
            return out
        BL, BR, T = (-0.17, 0.80), (0.16, 0.74), PUNTA_GORRO
        cono = (bez(BL, (-0.15, 1.02), (0.08, 1.20), T)
                + bez(T, (0.24, 1.04), (0.17, 0.92), BR))
        cono = [self.p(x * R, y * R) for x, y in cono]
        # ala: rectangulo redondeado, apenas inclinado
        w, h, cx, cy, ang = 0.42 * R, 0.12 * R, -0.01 * R, 0.80 * R, math.radians(-10)
        rr = h / 2
        ala = []
        for sx, a0 in ((w / 2 - rr, -90), (-(w / 2 - rr), 90)):
            for i in range(17):
                a = math.radians(a0 + 180 * i / 16)
                ala.append((sx + rr * math.cos(a), rr * math.sin(a)))
        ala = [self.p(cx + x * math.cos(ang) - y * math.sin(ang),
                      cy + x * math.sin(ang) + y * math.cos(ang)) for x, y in ala]
        return cono, ala


def pieza(estrellas, con_argolla, agujeros_extra=(), anio_en_ala=None, escudo=None):
    """estrellas: lista ordenada de atras hacia adelante. La argolla va en la ultima."""
    # 1) contorno: prismas extendidos en Z (alturas distintas para que ninguna
    #    cara coincida), unidos, y despues recortados a 0..H con una sola caja.
    ext = 1.0
    cuerpo = None
    for k, e in enumerate(estrellas):
        s = prism(star_points(e.R, e.cx, e.cy, e.rot), -ext - 0.13 * k, H + ext + 0.17 * k)
        cuerpo = s if cuerpo is None else boolean(cuerpo, s, "UNION")
    frente = estrellas[-1]
    gorros = [e for e in estrellas if e.gorro]
    for k, e in enumerate(gorros):
        cono, ala = e.gorro_polys()
        cuerpo = boolean(cuerpo, prism(cono, -ext - 0.23 - k * 0.07, H + ext + 0.29), "UNION")
        cuerpo = boolean(cuerpo, prism(ala, -ext - 0.41 - k * 0.07, H + ext + 0.43), "UNION")
    if con_argolla:
        rx, ry = frente.ring_center()
        cuerpo = boolean(cuerpo, prism(circle_points(5.0, rx, ry), -ext - 0.31, H + ext + 0.37), "UNION")
    caja = prism([(-500, -500), (500, -500), (500, 500), (-500, 500)], 0, H)
    cuerpo = boolean(cuerpo, caja, "INTERSECT")

    # 2) vaciado interior de cada estrella desde z = BASE (queda el borde azul).
    #    En las de atras no se vacia la zona tapada por las de adelante.
    for k, e in enumerate(estrellas):
        hueco = prism(inset_star(e.R, e.cx, e.cy, e.rot, BORDE), BASE, H + 2 + 0.11 * k)
        for f in estrellas[k + 1:]:
            hueco = boolean(hueco, prism(star_points(f.R, f.cx, f.cy, f.rot),
                                         BASE - 1, H + 5), "DIFFERENCE")
        for g in gorros:
            cono, ala = g.gorro_polys()
            hueco = boolean(hueco, prism(cono, BASE - 1.1, H + 5.3), "DIFFERENCE")
            hueco = boolean(hueco, prism(ala, BASE - 1.2, H + 5.6), "DIFFERENCE")
        cuerpo = boolean(cuerpo, hueco, "DIFFERENCE")

    # 3) numero y leyenda en relieve
    for e in estrellas:
        l1, l2 = DATOS[e.num]
        x, y = e.p(0, e.R * 0.06)
        cuerpo = numero(cuerpo, e.num, e.R * 0.42, x, y, BASE - 0.05, H, e.rot)
        x, y = e.p(0, -e.R * 0.25)
        cuerpo = boolean(cuerpo, text(l1, e.R * 0.115, x, y, BASE - 0.05, BASE + 1.0, e.rot), "UNION")
        x, y = e.p(0, -e.R * 0.36)
        cuerpo = boolean(cuerpo, text(l2, e.R * 0.115, x, y, BASE - 0.05, BASE + 1.0, e.rot), "UNION")

    for g in gorros:
        _, ala = g.gorro_polys()
        # un poco mas chica que el contorno (escalon de ~0.3 mm) para no
        # compartir paredes con el, que confunde al booleano
        mx = sum(x for x, _ in ala) / len(ala); my = sum(y for _, y in ala) / len(ala)
        ala = [(mx + (x - mx) * 0.93, my + (y - my) * 0.88) for x, y in ala]
        cuerpo = boolean(cuerpo, prism(ala, H - 0.5, H + 0.6), "UNION")
        if anio_en_ala:
            # texto grabado en el ala, con su inclinacion, hasta la altura del
            # borde de las estrellas (z = H): el fondo queda del color de abajo
            x, y = g.p(-0.01 * g.R, 0.80 * g.R)
            cuerpo = boolean(cuerpo, text(anio_en_ala, 0.14 * g.R, x, y, H, H + 2,
                                          g.rot - 10, FONT_ANIO), "DIFFERENCE")

    # escudo en la punta de arriba de la estrella de adelante.
    # escudo = (datos, alto, y de la punta de abajo), en mm relativos a su centro.
    # Borde dorado hasta 'tope' (por defecto H + 0.6, como el ala) y campo azul a H.
    #  - escudo con estrellas: CABJ y estrellas huecas hasta BASE (amarillo)
    #  - escudo con franja: la franja queda dorada y CABJ se hunde hasta H (azul)
    if escudo:
        datos, alto, y0 = escudo[:3]
        tope = escudo[3] if len(escudo) > 3 else H + 0.6   # alto del borde del escudo
        z_campo = escudo[4] if len(escudo) > 4 else H      # alto del campo azul
        e = frente
        P = lambda pts: [e.p(x * alto, y0 + y * alto) for x, y in pts]
        franja = "franja" in datos
        cuerpo = boolean(cuerpo, prism(P(datos["contorno"]["ext"]), BASE - 0.05, tope), "UNION")
        campos = datos["campos"] if franja else [datos["campo"]]
        for k, c in enumerate(campos if z_campo < tope else []):
            cuerpo = boolean(cuerpo, prism(P(c["ext"]), z_campo, H + 2 + 0.013 * k), "DIFFERENCE")
        fondo = H if franja else BASE
        for k, l in enumerate(datos["letras"]):
            cuerpo = boolean(cuerpo, prism(P(l["ext"]), fondo, H + 2.1 + 0.01 * k), "DIFFERENCE")
            for hh in l["huecos"]:   # el agujerito de la A y los de la B
                cuerpo = boolean(cuerpo, prism(P(hh), fondo - 0.1, tope if franja else min(z_campo, tope)), "UNION")
        for k, (sx, sy, sz) in enumerate(datos.get("estrellas", [])):
            # sz = raiz del area; estrella de 5 puntas con radio interior 0.38 R
            R = sz * alto / math.sqrt(5 * 0.38 * math.sin(math.radians(36)))
            cx, cy = e.p(sx * alto, y0 + sy * alto)
            pts = []
            for i in range(10):
                r = R if i % 2 == 0 else R * 0.38
                a = math.radians(90 + e.rot) + i * math.pi / 5
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
            cuerpo = boolean(cuerpo, prism(pts, BASE, H + 2.2 + 0.003 * k), "DIFFERENCE")

    # 4) agujero de la argolla
    if con_argolla:
        rx, ry = frente.ring_center()
        cuerpo = boolean(cuerpo, prism(circle_points(2.5, rx, ry), -3, H + 3), "DIFFERENCE")
    # 5) agujeritos extra (por ejemplo, el escondido en el gorro para colgar derecho)
    for hx, hy, hr in agujeros_extra:
        cuerpo = boolean(cuerpo, prism(circle_points(hr, hx, hy, 32), -3.3, H + 3.3), "DIFFERENCE")
    return cuerpo


def export(ob, fname):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
    bmesh.ops.holes_fill(bm, edges=bm.edges, sides=0)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, fname)
    if bpy.app.version >= (4, 1, 0):
        bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)
    else:
        bpy.ops.export_mesh.stl(filepath=path, use_selection=True)
    print("OK", path)


# Agujerito escondido en el gorro de la 77 suelta, arriba de su centro de
# gravedad (colgada del pompon se inclina unos 19 grados). La 75 y la 76 no lo
# necesitan: su argolla ya esta justo arriba del centro de gravedad.
AGUJERO_GORRO_77 = (0.7, 37.0, 1.25)
# escudo de Boca en la punta de arriba de la 77 (suelta y juntas): 11.7 mm de
# alto, punta de abajo a 11.06 mm del centro de la 77. Sobresale 1 mm sobre la
# base: el borde llega a 4.0 mm, el campo queda en 3.6 mm y CABJ y las
# estrellas quedan huecas hasta la base (3 mm, amarillo)
ESCUDO_77 = (ESCUDO, 11.7, 11.06, BASE + 1.0, BASE + 0.6)
for num, R in (("75", SMALL), ("77", BIG), ("76", SMALL)):
    clear()
    extra = [AGUJERO_GORRO_77] if num == "77" else []
    export(pieza([Estrella(R, num, gorro=(num == "77"))], True, extra,
                 escudo=ESCUDO_77 if num == "77" else None), f"estrella_{num}.stl")

clear()
juntas = [Estrella(SMALL, "75", -40, -9, 8),
          Estrella(SMALL, "76", 40, -9, -8),
          Estrella(BIG, "77", 0, 0, 0, gorro=True)]   # la 77 adelante, como en la camiseta
# Agujerito escondido en el gorro, justo arriba del centro de gravedad de las
# tres estrellas juntas: colgada de ahi, la pieza queda derecha (colgada del
# pompon se inclina unos 17 grados). Diametro 2.5 mm, para hilo o tanza.
AGUJERO_GORRO = (0.4, 37.0, 1.25)
# mismo escudo que la 77 suelta (ESCUDO_77, definido arriba)
export(pieza(juntas, True, [AGUJERO_GORRO], anio_en_ala="2026", escudo=ESCUDO_77), "estrellas_juntas.stl")
# variante con el escudo de franja (mas ancho: entra con 10.6 mm de alto)
clear()
export(pieza(juntas, True, [AGUJERO_GORRO], anio_en_ala="2026", escudo=(ESCUDO_FRANJA, 10.6, 11.06)),
       "estrellas_juntas_escudo_franja.stl")
