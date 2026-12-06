import bpy, math, os
from mathutils import Vector

FPS = 24
DURATION = 37
END = FPS * DURATION
OUT = os.environ.get('BLENDER_OUT', '//renders')
RES_X = int(os.environ.get('BLENDER_RES_X', '540'))
RES_Y = int(os.environ.get('BLENDER_RES_Y', '960'))

# ---------- scene helpers ----------
def clear():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    # Materials are created before clear() is called; removing them here would
    # invalidate the material references used by the scene builders below.
    for datablocks in (bpy.data.curves, bpy.data.meshes, bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)

def material(name, color, metallic=0.0, roughness=0.55, emission=None, alpha=1.0):
    m = bpy.data.materials.new('MAT_' + name)
    m.diffuse_color = (*color, alpha)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Roughness'].default_value = roughness
    bs.inputs['Metallic'].default_value = metallic
    if alpha < 1:
        bs.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'DITHERED'
    if emission:
        bs.inputs['Emission Color'].default_value = (*emission[0], 1)
        bs.inputs['Emission Strength'].default_value = emission[1]
    return m

def cube(name, loc, scale, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object; o.name = 'SM_' + name; o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new('Bevel', 'BEVEL'); mod.width = bevel; mod.segments = 3
    o.data.materials.append(mat); return o

def uv(name, loc, scale, mat, seg=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o = bpy.context.object; o.name = 'SM_' + name; o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o

def cyl_between(name, a, b, radius, mat, vertices=20):
    a, b = Vector(a), Vector(b); v = b-a; mid = (a+b)/2
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=v.length, location=mid)
    o=bpy.context.object; o.name='SM_'+name; o.data.materials.append(mat)
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=v.to_track_quat('Z','Y'); return o

def curve(name, points, bevel, mat):
    cu=bpy.data.curves.new('FX_'+name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=bevel; cu.bevel_resolution=3
    sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(points)-1)
    for bp, p in zip(sp.bezier_points, points): bp.co=p; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
    o=bpy.data.objects.new('FX_'+name,cu); bpy.context.collection.objects.link(o); o.data.materials.append(mat); return o

def look_at(obj, target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def key(obj, frame, prop='location'):
    obj.keyframe_insert(data_path=prop, frame=frame)

# ---------- materials ----------
mat_room = material('Room', (0.018,0.024,0.045), roughness=.8)
mat_bed = material('Bed', (0.12,0.075,0.07), roughness=.72)
mat_sheet = material('Sheet', (0.21,0.18,0.20), roughness=.8)
mat_skin = material('Skin', (0.52,0.30,0.24), roughness=.48, alpha=.42)
mat_skin2 = material('SkinLayer', (0.85,0.52,0.38), roughness=.5, alpha=.22)
mat_bone = material('Bone', (0.72,0.72,0.67), roughness=.6, alpha=.76)
mat_vessel = material('Vessels', (0.78,0.055,0.02), roughness=.3, emission=((1.0,.12,.015),4.5))
mat_copper = material('FeetWarm', (0.82,.22,.035), roughness=.3, emission=((1.0,.16,.02),7.0))
mat_blue = material('CoolThermal', (.03,.14,.55), roughness=.35, emission=((.02,.08,.4),2.0))
mat_orange = material('HeatFlow', (1.0,.24,.02), roughness=.3, emission=((1.0,.16,.01),5.0))
mat_glass = material('Window', (.03,.08,.16), roughness=.15, alpha=.32)
mat_white = material('Caption', (.95,.96,1.0), roughness=.6)

# ---------- world and set ----------
clear()
world=bpy.context.scene.world or bpy.data.worlds.new('World'); bpy.context.scene.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.004,.006,.015,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.12
cube('Floor',(0,0,-.35),(8,7,.25),mat_room,.15)
cube('BedBase',(0,0,.15),(4.6,2.35,.35),mat_bed,.18)
cube('Mattress',(0,0,.58),(4.35,2.15,.22),mat_sheet,.25)
cube('Pillow',(-3.1,0,.94),(1.0,1.25,.22),mat_sheet,.28)
# window and moon panel
cube('Window',(-1.2,3.7,4.2),(2.1,.08,1.7),mat_glass,.03)
moon=uv('Moon',(-2.25,3.45,5.1),(.42,.08,.42),material('Moon',(.7,.78,1.0),emission=((.4,.55,1),1.5)),24,16)
# bedside warm practical
bpy.ops.object.light_add(type='AREA', location=(4.4,-2.8,4.4)); keylight=bpy.context.object; keylight.name='LGT_Key_WarmBedside'; keylight.data.energy=480; keylight.data.shape='DISK'; keylight.data.size=3.0; keylight.data.color=(1.0,.34,.16); look_at(keylight,(0,0,.7))
bpy.ops.object.light_add(type='AREA', location=(-2.0,4.0,5.5)); moonlight=bpy.context.object; moonlight.name='LGT_Rim_CoolMoon'; moonlight.data.energy=800; moonlight.data.size=4; moonlight.data.color=(.18,.34,1.0); look_at(moonlight,(0,0,.5))

# ---------- sleeping anatomy ----------
# Body is arranged left-to-right: head, torso, legs, feet.
head=uv('SleepingHead',(-2.75,0,1.42),(.55,.62,.55),mat_skin)
torso=uv('TranslucentTorso',(-1.25,0,1.36),(1.45,.72,.58),mat_skin)
# limbs
for y in (-.48,.48):
    cyl_between('Arm',(-1.55,y,1.32),(-.2,y*1.25,1.10),.19,mat_skin)
    cyl_between('Leg',(0.0,y*.45,1.22),(2.55,y*.7,.98),.28,mat_skin)
    foot=uv('WarmFoot',(2.92,y*.7,.92),(.48,.28,.20),mat_copper)
    # subtle concentric thermal rings
    for s in (1.2,1.45,1.7):
        bpy.ops.mesh.primitive_torus_add(major_radius=.34*s, minor_radius=.018, location=(2.92,y*.7,.96), rotation=(0,0,0))
        ring=bpy.context.object; ring.name='FX_ThermalRing'; ring.scale=(1,.55,1); ring.data.materials.append(mat_orange)
# spine
for i in range(8):
    z=1.18+i*.055
    uv('Spine',(-1.35+i*.15,0,z),(.09,.09,.09),mat_bone,20,12)
# heart and vessels
heart=uv('Heart',(-1.1,-.02,1.32),(.20,.17,.20),mat_vessel)
for y in (-.48,.48):
    curve('LegVessel',[(-1.1,0,1.3),(-.3,y*.25,1.18),(1.1,y*.45,1.03),(2.75,y*.7,.96)],.035,mat_vessel)
    curve('BranchVessel',[(-.7,0,1.24),(.2,y*.3,1.13),(1.4,y*.62,1.02),(2.6,y*.72,.96)],.018,mat_vessel)
# transparent shell around body
shell=uv('AnatomyShell',(-.9,0,1.35),(3.8,1.12,.9),mat_skin2)

# ---------- chart and macro insert objects ----------
chart_panel=cube('StudyChart',(0,-.05,2.1),(2.8,.06,1.8),material('ChartPanel',(.025,.055,.11),roughness=.55),.1)
for i,(x,val) in enumerate([(-2.0,1.0),(-.3,.72),(1.4,.46)]):
    bar=cube('ChartBar',(x,-.18,1.3+i*.65),(val*.75,.05,.11),mat_orange,.05)
    cool=cube('ChartCool',(x,-.14,1.05+i*.65),(1.0,.04,.08),mat_blue,.04)
# macro vessel cross-section off to side; used in close camera
macro=uv('MacroSkin',(3.8,0,1.7),(1.8,.65,1.8),mat_skin2)
for k in range(6):
    curve('MacroVessel',[(3.2,-.35+k*.12,1.0),(3.8,-.1+k*.1,1.5),(4.35,.15+k*.08,2.35)],.045,mat_vessel)

# ---------- camera and animation ----------
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0,0,1.0)); target=bpy.context.object; target.name='EMPTY_CamTarget_Main'
bpy.ops.object.camera_add(location=(0,-9,12)); cam=bpy.context.object; cam.name='CAM_Main_Vertical'; cam.data.lens=48; cam.data.sensor_width=32
con=cam.constraints.new(type='TRACK_TO'); con.target=target; con.track_axis='TRACK_NEGATIVE_Z'; con.up_axis='UP_Y'
scene=bpy.context.scene; scene.camera=cam
# camera beats: overhead, feet thermal, profile, macro, wide comparison, chart, sock/macro, end
beats=[(1,(0,-9,12),(0,0,1.0)),(72,(2.2,-5.5,5.0),(2.6,0,1.0)),(168,(.2,-10,4.4),(-.2,0,1.1)),(264,(4.8,-4.0,2.8),(3.7,0,1.7)),(384,(1.5,-8,6.2),(0,0,1.0)),(504,(0,-7,4.2),(0,0,1.8)),(696,(3.5,-3.2,2.7),(3.8,0,1.6)),(816,(0,-9,11),(0,0,1.0)),(END,(0,-9,11),(0,0,1.0))]
for fr,loc,tgt in beats:
    cam.location=loc; key(cam,fr)
    target.location=tgt; key(target,fr)
for o in (cam,target):
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation='BEZIER'
# animate thermal emphasis
for o in bpy.data.objects:
    if o.name.startswith('SM_WarmFoot'):
        o.scale=(1,1,1); o.keyframe_insert('scale',frame=1); o.scale=(1.14,1.14,1.14); o.keyframe_insert('scale',frame=168); o.scale=(1,1,1); o.keyframe_insert('scale',frame=END)

# ---------- render settings ----------
scene.render.engine='BLENDER_EEVEE_NEXT'
scene.render.resolution_x=RES_X; scene.render.resolution_y=RES_Y; scene.render.resolution_percentage=100
scene.render.fps=FPS; scene.frame_start=1; scene.frame_end=END
# Keep the headless CI render practical while retaining Eevee lighting and glow.
try:
    scene.eevee.taa_render_samples = 8
except AttributeError:
    pass
scene.render.image_settings.file_format='PNG'; scene.render.filepath=os.path.join(OUT,'frame_')
scene.render.film_transparent=False
scene.render.image_settings.color_mode='RGBA'
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.use_file_extension=True
# Eevee bloom-like glow via compositor glare
scene.use_nodes=True
nt=scene.node_tree; nt.nodes.clear()
rl=nt.nodes.new('CompositorNodeRLayers'); glare=nt.nodes.new('CompositorNodeGlare'); glare.glare_type='FOG_GLOW'; glare.quality='HIGH'; glare.threshold=.7; glare.size=7
comp=nt.nodes.new('CompositorNodeComposite'); nt.links.new(rl.outputs['Image'],glare.inputs['Image']); nt.links.new(glare.outputs['Image'],comp.inputs['Image'])
# organize collections expected by the skills pack
for name in ('COL_Cameras','COL_Lights','COL_Anatomy','COL_Set','COL_FX'):
    if name not in bpy.data.collections:
        bpy.data.collections.new(name)
# save
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'warm_feet_sleep_explainer.blend'))
# Execute the animation render when run headlessly from GitHub Actions or Blender MCP.
bpy.ops.render.render(animation=True)
