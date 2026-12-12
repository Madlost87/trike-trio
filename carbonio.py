"""Fibra di carbonio a saia 2×2, con texture ripetibile incorporata nel .blend."""
import bpy
import numpy as np
from mathutils import Vector as V

UV_NAME = 'Fibra · metri'
TOWS = 8  # Multiplo di 4 per far combaciare i bordi della saia.


def twill_map():
    """R = luminosità, G = rilievo sotto resina, B = direzione dei fasci."""
    size = 512
    samples = (np.arange(size) + .5) * TOWS / size
    u, v = np.meshgrid(samples, samples)
    # Due passaggi sopra, due sotto. La fila successiva slitta di un fascio.
    warp = (np.floor(u) - np.floor(v)) % 4 < 2
    across = np.where(warp, u, v)
    along = np.where(warp, v-np.floor(u)+1, u-np.floor(v)-2) % 4
    crown = np.sin(np.pi * along / 2).clip(0, 1)
    # Riflessi longitudinali dei singoli fili con una lieve ondulazione.
    rng = np.random.default_rng(42)
    drift = .009 * np.sin(np.pi*along) * np.sin(2*np.pi*across/TOWS)
    cross = (across + drift) % 1
    edge = (4*cross*(1-cross))**.3
    fibres = rng.uniform(-1, 1, (2, size))
    idx = np.floor((across+drift)*size/TOWS).astype(int) % size
    streak = fibres[warp.astype(int), idx]
    ridge = edge * crown**.56
    texture = np.ones((size, size, 4), dtype=np.float32)
    texture[:, :, 0] = ridge*(np.where(warp, .93, .53) + .12*streak)
    texture[:, :, 1] = ridge*(.95 + .045*streak)
    texture[:, :, 2] = warp

    image = bpy.data.images.new('Saia 2×2 · tono, rilievo, direzione', width=size,
                                height=size, alpha=False, is_data=True)
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(texture.clip(0, 1).ravel())
    image.update()
    image.pack()
    return image


def carbon_fibre():
    mat = bpy.data.materials.new('Fibra di carbonio · saia 2×2 lucida')
    mat.diffuse_color = (.024, .026, .029, 1)
    mat.roughness = .14
    if not mat.node_tree:
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new

    def node(kind, label, x, y):
        n = nodes.new('ShaderNode'+kind)
        n.label = label
        n.location = (x, y)
        return n

    uv = node('UVMap', 'Sviluppo dei pannelli', -1220, 330)
    uv.uv_map = UV_NAME
    pitch = node('Value', 'Larghezza fascio (mm)', -1440, 80)
    pitch.outputs[0].default_value = 2.8
    scale = node('Math', 'Ripetizioni per metro', -1220, 80)
    scale.operation = 'DIVIDE'
    scale.inputs[0].default_value = 1000 / TOWS
    link(pitch.outputs[0], scale.inputs[1])
    tile = node('VectorMath', 'Passo della fibra', -1010, 330)
    tile.operation = 'SCALE'
    link(uv.outputs[0], tile.inputs[0])
    link(scale.outputs[0], tile.inputs['Scale'])
    tex = node('TexImage', 'Saia 2×2', -800, 330)
    tex.image = twill_map()
    tex.extension = 'REPEAT'
    link(tile.outputs[0], tex.inputs['Vector'])
    channels = node('SeparateColor', 'Tono / altezza / verso', -490, 330)
    link(tex.outputs['Color'], channels.inputs[0])

    ramp = node('ValToRGB', 'Fibre di grafite', -245, 490)
    ramp.color_ramp.elements[0].color = (.002, .0024, .003, 1)
    ramp.color_ramp.elements[1].color = (.051, .056, .064, 1)
    ramp.color_ramp.interpolation = 'EASE'
    link(channels.outputs[0], ramp.inputs[0])
    bump = node('Bump', 'Microrilievo della fibra', -210, 170)
    bump.inputs['Strength'].default_value = .38
    bump.inputs['Distance'].default_value = .00016
    link(channels.outputs[1], bump.inputs['Height'])
    rotation = node('Math', 'Alternanza a 90°', -200, -100)
    rotation.operation = 'MULTIPLY'
    rotation.inputs[1].default_value = .25
    link(channels.outputs[2], rotation.inputs[0])
    tangent = node('Tangent', 'Direzione del tessuto', -205, -320)
    tangent.direction_type = 'UV_MAP'
    tangent.uv_map = UV_NAME
    normal = node('NewGeometry', 'Superficie del trasparente', -205, -515)
    normal.hide = True

    bs = nodes.get('Principled BSDF')
    bs.location = (125, 480)
    bs.label = 'Carbonio e trasparente lucido'
    bs.inputs['Metallic'].default_value = .42
    bs.inputs['Roughness'].default_value = .34
    bs.inputs['Anisotropic'].default_value = .78
    bs.inputs['Coat Weight'].default_value = 1
    bs.inputs['Coat IOR'].default_value = 1.49
    bs.inputs['Coat Roughness'].default_value = .115
    link(ramp.outputs[0], bs.inputs['Base Color'])
    link(bump.outputs['Normal'], bs.inputs['Normal'])
    link(rotation.outputs[0], bs.inputs['Anisotropic Rotation'])
    link(tangent.outputs[0], bs.inputs['Tangent'])
    # Lo strato lucido resta liscio sopra la trama in rilievo.
    link(normal.outputs['Normal'], bs.inputs['Coat Normal'])
    nodes.get('Material Output').location = (510, 480)
    return mat


def panel_uv(o, u, v, origin=(0, 0, 0)):
    """Proiezione metrica sui due lati. Le coste hanno uno sviluppo proprio."""
    u, v = V(u).normalized(), V(v).normalized()
    n = u.cross(v)
    data = o.data
    layer = data.uv_layers.new(name=UV_NAME)
    for face in data.polygons:
        a, b = u, v
        if abs(face.normal.dot(n)) < .65:
            if abs(face.normal.dot(u)) > abs(face.normal.dot(v)):
                a = n
            else:
                b = n
        for i in face.loop_indices:
            p = data.vertices[data.loops[i].vertex_index].co - V(origin)
            layer.data[i].uv = p.dot(a), p.dot(b)


def shell_uv(o, count, across, tangent):
    """Sviluppo lungo l'arco di ogni sezione, senza stirare i bordi curvi."""
    data = o.data
    layer = data.uv_layers.new(name=UV_NAME)
    seam = across + 2  # bordo interno, sotto il cuscino
    coords = {}
    for j in range(len(data.vertices)//count):
        row = data.vertices[j*count:(j+1)*count]
        section = row[seam:] + row[:seam]
        length = 0
        for a, b in zip(section, section[1:] + section[:1]):
            coords[j, a.index] = length
            length += (b.co-a.co).length
        coords[j, -1] = length
        # Allineare il motivo sulla mezzeria, anche se la sezione si allarga.
        center = coords[j, row[across//2].index]
        for p in row:
            coords[j, p.index] -= center
        coords[j, -1] -= center
    for face in data.polygons:
        indices = list(face.vertices)
        end = len({i//count for i in indices}) == 1
        wrap = any(i%count == seam-1 for i in indices)
        for corner, i in zip(face.loop_indices, indices):
            p = data.vertices[i].co
            if end:
                # Le due testate giacciono sui piani trasversali al guscio.
                uv = (p.y, p.dot(tangent.cross(V((0, 1, 0)))))
            else:
                key = -1 if wrap and i%count == seam else i
                uv = (coords[i//count, key], p.dot(tangent))
            layer.data[corner].uv = uv
