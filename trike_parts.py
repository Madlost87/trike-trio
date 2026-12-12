"""Elementi comuni alle revisioni fotografiche. Importare dopo il reset della scena."""
from math import cos, sin, tau
import sys

import bmesh
import bpy
from mathutils import Vector as V, Matrix

SIDES = [(-1, 'DX'), (1, 'SX')]


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def material(name, color, metal=0, rough=.42):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    if not m.node_tree:
        m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = m.diffuse_color
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Roughness'].default_value = rough
    return m


white = material('Bianco verniciato', (.81, .825, .83), .24, .28)
black = material('Vernice nera', (.014, .017, .021), .48, .29)
rubber = material('Gomma', (.012, .013, .015), 0, .65)
alloy = material('Alluminio', (.57, .60, .63), .82, .25)
steel = material('Acciaio', (.29, .32, .35), .82, .31)
red = material('Molle', (.62, .018, .008), .32, .32)
fabric = material('Imbottitura', (.025, .029, .036), 0, .83)
shell = material('Scocca antracite', (.019, .021, .026), .18, .34)
ground = material('Fondale', (.47, .51, .56), 0, .91)


def obj(c, name, data, pos, mat=None, parent=None):
    o = bpy.data.objects.new(name, data)
    c.objects.link(o)
    o.parent = parent
    o.location = pos  # coordinate locali se è specificato un genitore
    if mat:
        data.materials.append(mat)
    if data is None:
        o.empty_display_size = .045
    return o


def mesh(c, name, bm, pos, mat, parent=None, bevel=0):
    data = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(data)
    bm.free()
    o = obj(c, name, data, pos, mat, parent)
    if bevel:
        mod = o.modifiers.new('Raccordi', 'BEVEL')
        mod.width, mod.segments = bevel, 3
        mod.harden_normals = True
    return o


def box(c, name, pos, size, mat, bevel=.003, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)))
    return mesh(c, name, bm, pos, mat, parent, bevel)


def member(c, name, a, b, section, mat, parent=None):
    a, b = V(a), V(b)
    d = b - a
    if isinstance(section, tuple):
        # Profilato con asse longitudinale locale X.
        o = box(c, name, (a+b)/2, (d.length, *section), mat, .004, parent)
        axis, up = 'X', 'Z'
    else:
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False,
                              segments=48 if section > .025 else 16,
                              radius1=section, radius2=section, depth=d.length)
        for f in bm.faces:
            f.smooth = len(f.verts) == 4
        o = mesh(c, name, bm, (a+b)/2, mat, parent, min(.0015, section*.09))
        axis, up = 'Z', 'Y'
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat(axis, up)
    return o


def axle(c, name, pos, radius, length, mat, parent=None):
    dy = V((0, length/2, 0))
    return member(c, name, V(pos)-dy, V(pos)+dy, radius, mat, parent)


def line(c, name, points, radius, mat, parent=None, curved=False):
    data = bpy.data.curves.new(name, 'CURVE')
    data.dimensions = '3D'
    data.bevel_depth, data.bevel_resolution = radius, 3
    data.use_fill_caps = True
    if curved:
        spline = data.splines.new('BEZIER')
        spline.bezier_points.add(len(points)-1)
        for p, xyz in zip(spline.bezier_points, points):
            p.co = xyz
            p.handle_left_type = p.handle_right_type = 'AUTO'
    else:
        spline = data.splines.new('POLY')
        spline.points.add(len(points)-1)
        for p, xyz in zip(spline.points, points):
            p.co = (*xyz, 1)
    return obj(c, name, data, (0, 0, 0), mat, parent)


def radial(r, theta, y):
    return V((r*sin(theta), y, r*cos(theta)))


def ring(c, name, parent, profile, mat, smooth=False):
    """Profilo radiale chiuso (r, y), ruotato attorno all'asse del mozzo."""
    bm = bmesh.new()
    rows = [[bm.verts.new(radial(r, tau*i/112, y)) for r, y in profile]
            for i in range(112)]
    for i, row in enumerate(rows):
        prev = rows[i-1]
        for j in range(len(row)):
            face = bm.faces.new([prev[j-1], row[j-1], row[j], prev[j]])
            face.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh(c, name, bm, (0, 0, 0), mat, parent, 0 if smooth else .0007)


def tread(c, parent, radius, width, count):
    bm = bmesh.new()
    h = .006
    for i in range(count):
        for j in range(-2, 3):
            beta = j*.37
            theta = tau*(i + (abs(j) % 2)*.49)/count
            center = radial(radius-h/2-width*.5*(1-cos(beta)), theta, width*.5*sin(beta))
            transform = (Matrix.Translation(center) @ Matrix.Rotation(theta, 4, 'Y')
                         @ Matrix.Rotation(-beta, 4, 'X')
                         @ Matrix.Rotation(.17*j*(-1)**i, 4, 'Z')
                         @ Matrix.Diagonal((radius*tau/count*.62, width*.147, h, 1)))
            bmesh.ops.create_cube(bm, size=1, matrix=transform)
    mesh(c, 'Tasselli', bm, (0, 0, 0), rubber, parent, .0008)


def wheel(c, name, pos, r, w, rim, side=0):
    root = obj(c, name, None, pos)
    hub, flange = (.024, .031) if side else (.106, .043)
    root['Formato'] = '20"' if side else '24" fat'
    root['Diametro_esterno_stimato_m'] = 2*r
    half = w*.5
    crown = r - .0045
    profile = [((crown+rim)/2 + (crown-rim)/2*cos(tau*i/32),
                half*sin(tau*i/32)) for i in range(32)]
    ring(c, 'Pneumatico', root, profile, rubber, True)
    tread(c, root, r, w, 80 if side else 84)
    lip = w*.30
    ring(c, 'Cerchio', root, [(rim+.009, -lip), (rim+.009, lip),
                              (rim-.005, lip), (rim-.012, 0), (rim-.005, -lip)],
         alloy if side else black)
    axle(c, 'Mozzo' if side else 'Motore nel mozzo', (0, 0, 0), hub,
         2*flange, black, root)
    for sign, _ in SIDES:
        axle(c, 'Flangia', (0, sign*flange, 0), hub+.004, .005, black, root)
        axle(c, 'Coperchio', (0, sign*(flange+.003), 0), hub*.82, .007, black, root)
        axle(c, 'Asse', (0, sign*(.039 if side else .084), 0), .009,
             .022 if side else .085, steel, root)
        if not side:
            for i in range(10):
                axle(c, 'Vite motore', radial(hub-.008, tau*i/10, sign*(flange+.003)),
                     .003, .003, alloy, root)
    for i in range(36):
        sign = (-1)**i
        theta = tau*i/36
        offset = (.86 if side else .40) * (-1)**(i//2)
        line(c, 'Raggio', [radial(hub, theta+offset, sign*flange),
                           radial(rim-.009, theta, 0)], .00125,
             steel if side else black, root)
    if side:
        y = -side*.046
        ring(c, 'Pista freno', root, [(.080, y-.001), (.080, y+.001),
                                       (.066, y+.001), (.066, y-.001)], steel)
        for i in range(6):
            t = tau*i/6
            member(c, 'Razza disco', radial(.019, t, y), radial(.069, t+.39, y),
                   .005, steel, root)
        axle(c, 'Portadisco', (0, y, 0), .023, .013, black, root)
    return root


def damper(links, name, start, end, coil=False, *, pin_x=False):
    a, b = V(start), V(end)
    d = b-a
    member(links, name+' corpo', a+d*.06, a+d*.68, .019, black)
    member(links, name+' stelo', a+d*.62, b, .009, steel)
    member(links, name+' collare', a+d*.61, a+d*.69, .020, black)
    pin = V((1, 0, 0) if pin_x else (0, 1, 0))
    for p in (a, b):
        member(links, name+' occhio', p-.017*pin, p+.017*pin, .014, black)
        member(links, name+' bullone', p-.0245*pin, p+.0245*pin, .007, alloy)
    if coil:
        rot = d.to_track_quat('Z', 'Y')
        steps = (8 if pin_x else 6)*24
        pts = [a+d*(.13+.65*i/steps) + rot @ V((.026*cos(tau*i/24),
                                                  .026*sin(tau*i/24), 0))
               for i in range(steps+1)]
        line(links, name+' molla', pts, .004, red)
        for t in (.11, .79):
            member(links, 'Piattello', a+d*t, a+d*(t+.035), .031, black)


def render_studio(out, stem, mid_x, mid_z, span, perspective, *, top=False,
                  focus=None, draft_name='bozza', mono_target=None, case_center=None, cover=None):
    scene = bpy.context.scene
    studio = collection('07  Studio e viste')

    def camera(name, pos, target, scale=None):
        data = bpy.data.cameras.new(name)
        cam = obj(studio, name, data, pos)
        cam.rotation_euler = (V(target)-cam.location).to_track_quat('-Z', 'Y').to_euler()
        data.lens = 62
        if scale:
            data.type, data.ortho_scale = 'ORTHO', scale
        return cam


    target = (mid_x, 0, mid_z)
    center = focus or target
    hero = camera('Prospettiva', perspective, center)
    side_cam = camera('Profilo destro', (mid_x, -4, mid_z), target, span)
    back_cam = camera('Da dietro', (-4, 0, mid_z), target, 1.17)
    camera('Da davanti', (4, 0, mid_z), target, 1.17)
    top_cam = camera('Dall’alto', (mid_x, 0, 4), (mid_x, 0, 0), span)
    if mono_target is not None:
        mono_cam = camera('Attacco mono posteriore', mono_target+V((-.38, -1, .12)),
                          mono_target, .525)
    if case_center is not None:
        # Stima della posa di foto 04 dai profili esterni delle tre ruote.
        photo = camera('Foto 04 · tre quarti', (1.795, -.687, .756), (1.126, -.029, .410))
        photo.data.lens = 22.3
        photo.rotation_euler.rotate_axis('Z', -.0283)
        front = camera('Avantreno', (2.21, -.72, .842), (1.245, 0, .394))
        inside = camera('Vano aperto', case_center+V((.50, -.245, .465)), case_center)
        case_cam = camera('Carbonio · cassettina', (1.765, -.36, .826),
                          case_center + V((0, 0, .004)))
        seat_cam = camera('Carbonio · seduta', (.77, -1.03, .819), (.857, -.032, .494))
        seat_cam.data.lens = 52
        shell_cam = camera('Carbonio · schienale', (-.41, -.839, .909), (.53, -.01, .555))
        shell_cam.data.lens = 60
    scene.camera = hero
    floor = box(studio, 'Pavimento', (0, 0, -.020), (200, 200, .04), ground, 0)
    if case_center is not None:
        # Fondale curvo per l'inquadratura verticale grandangolare.
        bm = bmesh.new()
        curve = [(2-sin(i*tau/96)*2, 2-cos(i*tau/96)*2) for i in range(25)]
        curve.append((0, 7))
        last = None
        for u, z in curve:
            row = [bm.verts.new((u-4, y, z-.0002)) for y in (-10, 10)]
            if last:
                bm.faces.new([*last, *reversed(row)]).smooth = True
            last = row
        backdrop = mesh(studio, 'Fondale foto 04', bm, (0, 0, 0), ground)
        backdrop.rotation_euler.z = -tau/8
        backdrop.hide_render = True
    scene.world = bpy.data.worlds.new('Studio')
    background = scene.world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (.58, .62, .68, 1)
    background.inputs['Strength'].default_value = .46
    for name, pos, power, size in [('Key', (-1, -2.6, 3.2), 175, 3),
                                   ('Fill', (3, -.7, 2.2), 100, 2),
                                   ('Rim', (.5, 2, 2.6), 220, 2)]:
        data = bpy.data.lights.new(name, 'AREA')
        data.energy, data.shape, data.size = power, 'DISK', size
        lamp = obj(studio, name, data, pos)
        lamp.rotation_euler = (V(center)-lamp.location).to_track_quat('-Z', 'Y').to_euler()
    if case_center is not None:
        # Riflesso stretto sul trasparente per distinguere la resina dalla fibra.
        data = bpy.data.lights.new('Riflesso sul carbonio', 'AREA')
        data.shape, data.size, data.size_y = 'RECTANGLE', .84, .065
        data.energy, data.diffuse_factor = 5.5, 0
        data.color = (1, .965, .905)
        lamp = obj(studio, data.name, data, (2.12, .695, 1.137))
        lamp.rotation_euler = (case_center-lamp.location).to_track_quat('-Z', 'Y').to_euler()
        lamp.rotation_euler.rotate_axis('Z', -.6)

    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 12
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1500, 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = f'//{stem}.png'
    bpy.context.view_layer.update()
    for o in studio.objects:
        o.hide_set(True)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.overlay.show_extras = False
            view.shading.color_type = 'MATERIAL'
            view.shading.show_cavity = True
            if case_center is not None:
                view.shading.type = 'MATERIAL'
                view.shading.studio_light = 'studio.exr'
                view.shading.studiolight_background_alpha = 0
            view.region_3d.view_rotation = hero.rotation_euler.to_quaternion()
            view.region_3d.view_location = center
            view.region_3d.view_distance = 2.5
            view.region_3d.view_perspective = 'PERSP'

    draft = '--bozza' in sys.argv
    if draft:
        scene.render.resolution_percentage = 55
        scene.cycles.samples = 3
    else:
        bpy.ops.wm.save_as_mainfile(filepath=str(out / (stem + '.blend')))

    if '--solo-blend' in sys.argv:
        return
    views = []
    if case_center is not None:
        views.extend([(seat_cam, '_seduta', 1500), (case_cam, '_carbonio', 1500),
                      (shell_cam, '_schienale', 1500),
                      (front, '_avantreno', 1500), (inside, '_vano', 1500),
                      (photo, '_foto04', 964)])
    views.extend([(hero, '', 1500), (side_cam, '_lato', 1500), (back_cam, '_retro', 960)])
    if top:
        views.append((top_cam, '_alto', 1500))
    if mono_target is not None:
        views.append((mono_cam, '_mono', 1500))
    for cam, suffix, width in views:
        scene.camera = cam
        if cover is not None:
            cover.hide_render = suffix == '_vano'
        if case_center is not None:
            backdrop.hide_render = suffix != '_foto04'
        floor.hide_render = cam.data.type == 'ORTHO'
        background.inputs['Strength'].default_value = 1.15 if floor.hide_render else .46
        scene.render.resolution_x = width
        scene.render.resolution_y = 1280 if suffix == '_foto04' else 960
        prefix = draft_name if draft else stem
        scene.render.filepath = str(out / (prefix+suffix+'.png'))
        bpy.ops.render.render(write_still=True)
