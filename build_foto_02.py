"""Revisione 02. Telaio da HTRIKENUOVO2, finiture dalle fotografie."""
from math import atan2, cos, degrees, pi, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector as V

OUT = Path(__file__).resolve().parent
SOURCE = OUT / 'HTRIKENUOVO2.blend'
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, str(OUT))
from carbonio import UV_NAME, carbon_fibre, panel_uv, shell_uv
from trike_parts import (
    SIDES, alloy, axle, black, box, collection, damper, fabric, line,
    member, mesh, obj, red, render_studio, rubber, steel, wheel, white,
)

scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.length_unit = 'MILLIMETERS'
scene['Stato'] = '02 · struttura da trikefinal, integrazioni fotografiche indicative'
scene['Sorgente'] = SOURCE.name
frame = collection('01  Telaio · trikefinal')
rear = collection('02  Posteriore 24 fat')
front = collection('03  Anteriori 20')
susp = collection('04  Sospensioni')
seat = collection('05  Sedile')
electronics = collection('06  Vano centralina')
cover = bpy.data.collections.new('Coperchio · nascondi per vedere la centralina')
electronics.children.link(cover)
ref = collection('08  Confronto · trikefinal in filo')
ref.hide_render = True

# Solo le parti utili. Cylinder.031 è l'utensile booleano delle due orecchie.
parts = {
    'Cube.031': (frame, 'Tratto centrale'),
    'Cube.032': (frame, 'Montante posteriore'),
    'Cube.033': (frame, 'Longherone e discesa anteriore'),
    'Cube.035': (frame, 'Forcellone SX'),
    'Cube.037': (frame, 'Forcellone DX'),
    'Cube.036': (frame, 'Fazzoletto DX'),
    'Cube.038': (frame, 'Fazzoletto SX'),
    'Cube.039': (frame, 'Piastra forcellone SX'),
    'Cube.040': (frame, 'Piastra forcellone DX'),
    'Cylinder.028': (frame, 'Perno forcellone'),
    'Cube.044': (frame, 'Manicotto inferiore'),
    'Cube.047': (frame, 'Manicotto seduta'),
    'Cube.048': (frame, 'Piastra schienale', black),
    'Cube.049': (frame, 'Piastra seduta', black),
    'Cylinder.032': (frame, 'Asse schienale', steel),
    'Cylinder.033': (frame, 'Orecchia DX'),
    'Cylinder.030': (frame, 'Orecchia SX'),
}
tyres = ['Torus', 'Torus.001', 'Torus.002']
arms = ['Cylinder.015', 'Cylinder.026']  # solo i triangoli della variante totaltrike
# Il volume pieno Cube.041 resta solo come riferimento in filo.
names = [*parts, *tyres, 'Cube.041', 'Cube.043', 'Cylinder.031', *arms]
with bpy.data.libraries.load(str(SOURCE), link=False) as (available, loaded):
    missing = set(names) - set(available.objects)
    if missing:
        raise ValueError(f'Componenti mancanti in {SOURCE.name}: {sorted(missing)}')
    loaded.objects = names.copy()

src = {o.name: o for o in loaded.objects}
for o in src.values():
    ref.objects.link(o)
    o.hide_viewport = False
    o.hide_set(False)
    o.hide_render = True
    o.show_in_front = True
    o.display_type = 'WIRE'
    o.hide_select = True
bpy.context.view_layer.update()


def bounds(points):
    lo = V(tuple(min(p[i] for p in points) for i in range(3)))
    hi = V(tuple(max(p[i] for p in points) for i in range(3)))
    return (hi+lo)/2, hi-lo


def verts(name):
    o = src[name]
    return [o.matrix_world @ v.co for v in o.data.vertices]


# Come nella revisione 01, origine a terra sotto il mozzo posteriore.
# Le coordinate del file sorgente subiscono una sola traslazione, senza scala.
hub, size = bounds(verts('Torus'))
offset = V((-hub.x, -hub.y, size.z/2-hub.z))
scene['Traslazione_sorgente_m'] = list(offset)
for o in src.values():
    o.location += offset
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()


def at(x, y, z):
    """Punto espresso in mm nel riferimento originale."""
    return offset + V((x, y, z))*.001


def copy_part(key, target, label, mat=white, bevel=.0016):
    # Congela i modificatori di spessore e i fori sulla copia di lavoro.
    source = src[key].evaluated_get(dg)
    bm = bmesh.new()
    bm.from_mesh(source.data)
    bm.transform(source.matrix_world)
    mid, _ = bounds([v.co for v in bm.verts])
    bm.transform(Matrix.Translation(-mid))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    o = mesh(target, label, bm, mid, mat, bevel=bevel)
    o['Origine'] = key
    return o


for name, spec in parts.items():
    piece = copy_part(name, *spec)
    if name == 'Cube.031':
        # Le facce laterali dei tre tubi sono sovrapposte alle due giunzioni.
        # Evitare lo sfarfallio mantenendo intatto il riferimento in filo.
        piece.scale.y = .998
        piece['Nota'] = 'Rientro grafico laterale di 0,05 mm per lato'

# I centri delle gomme sono il riferimento comune per cerchi, mozzi e raggi.
centers = {}
for (s, label), name in zip([(0, '24 fat'), *SIDES], tyres):
    center, span = bounds(verts(name))
    centers[s] = center
    root = wheel(front if s else rear, 'Anteriore 20 '+label if s else 'Posteriore 24 fat',
                 center, span.z/2, span.y, .200 if s else .250, s)
    root['Origine'] = name
    root['Larghezza_m'] = span.y
    assert abs(center.z-span.z/2) < 1e-5 and abs(span.x-span.z) < 1e-5
scene['Passo_m'] = (centers[1].x + centers[-1].x)/2 - centers[0].x
scene['Carreggiata_m'] = centers[1].y - centers[-1].y


def flat_plate(c, label, profile, y, depth, mat):
    """Profilo XZ estruso lungo Y, in metri."""
    bm = bmesh.new()
    a, b = [[bm.verts.new((x, dy, z)) for x, z in profile]
            for dy in (-depth/2, depth/2)]
    bm.faces.new(a)
    bm.faces.new(b)
    for i in range(len(a)):
        bm.faces.new([a[i-1], a[i], b[i], b[i-1]])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return mesh(c, label, bm, (0, y, 0), mat, bevel=.002)


def fastener(c, label, pos, s, radius=.009):
    """Rondella e testa esagonale sui due lati del mezzo."""
    axle(c, label+' · rondella', pos, radius*1.35, .003, steel)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6,
                          radius1=radius, radius2=radius, depth=radius*.8)
    head = mesh(c, label, bm, V(pos)+V((0, s*radius*.48, 0)), black, bevel=.0006)
    head.rotation_euler.x = pi/2


def rear_shock_mount():
    """L'occhio superiore è sostenuto dal tubo inclinato del telaio."""
    beam = frame.objects['Montante posteriore']
    tube = verts('Cube.032')
    along = (tube[5]-tube[1]).normalized()
    outward = (tube[5]-tube[4]).normalized()
    edge = (tube[5]+tube[7])/2

    # Staffe sulla faccia inferiore di Cube.032, vicino all'estremità libera.
    # Posizione del perno e profilo delle staffe stimati dalla foto laterale.
    base = edge - .026*along
    pin = base + .026*outward
    profile = [(-.022, -.001), (.022, -.001)]
    for i in range(13):
        angle = pi*i/12
        profile.append((.016*cos(angle), .026+.016*sin(angle)))
    points = [u*along + v*outward for u, v in profile]
    for s, label in SIDES:
        lug = flat_plate(frame, 'Attacco alto '+label, [(p.x, p.z) for p in points],
                         s*.020, .006, white)
        lug.parent = beam
        lug.location += base-beam.location
        fastener(susp, 'Perno alto mono '+label, pin+V((0, s*.024, 0)), s, .008)
    return pin


# L'asse della ruota nel sorgente sta 15 mm sopra la faccia superiore dei bracci.
pivot, _ = bounds(verts('Cylinder.028'))
for s, label in SIDES:
    dropout = [(-.022, -.019), (-.022, .014), (-.016, .020), (.013, .020),
               (.065, -.011), (.065, -.019)]
    flat_plate(susp, 'Forcellino '+label, [(x, centers[0].z+z) for x, z in dropout],
               .107*s, .041, white)
    axle(susp, 'Estremità asse '+label, (0, s*.129, centers[0].z), .009, .014, steel)
    fastener(susp, 'Dado motore '+label, (0, s*.130, centers[0].z), s, .013)
    # Nel sorgente i piatti sono a filo con lo spigolo dei due scatolati.
    box(susp, 'Giunto '+label, at(-240, s*82, 0), (.072, .008, .048), white)
    fastener(susp, 'Perno '+label, pivot+V((0, s*.091, 0)), s, .011)
    fastener(susp, 'Vite giunto '+label, at(-218, s*86, 0), s, .006)
    fastener(susp, 'Vite braccio '+label, at(-262, s*136, 0), s, .006)
    fastener(susp, 'Vite schienale '+label, at(-120.8, s*45, 94.5), s, .007)
box(susp, 'Ponte mono', at(-291, 0, 0), (.051, .19, .047), white)
for s, label in SIDES:
    box(susp, 'Attacco basso '+label, at(-291, s*20, 28), (.039, .006, .047), white)
upper_pin = rear_shock_mount()
damper(susp, 'Mono posteriore', at(-291, 0, 36), upper_pin)


# Foto 04. Assi degli snodi in coordinate globali. I due livelli hanno
# larghezze diverse. La parte centrale resta aperta fra i profili superiori.
front_x = centers[1].x
upper_y, upper_z = .077, .425
lower_y, lower_z = .049, .245
pivot_dx = .092


def white_rail(label, y, z):
    """Profilo longitudinale a sezione quadra con foro passante visibile davanti."""
    bm = bmesh.new()
    rings = []
    for dx in (-.116, .116):
        for outer in (True, False):
            ring = []
            for i in range(32):
                u, v = cos(tau*i/32), sin(tau*i/32)
                r = .015/max(abs(u), abs(v)) if outer else .0108
                ring.append(bm.verts.new((dx, r*u, r*v)))
            rings.append(ring)
    for i, j in [(0, 1), (2, 3), (0, 2), (1, 3)]:
        a, b = rings[i], rings[j]
        for k in range(32):
            face = bm.faces.new([a[k-1], a[k], b[k], b[k-1]])
            face.smooth = i == 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return mesh(frame, label, bm, (front_x, y, z), white, bevel=.0008)


def x_bolt(label, p, sign=1):
    """Testa e rondella sul lato esterno della staffa."""
    axis = V((sign, 0, 0))
    member(susp, label+' · rondella', p+.024*axis, p+.026*axis, .010, steel)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6,
                          radius1=.0078, radius2=.0078, depth=.006)
    nut = mesh(susp, label, bm, p+.0285*axis, alloy, bevel=.0005)
    nut.rotation_euler.y = pi/2


def arm_mount(label, cx, side, y, z, direction):
    p = V((cx, side*y, z))
    inner = .053 if z == upper_z else .029
    outer = y+.015
    for sign in (-1, 1):
        # Due orecchie bianche intorno alla boccola nera del triangolo.
        box(frame, 'Staffa '+label, (cx+sign*.0218, side*(outer+inner)/2, z),
            (.0056, outer-inner, .030), white, .002)
    member(susp, 'Asse '+label, p-V((.026, 0, 0)), p+V((.026, 0, 0)), .006, steel)
    x_bolt('Bullone '+label, p, direction)


def front_arms(s, label):
    hub = centers[s]
    x = hub.x
    lo = hub+V((0, -s*.078, -.0709))
    hi = hub+V((0, -s*.0934, .0868))
    # Mantiene le sagome di totaltrike fra gli assi interni e i portamozzi.
    for key, name, joint, width, orig_y, orig_z, y, z in [
        ('Cylinder.015', 'inferiore', lo, .3696, .0787, -.0081, lower_y, lower_z),
        ('Cylinder.026', 'superiore', hi, .3542, .1018, .1506, upper_y, upper_z),
    ]:
        o = src[key]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        for v in bm.verts:
            t = min(1, max(0, (v.co.y-orig_y)/(width-orig_y)))
            v.co.y = s*(v.co.y+(1-t)*(y-orig_y)+t*(abs(joint.y)-width))
            v.co.x += x-at(559, 0, 0).x
            v.co.z += (1-t)*(z-offset.z-orig_z) + t*(hub.z-offset.z+.0164)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.transform(Matrix.Translation(-joint))
        arm = mesh(susp, 'Triangolo '+name+' '+label, bm, joint, black, bevel=.0008)
        arm['Origine'] = 'totaltrike / '+key
        arm['Nota'] = 'Snodi interni adattati ai profili della foto 04'
        for direction in (-1, 1):
            arm_mount(name+' '+label, x+direction*pivot_dx, s, y, z, direction)
    member(susp, 'Portamozzo '+label, lo, hi, .017, black)
    axle(susp, 'Supporto mozzo '+label, hub+V((0, -s*.068, 0)), .017, .051, black)
    for j in (lo, hi):
        member(susp, 'Snodo '+label, j-V((0, 0, .011)), j+V((0, 0, .011)), .016, steel)
    caliper = hub+V((-.061, -s*.046, .039))
    box(susp, 'Pinza freno '+label, caliper, (.038, .030, .056), black, .008)
    member(susp, 'Staffa pinza '+label, caliper, hi.lerp(lo, .43), .009, black)

    top = V((x, .094*s, .447))
    cross = V((x, s*lower_y, lower_z)).lerp(lo, .49)
    bottom = cross+V((0, 0, .022))
    member(susp, 'Ponte molla '+label, cross-V((.052, 0, 0)),
           cross+V((.052, 0, 0)), .0115, black)
    for sign in (-1, 1):
        box(frame, 'Attacco molla '+label, top+V((sign*.020, -s*.013, 0)),
            (.007, .057, .031), white, .003)
        box(susp, 'Staffa molla bassa '+label, bottom+V((sign*.020, 0, -.01)),
            (.007, .029, .042), black, .003)
    damper(susp, 'Ammortizzatore '+label, top, bottom, True, pin_x=True)
    x_bolt('Vite ammortizzatore alta '+label, top)
    x_bolt('Vite ammortizzatore bassa '+label, bottom)


for sign, side in SIDES:
    white_rail('Profilo superiore '+side, sign*.039, upper_z)
    white_rail('Profilo inferiore '+side, sign*.015, lower_z)
    front_arms(sign, side)
# Il montante centrale esistente chiude il retro del triangolo bianco.
box(frame, 'Traversino anteriore', (front_x+.090, 0, upper_z),
    (.030, .051, .029), white, .0014)
member(frame, 'Saetta anteriore', (front_x+.017, 0, lower_z+.009),
       (front_x+.090, 0, upper_z-.005), (.018, .016), white)


carbon = carbon_fibre()


def controller_box():
    # L'inclinazione dipende dalla faccia anteriore del tubo di Cube.033.
    tube = verts('Cube.033')
    ridge, foot = tube[4], tube[12]
    floor_z = .474
    h = ridge.z-floor_z
    setback = h*(foot.x-ridge.x)/(ridge.z-foot.z)
    depth, width, wall = .139, .252, .003
    origin = V((ridge.x+setback, 0, floor_z))
    case = obj(electronics, 'Cassettina anteriore', None, origin)
    case['Profilo'] = 'Foto 04 · retro parallelo alla discesa di Cube.033'
    case['Quote_stimate_mm'] = [1000*d for d in (depth, width, h)]
    case['Contenuto'] = 'Centralina e cablaggi indicativi'
    for x in (front_x-.056, front_x):
        box(frame, 'Traversa supporto vano', (x, 0, (upper_z+.014+floor_z)/2),
            (.038, .146, floor_z-upper_z-.013), white, .002)

    def panel(group, name, outline, y, span, side=False):
        part = flat_plate(group, name, outline, y, span, carbon)
        part.parent = case
        part.modifiers['Raccordi'].width = .0009
        if side:
            panel_uv(part, (1, 0, 0), (0, 0, 1))
        else:
            panel_uv(part, (0, 1, 0), (setback, 0, -h), (outline[2][0], 0, h))

    inside = width-2*wall
    d = depth
    k = setback
    outer = [(0, 0), (d, 0), (d-k, h-wall), (-k, h-wall)]
    for s, side in SIDES:
        panel(electronics, 'Fianco '+side, outer, s*(width-wall)/2, wall, side=True)
    panel(electronics, 'Parete posteriore inclinata',
          [(0, 0), (wall, 0), (wall-k, h-wall), (-k, h-wall)], 0, inside)
    base = box(electronics, 'Fondo vano', (d/2, 0, wall/2), (d-wall, inside, wall),
               carbon, .0007, case)
    panel_uv(base, (0, 1, 0), (1, 0, 0))
    panel(cover, 'Frontale inclinato',
          [(d-wall, 0), (d, 0), (d-k, h), (d-k-wall, h)], 0, width+.0006)
    lid = box(cover, 'Coperchio superiore', (d/2-k, 0, h-wall/2),
              (d+.002, width+.002, wall), carbon, .001, case)
    panel_uv(lid, (0, 1, 0), (1, 0, 0), (d/2, 0, 0))
    # Piastrina e due fissaggi sul fianco destro visibili nella foto.
    box(electronics, 'Piastrina laterale', (.009, -width/2-.002, .047),
        (.040, .005, .050), black, .003, case)
    box(electronics, 'Inserto laterale', (.002, -width/2-.006, .047),
        (.015, .008, .030), rubber, .002, case)
    for z in (.032, .062):
        axle(electronics, 'Vite laterale', (.022, -width/2-.006, z), .0033,
             .006, steel, case)

    # Ingombro indicativo. Nessuna connessione elettrica è dedotta dalla foto.
    box(electronics, 'Centralina', (.048, .014, .022), (.079, .148, .039),
        alloy, .004, case)
    for i in range(11):
        box(electronics, 'Aletta', (.014+.0068*i, .014, .044), (.003, .136, .008),
            alloy, .001, case)
    for y in (-.060, .088):
        box(electronics, 'Testata centralina', (.048, y, .023), (.081, .006, .040),
            black, .002, case)
    box(electronics, 'Connettore', (.059, -.071, .024), (.047, .017, .023),
        black, .002, case)
    for i, mat in enumerate((rubber, red, rubber, steel, rubber)):
        x = .041+.009*i
        line(electronics, 'Filo vano', [(x, -.077, .024), (x+.004, -.095, .029),
             (x-.012, -.109, .032+.006*i), (.005, -.101, .046+.003*i),
             (-.030, -.091, .055)], .0023, mat, case, curved=True)
    # Passacavo e guaina corta verso il telaio, senza proseguire fino ai comandi.
    axle(electronics, 'Passacavo', (-.030, -.090, .055), .008, .014, rubber, case)
    line(electronics, 'Guaina esterna', [(-.030, -.09, .055), (-.067, -.085, .062),
         (-.088, -.059, .047), (-.111, -.032, .03), (-.154, -.024, .012)],
         .0048, rubber, case, curved=True)
    return origin+V(((d-k)/2, 0, h/2))


case_center = controller_box()


def midplane(p):
    return V((p.x, 0, p.z))


def seat_shell(lower, upper, widths, tangent, normal, point):
    """Guscio continuo con risvolti sui due fianchi e dietro, aperto davanti."""
    bm = bmesh.new()
    length = (lower[1]-lower[0]).length
    lateral = V((0, 1, 0))
    path = [0, .018, .035, .053, .073, .16, .30, .49, .63, .72,
            .78, .835, .88, .92, .95, .968, .985, 1]
    across = [-1, -.92, -.72, -.45, 0, .45, .72, .92, 1]
    # Sezioni dal fondo piano alla sommità del fianco. L'arco iniziale
    # raccorda il fondo alla parete senza uno spigolo vivo sotto la seduta.
    bends = [(0, .020), (.035, .0105), (.135, .0037), (.285, .0005),
             (.53, 0), (.82, 0), (1, 0)]
    coords = {}
    grid = []
    for t in path:
        # Il bordo scende gradualmente fino al piano di appoggio delle gambe.
        f = min(1, (1-t)/.255)
        rise = f*f*(3-2*f)
        angle = min(1, t/.073)*pi/2
        half = ((1-t)*widths[0] + t*widths[1])/2
        half -= .020*max(0, 1-(1-t)/.075)**2
        slide = (upper[0].lerp(upper[1], t)-lower[0].lerp(lower[1], t)).dot(tangent)
        # Angoli posteriori arrotondati. Anche il retro segue l'inclinazione
        # della gommapiuma, che arretra rispetto alla sua base.
        x = max(t*length, .073*length) - .046*cos(angle) - .004*(1-rise)
        y = half - .027 + .033*sin(angle) - .008*(1-rise)**3
        h = (point(t, 1, 'Cuscino', 1)-lower[0]).dot(normal)
        row = []
        for j, (q, inset) in enumerate(bends):
            inset = rise*inset + (1-rise)*.020*(1-q**.52)
            frac = q*rise*(.73 + .06*sin(t*pi))
            dx = x + inset*.50*cos(angle) + slide*frac
            dy = y - inset*sin(angle)
            dz = frac*h
            if j == 0:
                row = [bm.verts.new(tangent*dx + lateral*dy*u) for u in across]
                for vertex in row:
                    coords[vertex] = (vertex.co.y, dx)
                grid.append(row)
                continue
            for sign in (-1, 1):
                prev = row[0 if sign < 0 else -1]
                v = bm.verts.new(tangent*dx + lateral*(sign*dy) + normal*dz)
                # Sviluppo lungo l’arco di ogni fianco per non stirare la fibra.
                dist = ((v.co-prev.co).cross(tangent)).length
                coords[v] = (coords[prev][0] + sign*dist, dx)
                if sign < 0:
                    row.insert(0, v)
                else:
                    row.append(v)

    def strip(a, b):
        for i in range(len(a)-1):
            bm.faces.new([a[i], a[i+1], b[i+1], b[i]])

    for a, b in zip(grid, grid[1:]):
        strip(a, b)
    # Chiudere solo dietro, raccordandosi agli stessi vertici dei due fianchi.
    rear = grid[0]
    middle = len(bends)-1
    prev = rear[middle:-middle]
    for j in range(1, len(bends)):
        left, right = rear[middle-j], rear[-1-middle+j]
        row = [left]
        for u in across[1:-1]:
            v = bm.verts.new(left.co.lerp(right.co, (u+1)/2))
            coords[v] = (v.co.y, v.co.dot(tangent))
            row.append(v)
        row.append(right)
        strip(row, prev)
        prev = row

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    center = grid[len(grid)//2][len(grid[0])//2]
    if center.normal.dot(normal) > 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.normal_update()
    uv = bm.loops.layers.uv.new(UV_NAME)
    for face in bm.faces:
        for loop in face.loops:
            loop[uv].uv = coords[loop.vert]
    # Doppia pelle con bordo pieno. Fibre in scala anche sul labbro visibile.
    rim = [e for e in bm.edges if e.is_boundary]
    inner = {v: bm.verts.new(v.co-.006*v.normal) for v in list(bm.verts)}
    for face in list(bm.faces):
        other = bm.faces.new([inner[v] for v in reversed(face.verts)])
        for old, new in zip(reversed(list(face.loops)), other.loops):
            new[uv].uv = old[uv].uv
    # Sviluppare l'intero perimetro del bordo lungo un unico nastro.
    cursor = grid[-1][0]
    distance = 0
    while rim:
        edge = next(e for e in rim if cursor in e.verts)
        rim.remove(edge)
        a, b = cursor, edge.other_vert(cursor)
        face = bm.faces.new([a, b, inner[b], inner[a]])
        da, db = distance, distance + edge.calc_length()
        for loop, xy in zip(face.loops, [(da, 0), (db, 0), (db, .006), (da, .006)]):
            loop[uv].uv = xy
        cursor, distance = b, db
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for face in bm.faces:
        face.smooth = True
    o = mesh(seat, 'Guscio seduta', bm, lower[0], carbon)
    smooth = o.modifiers.new('Raccordi scocca', 'SUBSURF')
    smooth.levels = smooth.render_levels = 2
    o['Profilo'] = 'Cube.043 · fianchi e retro avvolgenti, davanti aperto'
    return o


def upholstery(label, lower, upper, widths, rise, back=False):
    """Estrude guscio e imbottitura fra i profili XZ dei supporti."""
    tangent = (lower[1]-lower[0]).normalized()
    normal = V((-tangent.z, 0, tangent.x))
    if back:
        normal.negate()
    longitudinal = [0, .009, .028, .065, .13, .27, .49, .72, .87, .935, .972, .991, 1]
    across = [-1, -.982, -.946, -.88, -.77, -.69, -.65, -.61, -.49, -.28, 0,
              .28, .49, .61, .65, .69, .77, .88, .946, .982, 1]

    def point(t, u, layer, h):
        edge = abs(u)
        corner = max(0, 1-min(t, 1-t)/.065)**2
        half = (1-t)*widths[0]/2 + t*widths[1]/2 - .023*corner
        bowl = rise * edge**3 * (.52+.48*t)
        bottom = lower[0].lerp(lower[1], t)
        if layer == 'Guscio':
            p = bottom + normal*(.009*h)
        else:
            p = (bottom+normal*(.007 if back else .0066)).lerp(upper[0].lerp(upper[1], t), h)
            # Incavo tra zona centrale e fianchetti.
            seam = max(0, 1-abs(edge-.65)/.048)
            crown = .009*sin(pi*t) - .014*corner - .013*edge**10
            p += normal*h*(crown - .006*seam + .009*edge**3)
            half -= .004 + .009*(2*h-1)**6
            if not back:
                half -= .004*(1-h)**2
                p += normal*h*bowl
        return p + V((0, half*u, 0)) + normal*(bowl if back else 0)

    layers = [('Cuscino', fabric)]
    if back:
        layers.insert(0, ('Guscio', carbon))
    else:
        seat_shell(lower, upper, widths, tangent, normal, point)
    for layer, mat in layers:
        bm = bmesh.new()
        rows = []
        perimeter = ([(u, 0) for u in across] + [(1, h) for h in (.18, .5, .82)] +
                     [(u, 1) for u in reversed(across)] + [(-1, h) for h in (.82, .5, .18)])
        for t in longitudinal:
            rows.append([bm.verts.new(point(t, u, layer, h)) for u, h in perimeter])
        for a, b in zip(rows, rows[1:]):
            for i in range(len(a)):
                bm.faces.new([a[i-1], a[i], b[i], b[i-1]])
        # Chiudere le testate con quad per seguire anche il bordo concavo.
        for row in (rows[0], rows[-1]):
            n = len(across)
            for i in range(n-1):
                hi = 2*n+2-i
                face = [row[i], row[i+1]]
                if i == n-2:
                    face += row[n:n+3]
                face += [row[hi-1], row[hi]]
                if i == 0:
                    face += row[-3:]
                bm.faces.new(face)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        for f in bm.faces:
            f.smooth = True
        origin = lower[0]
        bm.transform(Matrix.Translation(-origin))
        o = mesh(seat, layer+' '+label, bm, origin, mat)
        if layer == 'Guscio':
            shell_uv(o, len(perimeter), len(across), tangent)
        o['Profilo'] = 'Cube.048 e foto 01' if back else 'Cube.043'
        smooth = o.modifiers.new('Bordi imbottiti', 'SUBSURF')
        smooth.levels = smooth.render_levels = 2
    # Il bordino aderisce alla superficie già smussata dell'imbottitura.
    cushion = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    for s, side in SIDES:
        seam = [(t, .5) for t in longitudinal if back or .13 <= t < .972]
        if not back:
            seam += [(.959, .42), (.967, .30), (.970, .18), (.966, .08)]
        edge = []
        for i, (t, h) in enumerate(seam):
            p = point(t, s, 'Cuscino', h) - origin
            _, p, n, _ = cushion.closest_point_on_mesh(p)
            depth = .002 if i in (0, len(seam)-1) else .0003
            edge.append(origin+p-n*depth)
        line(seat, 'Bordino '+label+' '+side, edge, .0019 if back else .0012, rubber, curved=True)


base = verts('Cube.043')
lower = [midplane(base[i]) for i in (0, 4)]
upper = [midplane(base[i]) for i in (1, 5)]
seat_dir = upper[1]-upper[0]
scene['Seduta_gradi'] = degrees(atan2(seat_dir.z, seat_dir.x))
support_dir = (lower[1]-lower[0]).normalized()
scene['Base_seduta_gradi'] = degrees(atan2(support_dir.z, support_dir.x))
upholstery('seduta', lower, upper, [abs(base[i].y)*2 for i in (0, 4)], .022)

# I due appoggi collegano direttamente il sedile al telaio.
for t, width in [(.21, .078), (.86, .248)]:
    center = lower[0].lerp(lower[1], t) - V((0, 0, .006))
    member(seat, 'Appoggio seduta', center-.022*support_dir,
           center+.022*support_dir, (width, .018), rubber)

plate = verts('Cube.048')
axis = (plate[5]-plate[4]).normalized()
normal = (plate[4]-plate[0]).normalized()
scene['Schienale_gradi_dalla_verticale'] = degrees(atan2(-axis.x, axis.z))
lower = [midplane(plate[4]) - .082*axis - .001*normal,
         midplane(plate[5]) + .071*axis - .001*normal]
upper = [p + .072*normal for p in lower]
upholstery('schienale', lower, upper, [.324, .468], .067, True)
for s, label in SIDES:
    a = midplane(plate[0]) + V((0, s*.07, 0))
    member(seat, 'Nervatura '+label, a+.016*axis, a+.292*axis, .006, black)
    for t in (.046, .254):
        p = a+t*axis+V((0, -s*.014, 0))
        member(seat, 'Vite piastra', p-.003*normal, p+.002*normal, .0045, steel)

# Trama fine sulle superfici morbide.
nodes = fabric.node_tree.nodes
noise = nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value = 220
noise.inputs['Detail'].default_value = 2
bump = nodes.new('ShaderNodeBump')
bump.inputs['Strength'].default_value = .25
bump.inputs['Distance'].default_value = .00055
fabric.node_tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
fabric.node_tree.links.new(bump.outputs['Normal'], nodes.get('Principled BSDF').inputs['Normal'])

# I triangoli precedenti servono solo durante l'importazione.
for name in arms:
    ref.objects.unlink(src[name])
src['Cylinder.031'].hide_set(True)
bpy.context.view_layer.layer_collection.children[ref.name].hide_viewport = True

render_studio(OUT, 'trike_foto_02', .57, .378, 2.10, (-1.30, -3.2, 1.53),
              top=True, draft_name='bozza_02', mono_target=upper_pin+V((.018, 0, -.012)),
              case_center=case_center, cover=cover)
