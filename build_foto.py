"""Ricostruzione fotografica 01. Eseguire in una scena Blender vuota."""
import math
import sys
from pathlib import Path
from math import radians, sin
import bpy
import bmesh
from mathutils import Vector as V

OUT = Path(__file__).resolve().parent
# Metri. Origine sotto il mozzo posteriore, X avanti, Y a sinistra.
# 20" davanti, 24" fat dietro. Le sigle nominali non danno il diametro esterno.
PASSO = 1.15
CARREGGIATA = .84
R_POST, R_ANT = .350, .255
CERCHIO_POST, CERCHIO_ANT = .250, .200  # raggi visibili stimati
L_POST, L_ANT = .105, .054
PERNO = (.565, 0, .35)
SEDUTA = (.61, 0, .418)
INCLINAZIONE = 39
SCHIENALE = 35  # rispetto alla verticale

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene['Stato'] = 'Foto 01 | 20" anteriori, 24" fat posteriore. Quote metriche stimate.'
scene['Passo_m'] = PASSO
scene['Carreggiata_m'] = CARREGGIATA


sys.path.insert(0, str(OUT))
from trike_parts import (
    SIDES, alloy, axle, black, box, collection, damper, fabric, line, member,
    mesh, obj, render_studio, rubber, shell, steel, wheel, white,
)

frame = collection('01  Telaio e forcellone')
rear = collection('02  Ruota posteriore')
front = collection('03  Ruote anteriori')
links = collection('04  Sospensioni e sterzo')
seat = collection('05  Sedile')
bar = collection('06  Manubrio e comandi')

wheel(rear, 'Posteriore 24 fat', (0, 0, R_POST), R_POST, L_POST, CERCHIO_POST)
for sign, label in SIDES:
    wheel(front, 'Anteriore 20 ' + label, (PASSO, sign*CARREGGIATA/2, R_ANT),
          R_ANT, L_ANT, CERCHIO_ANT, sign)


# Forcellone scatolato, con traversa oltre il battistrada.
axle(frame, 'Perno forcellone', PERNO, .029, .242, white)
for s, label in SIDES:
    y = s*.095
    member(frame, 'Forcellone '+label, (.026, y, R_POST), (.40, y, .354),
           (.044, .049), white)
    member(frame, 'Raccordo '+label, (.39, y, .354), (.57, y, PERNO[2]),
           (.048, .052), white)
    box(frame, 'Forcellino '+label, (.014, y, R_POST), (.078, .014, .049), white, .009)
    axle(frame, 'Dado asse '+label, (0, s*.112, R_POST), .012, .024, black)
    axle(frame, 'Testa perno '+label, (.565, s*.122, PERNO[2]), .012, .007, alloy)
box(frame, 'Ponte forcellone', (.412, 0, .354), (.052, .19, .05), white)
member(frame, 'Montante posteriore', PERNO, (.477, 0, .555), (.058, .047), white)
damper(links, 'Mono posteriore', (.417, 0, .382), (.486, 0, .53))
box(frame, 'Attacco inferiore mono', (.417, 0, .378), (.044, .042, .027), white)
box(frame, 'Attacco superiore mono', (.486, 0, .53), (.045, .059, .042), white)

# Parte centrale e punti di attacco in parte nascosti nelle fotografie.
nose = (PASSO-.07, 0, .46)
member(frame, 'Longherone', PERNO, (.705, 0, .335), (.086, .06), white)
member(frame, 'Longherone inclinato', (.68, 0, .335), nose, (.085, .06), white)
member(frame, 'Base sedile', PERNO, SEDUTA, (.064, .052), white)
member(frame, 'Traversa sedile', (.61, -.172, .393), (.61, .172, .393),
       (.038, .044), black)
for s, label in SIDES:
    member(frame, 'Sostegno seduta '+label, (.619, s*.112, .393),
           (.92, s*.112, .642), (.026, .035), black)
    member(frame, 'Staffa seduta '+label, (.839, 0, .39), (.92, s*.112, .642),
           .013, black)
    member(frame, 'Supporto schienale '+label, (.48, 0, .54),
           (.513, s*.128, .576), .013, black)


def front_end():
    x, z = PASSO, R_ANT
    box(frame, 'Culla anteriore', (x-.045, 0, z+.046), (.232, .275, .13), black, .018)
    for offset in (-.148, .06):
        box(frame, 'Traversa inferiore', (x+offset, 0, z-.036),
            (.037, .268, .079), black, .006)
    member(frame, 'Collo telaio', nose, (x, 0, z+.08), (.10, .066), white)
    box(frame, 'Piastra superiore', (x-.06, 0, .447), (.164, .26, .03), white)
    for s, label in SIDES:
        y = s*(CARREGGIATA/2-.090)
        lo = (x, y, z-.088)
        hi = (x-.012, y, z+.081)
        member(links, 'Portamozzo '+label, lo, hi, .018, black)
        axle(links, 'Fuso '+label, (x, y+s*.02, z), .017, .066, black)
        box(links, 'Pinza '+label, (x-.062, y+s*.044, z+.039),
            (.036, .032, .055), black, .008)
        member(links, 'Staffa pinza '+label, (x-.062, y+s*.044, z+.039),
               (x, y, z+.022), .01, black)
        for joint, level, r in [(lo, z-.056, .013), (hi, z+.092, .011)]:
            for offset in (-.148, .06):
                start = (x+offset, s*.12, level)
                member(links, 'Braccio '+label, start, joint, r, black)
                member(links, 'Snodo '+label, V(joint)-V((0, 0, .012)),
                       V(joint)+V((0, 0, .012)), .016, steel)
        arm = (x-.08, y, z-.017)
        member(links, 'Leva sterzo '+label, (x, y, z), arm, .009, black)
        member(links, 'Tirante '+label, (x-.135, .075*s, z+.009), arm, .006, steel)
        bottom = V((x-.148, s*.12, z-.056)).lerp(V(lo), .58)
        member(links, 'Supporto molla '+label, (x-.06, s*.11, z+.095),
               (x-.06, s*.11, .45), (.029, .028), black)
        damper(links, 'Anteriore '+label, (x-.06, s*.11, .454), bottom, True)
        line(links, 'Guaina freno '+label, [(x-.062, y+s*.044, z+.05),
             (x-.082, y*.86, z+.158), (x-.14, s*.12, .43)], .0028, rubber, curved=True)


front_end()


def cushion(name, parent, length, widths, lower, upper, curl, mat):
    """Sezioni trasversali con bordi rialzati e angoli arrotondati."""
    bm = bmesh.new()
    rows = []
    for t, inset in [(0, .022), (.018, .008), (.055, 0), (.28, 0), (.60, 0),
                     (.90, 0), (.965, .003), (.99, .010), (1, .023)]:
        half = (widths[0]*(1-t)+widths[1]*t)/2-inset
        row = []
        for height, order in [(lower, range(-8, 9)), (upper, range(8, -9, -1))]:
            for j in order:
                u = j/8
                rise = curl*abs(u)**3*(.65+.35*t)
                if mat == fabric and abs(height) > .04:
                    rise += math.copysign(.012*sin(math.pi*t) - inset*.54
                                          - .011*abs(u)**10, height)
                row.append(bm.verts.new((t*length, half*u, height+rise)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a)):
            bm.faces.new([a[i-1], a[i], b[i], b[i-1]]).smooth = True
    for end in (rows[0], rows[-1]):
        bm.faces.new(end)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh(seat, name, bm, (0, 0, 0), mat, parent, min(.015, abs(upper-lower)*.44))
    if mat == fabric:
        for s, _ in SIDES:
            edge = [(length*t, s*((widths[0]*(1-t)+widths[1]*t)/2-.001),
                     curl*(.65+.35*t)+(upper+lower)*.5)
                    for t in (.06, .3, .6, .9, .955)]
            line(seat, 'Bordino laterale', edge, .002, shell, parent, curved=True)


base = obj(seat, 'Seduta', None, SEDUTA)
base.rotation_euler.y = radians(-INCLINAZIONE)
cushion('Guscio seduta', base, .484, (.378, .35), -.023, .001, .022, shell)
cushion('Cuscino seduta', base, .480, (.37, .345), -.003, .064, .022, fabric)
back = obj(seat, 'Schienale', None, (.562, 0, .433))
back.rotation_euler.y = radians(-90-SCHIENALE)
cushion('Scocca schienale', back, .393, (.322, .472), -.002, .015, -.069, shell)
cushion('Cuscino schienale', back, .39, (.317, .46), -.067, .001, -.069, fabric)
box(seat, 'Piastra retro schienale', (.142, 0, .015), (.264, .158, .014),
    black, .006, back)
for s, label in SIDES:
    box(seat, 'Nervatura '+label, (.147, s*.076, .023), (.272, .011, .015),
        shell, .004, back)
    for t in (.055, .236):
        member(seat, 'Fissaggio', (t, s*.076, .029), (t, s*.076, .032),
               .005, steel, back)


def controls():
    x = PASSO-.15
    member(bar, 'Piantone', nose, (x, 0, .842), .019, black)
    member(bar, 'Attacco', (x, 0, .842), (x-.046, 0, .842), .02, black)
    axle(bar, 'Morsetto', (x-.046, 0, .842), .023, .052, steel)
    path = [(x-.046, 0, .842), (x-.044, .115, .842), (x-.058, .202, .869),
            (x-.08, .27, .88), (x-.109, .368, .88)]
    line(bar, 'Manubrio', [(a, -b, c) for a, b, c in path[:0:-1]]+path,
         .012, black, curved=True)
    for s, label in SIDES:
        grip = (x-.079, s*.263, .879)
        member(bar, 'Manopola '+label, grip, (x-.11, s*.371, .879), .021, rubber)
        member(bar, 'Comando '+label, (x-.064, s*.218, .873), grip, .019, black)
        line(bar, 'Leva freno '+label, [(x-.07, s*.242, .88), (x-.021, s*.26, .872),
             (x-.021, s*.31, .864), (x-.042, s*.355, .861)], .006, black, curved=True)
        line(bar, 'Cavo '+label, [(x-.05, s*.243, .874), (x+.075, s*.179, .80),
             (x+.096, s*.121, .621), (PASSO-.14, s*.12, .43)], .0026, rubber, curved=True)
    member(bar, 'Staffa telefono', (x-.046, .105, .842), (x-.054, .105, .898),
           .011, black)
    box(bar, 'Portatelefono', (x-.056, .105, .899), (.034, .131, .036), black, .008)
    for s, _ in SIDES:
        box(bar, 'Gancio telefono', (x-.056, .105+s*.063, .917),
            (.038, .009, .049), rubber, .004)


controls()
render_studio(OUT, 'trike_foto_01', .53, .45, 1.98, (-1.36, -2.95, 1.49),
              focus=(.555, 0, .43))
