# Estrellas de Boca 2026 (75 - 77 - 76) para colgar en el arbolito.
# Uso:  blender -b -P estrellas_boca.py -- <carpeta_salida>
# Genera: estrella_75.stl, estrella_77.stl, estrella_76.stl, estrellas_juntas.stl
#
# Impresion a 2 colores: la base (0 a 3 mm) en amarillo y en z = 3.0 mm
# se cambia a azul (borde, numeros y leyenda). Pausa / M600 en esa capa.
import bpy, bmesh, math, sys, os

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

BASE = 3.0      # espesor amarillo (mm)
RELIEVE = 1.4   # alto del borde y del numero (mm)
H = BASE + RELIEVE
BORDE = 1.8     # ancho del borde (mm)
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


def prism(pts, z0, z1, name="p"):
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


def text(body, size, x, y, z0, z1, rot=0.0):
    bpy.ops.object.text_add(location=(0, 0, 0))
    t = bpy.context.object
    t.data.body = body
    if FONT:
        t.data.font = bpy.data.fonts.load(FONT, check_existing=True)
    t.data.size = size
    t.data.align_x = "CENTER"; t.data.align_y = "CENTER"
    t.data.extrude = (z1 - z0) / 2
    bpy.ops.object.convert(target="MESH")
    t = bpy.context.object
    t.rotation_euler.z = math.radians(rot)
    t.location = (x, y, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return t


class Estrella:
    def __init__(self, R, num, cx=0.0, cy=0.0, rot=0.0):
        self.R, self.num, self.cx, self.cy, self.rot = R, num, cx, cy, rot

    def p(self, dx, dy):
        a = math.radians(self.rot)
        return (self.cx + dx * math.cos(a) - dy * math.sin(a),
                self.cy + dx * math.sin(a) + dy * math.cos(a))

    def ring_center(self):
        return self.p(0, self.R + 2.4)


def pieza(estrellas, con_argolla):
    """estrellas: lista ordenada de atras hacia adelante. La argolla va en la ultima."""
    # 1) contorno: prismas extendidos en Z (alturas distintas para que ninguna
    #    cara coincida), unidos, y despues recortados a 0..H con una sola caja.
    ext = 1.0
    cuerpo = None
    for k, e in enumerate(estrellas):
        s = prism(star_points(e.R, e.cx, e.cy, e.rot), -ext - 0.13 * k, H + ext + 0.17 * k)
        cuerpo = s if cuerpo is None else boolean(cuerpo, s, "UNION")
    frente = estrellas[-1]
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
        cuerpo = boolean(cuerpo, hueco, "DIFFERENCE")

    # 3) numero y leyenda en relieve
    for e in estrellas:
        l1, l2 = DATOS[e.num]
        x, y = e.p(0, e.R * 0.04)
        cuerpo = boolean(cuerpo, text(e.num, e.R * 0.52, x, y, BASE - 0.05, H, e.rot), "UNION")
        x, y = e.p(0, -e.R * 0.25)
        cuerpo = boolean(cuerpo, text(l1, e.R * 0.115, x, y, BASE - 0.05, BASE + 1.0, e.rot), "UNION")
        x, y = e.p(0, -e.R * 0.36)
        cuerpo = boolean(cuerpo, text(l2, e.R * 0.115, x, y, BASE - 0.05, BASE + 1.0, e.rot), "UNION")

    # 4) agujero de la argolla
    if con_argolla:
        rx, ry = frente.ring_center()
        cuerpo = boolean(cuerpo, prism(circle_points(2.6, rx, ry), -3, H + 3), "DIFFERENCE")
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


for num, R in (("75", SMALL), ("77", BIG), ("76", SMALL)):
    clear()
    export(pieza([Estrella(R, num)], True), f"estrella_{num}.stl")

clear()
juntas = [Estrella(SMALL, "75", -40, -9, 8),
          Estrella(SMALL, "76", 40, -9, -8),
          Estrella(BIG, "77", 0, 0, 0)]   # la 77 adelante, como en la camiseta
export(pieza(juntas, True), "estrellas_juntas.stl")
