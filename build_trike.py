import bpy
import os
import math
from mathutils import Vector

# Parametric concept model: units are metres; X forward, Y left, Z up.
P = {
    'front_x': 1.05, 'front_track': 1.42, 'front_radius': .255,
    'rear_x': -.82, 'rear_radius': .335, 'wheel_width': .085,
    'frame_z': .34, 'tube_radius': .027,
}

def clear():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for d in (bpy.data.curves, bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        pass

def mat(name, color, metallic=0., rough=.45):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.metallic, m.roughness = metallic, rough
    return m

BLACK = mat('Black_Matte', (.018,.022,.025), .55, .27)
WHITE = mat('Structural_White', (.72,.74,.72), .45, .35)
RED = mat('Spring_Red', (.55,.015,.01), .45, .28)
RUBBER = mat('Tyre_Rubber', (.008,.009,.008), .0, .62)
RIM = mat('Rim_Aluminium', (.48,.5,.5), .85, .2)
SEATMAT = mat('Seat_Black', (.025,.03,.035), .05, .65)
DISC = mat('Brake_Disc', (.22,.24,.25), .85, .22)

def collection(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c

def move_to(obj, coll):
    for c in list(obj.users_collection): c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj

def cube(name, loc, scale, material, bevel=.015, coll=None):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b=o.modifiers.new('Soft_Edges','BEVEL'); b.width=bevel; b.segments=3
    o.data.materials.append(material)
    if coll: move_to(o,coll)
    return o

def cyl(name, loc, radius, depth, material, coll=None, vertices=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o=bpy.context.object; o.name=name; o.data.materials.append(material)
    if coll: move_to(o,coll)
    return o

def tube(name, a, b, radius, material=BLACK, coll=None):
    a,b=Vector(a),Vector(b); d=b-a
    o=cyl(name,(a+b)/2,radius,d.length,material,coll)
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=d.to_track_quat('Z','Y')
    return o

def wheel(name, loc, radius, coll):
    root=bpy.data.objects.new(name,None); coll.objects.link(root); root.location=loc
    # Torus native axis Z, rotate to make axle Y.
    bpy.ops.mesh.primitive_torus_add(major_radius=radius*.84, minor_radius=radius*.16, major_segments=40, minor_segments=12, location=loc, rotation=(math.pi/2,0,0))
    tyre=bpy.context.object; tyre.name=name+'_Tyre'; tyre.data.materials.append(RUBBER); move_to(tyre,coll); tyre.parent=root
    bpy.ops.mesh.primitive_torus_add(major_radius=radius*.76, minor_radius=.012, major_segments=40, minor_segments=8, location=loc, rotation=(math.pi/2,0,0))
    rim=bpy.context.object; rim.name=name+'_Rim'; rim.data.materials.append(RIM); move_to(rim,coll); rim.parent=root
    hub=cyl(name+'_Hub',loc,.042,.12,BLACK,coll); hub.rotation_euler=(math.pi/2,0,0); hub.parent=root
    # Simplified spoke groups in XZ wheel plane.
    for i in range(12):
        ang=2*math.pi*i/12
        p=(loc[0]+math.cos(ang)*radius*.73,loc[1],loc[2]+math.sin(ang)*radius*.73)
        s=tube(name+'_Spoke_%02d'%i,loc,p,.003,RIM,coll); s.parent=root
    return root

def spring(name, a, b, coil_radius=.045, turns=8, material=RED, coll=None):
    a,b=Vector(a),Vector(b); d=b-a; length=d.length
    # Build coil about Z and orient along endpoints.
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.resolution_u=2
    sp=cu.splines.new('POLY'); n=turns*20+1; sp.points.add(n-1)
    for i in range(n):
        t=i/(n-1); ang=2*math.pi*turns*t
        sp.points[i].co=(coil_radius*math.cos(ang),coil_radius*math.sin(ang),length*t,1)
    cu.bevel_depth=.006; cu.bevel_resolution=3
    o=bpy.data.objects.new(name,cu); (coll or bpy.context.collection).objects.link(o); o.data.materials.append(material)
    o.location=a; o.rotation_mode='QUATERNION'; o.rotation_quaternion=d.to_track_quat('Z','Y')
    return o

def shock(name, a, b, coll):
    a,b=Vector(a),Vector(b); d=b-a; mid=a+d*.5
    tube(name+'_Body',a+d*.20,a+d*.72,.023,BLACK,coll)
    tube(name+'_Rod',a+d*.68,b,.011,RIM,coll)
    spring(name+'_Spring',a+d*.17,a+d*.76,.047,8,RED,coll)
    cyl(name+'_TopEye',a,.035,.022,WHITE,coll).rotation_euler=(math.pi/2,0,0)
    cyl(name+'_BottomEye',b,.035,.022,WHITE,coll).rotation_euler=(math.pi/2,0,0)

def add_label_empty(name, loc, coll):
    o=bpy.data.objects.new(name,None); coll.objects.link(o); o.location=loc; o.empty_display_type='PLAIN_AXES'; o.empty_display_size=.12; return o

clear()
frame=collection('01_FRAME'); wheels=collection('02_WHEELS'); suspension=collection('03_SUSPENSION'); cockpit=collection('04_SEAT_COCKPIT'); details=collection('05_PLACEHOLDERS')

# Wheels: rear at -X, two front at +X.
wheel('Rear_Wheel',(P['rear_x'],0,P['rear_radius']),P['rear_radius'],wheels)
wheel('Front_Left_Wheel',(P['front_x'],P['front_track']/2,P['front_radius']),P['front_radius'],wheels)
wheel('Front_Right_Wheel',(P['front_x'],-P['front_track']/2,P['front_radius']),P['front_radius'],wheels)

# Main black low central spine and white front cross beam.
tube('Frame_Main_Spine',(-.72,0,.38),(.63,0,.38),P['tube_radius'],BLACK,frame)
tube('Frame_Rear_Upper',(-.72,0,.38),(-.36,0,.72),P['tube_radius'],BLACK,frame)
tube('Frame_Rear_Lower',(-.72,0,.38),(-.36,0,.22),P['tube_radius'],BLACK,frame)
tube('Frame_Seat_Support',(-.36,0,.22),(-.15,0,.72),P['tube_radius'],BLACK,frame)
tube('Front_Crossbeam',(P['front_x']-.12,-.61,.39),(P['front_x']-.12,.61,.39),.032,WHITE,frame)
for side in (-1,1):
    y=side*P['front_track']/2
    tube('Front_Arm_%s'%('L' if side>0 else 'R'),(.63,side*.22,.36),(P['front_x'],y,.30),.025,BLACK,frame)
    tube('Front_UpperLink_%s'%('L' if side>0 else 'R'),(.63,side*.20,.48),(P['front_x'],y,.43),.020,BLACK,frame)
    tube('Front_Brace_%s'%('L' if side>0 else 'R'),(.76,side*.38,.39),(P['front_x'],y,.30),.018,BLACK,frame)
    # Inward angled shocks: endpoints give V seen from the front.
    top=(.62,side*.19,.72); bottom=(.94,y*.78,.34)
    shock('Front_Shock_'+('Left' if side>0 else 'Right'),top,bottom,suspension)

# Rear swingarm and provisional central shock.
tube('Rear_Swingarm_L',(-.22,.11,.27),(-.82,.11,.35),.025,BLACK,frame)
tube('Rear_Swingarm_R',(-.22,-.11,.27),(-.82,-.11,.35),.025,BLACK,frame)
tube('Rear_Swingarm_Cross',(-.82,-.11,.35),(-.82,.11,.35),.020,BLACK,frame)
shock('Rear_Shock',(-.30,0,.63),(-.54,0,.30),suspension)

# Reclined two-piece padded seat.
seat_back=cube('Seat_Back',(-.38,0,.73),(.065,.28,.38),SEATMAT,.035,cockpit); seat_back.rotation_euler[1]=math.radians(-24)
seat_base=cube('Seat_Base',(-.02,0,.47),(.30,.29,.06),SEATMAT,.035,cockpit); seat_base.rotation_euler[1]=math.radians(-8)
seat_root=add_label_empty('Seat',(-.2,0,.58),cockpit); seat_back.parent=seat_root; seat_base.parent=seat_root

# Simplified steering mast and handlebar.
tube('Steering_Mast',(.38,0,.48),(.48,0,.96),.022,BLACK,cockpit)
tube('Steering',(.48,-.34,.96),(.48,.34,.96),.018,BLACK,cockpit)
for y in (-.31,.31): cyl('Grip',(.48,y,.96),.022,.12,RUBBER,cockpit).rotation_euler=(math.pi/2,0,0)

# Crank and a provisional boom.
tube('Pedal_Boom',(.44,0,.42),(.82,0,.48),.027,BLACK,cockpit)
crank=cyl('Crankset',(.82,0,.48),.10,.035,DISC,cockpit,32); crank.rotation_euler=(math.pi/2,0,0)
tube('Crank_Arm_L',(.82,0,.48),(.82,.14,.48),.011,BLACK,cockpit); tube('Crank_Arm_R',(.82,0,.48),(.82,-.14,.48),.011,BLACK,cockpit)

# Placeholder attachment plates / empty locations.
for name,loc in [('Front_Suspension_Mounts',(.65,0,.62)),('Rear_Shock_Mount',(-.3,0,.63)),('Seat_Mount',(-.18,0,.34))]:
    cube(name,loc,(.055,.07,.012),WHITE,.006,details)

# Ground
bpy.ops.mesh.primitive_plane_add(size=12, location=(0,0,0)); floor=bpy.context.object; floor.name='Studio_Ground'; floor.data.materials.append(mat('Ground',(.075,.08,.085),0,.8))

# Camera: photo-like front-right view; orthographic cameras retained as scene objects.
def camera(name, loc, target, ortho=False):
    bpy.ops.object.camera_add(location=loc); c=bpy.context.object; c.name=name; c.data.type='ORTHO' if ortho else 'PERSP'; c.data.lens=52; c.data.ortho_scale=3.7
    c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler(); return c
cam=camera('Camera_Perspective',(3.0,-3.2,2.1),(.1,0,.45)); bpy.context.scene.camera=cam
camera('Camera_Front',(3.4,0,.65),(.1,0,.45),True); camera('Camera_Side',(0,-3.6,.65),(0,0,.45),True); camera('Camera_Top',(0,0,4.5),(0,0,.35),True)

# Simple studio lighting.
for name,loc,energy,size in [('Key',(2,-3,4),1100,3),('Fill',(-2,2,2.5),700,2),('Rim',(0,3,4),900,2)]:
    bpy.ops.object.light_add(type='AREA', location=loc); l=bpy.context.object; l.name=name; l.data.energy=energy; l.data.shape='DISK'; l.data.size=size; l.rotation_euler=(Vector((0,0,.4))-l.location).to_track_quat('-Z','Y').to_euler()

scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'; scene.render.resolution_x=1100; scene.render.resolution_y=800; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.render.filepath=os.path.join(os.path.dirname(__file__),'trike_preview.png')
scene.world.color=(.035,.04,.05)
scene['Model_Stage']='Parametric blockout / dimensions provisional'
scene['Coordinate_System']='X forward, Y left, Z up; units metres'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(__file__),'trike_blockout.blend'))
bpy.ops.render.render(write_still=True)
