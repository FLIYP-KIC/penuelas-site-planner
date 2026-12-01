"""Author the drawing-based Kahlua house in an isolated Blender process.

/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python scripts/build_kahlua_model.py
Coordinates below are drawing feet: x right, d from rear toward the carport.
The exported GLB is metres, +Y up, carport facing -Z. No lot yaw is baked in.
"""
import bpy
import bmesh
import json
import sys
from pathlib import Path
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'models/kahlua'
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kahlua_interior
import kahlua_roof
FT = .3048
ORIGIN_X = (31 + 4/12 - 2.5)/2  # centre of total envelope, including entrance blade
FRONT = 8.51  # retain the saved front datum; rear therefore ends at +8.1016 m
ROOF = [(0,0),(25.25,0),(25.25,31),(31+4/12,31),(31+4/12,54.5),(12+5/12,54.5),(12+5/12,51),(0,51)]
FLOOR = [(0,0),(25.25,0),(25.25,31),(31+4/12,31),(31+4/12,54.5),(12+5/12,54.5),(12+5/12,50),(0,50)]
ENCLOSED = [(0,0),(25.25,0),(25.25,34.5),(12+10/12,34.5),(12+10/12,45),(0,45)]
BLADE = [(-2.5,45.5),(12+10/12,45.5),(12+10/12,46),(-2.5,46)]
WING = [(-2.5,44.5),(0,44.5),(0,45),(-2.5,45)]

def local(x,d,h=0):
    return ((ORIGIN_X-x)*FT, FRONT-(54.5-d)*FT, h)  # Blender Y becomes GLB -Z

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
scene.name='01 Kahlua | complete house'
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
materials={}
for name, color, rough in [('Plaster',(0.80,.77,.69,1),.9),('Roof',(.46,.48,.46,1),.95),
                         ('Concrete',(.56,.54,.49,1),.95),('Frames',(.80,.82,.80,1),.45),
                         ('Glazing',(.10,.22,.26,1),.28),('Entry',(.19,.21,.21,1),.4),
                         ('Trim',(.63,.57,.45,1),.85)]:
    m=bpy.data.materials.new(name);m.diffuse_color=color;m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=color
    bs.inputs['Roughness'].default_value=rough
    materials[name]=m

site_materials = tuple(materials.values())
for name, color, rough in [('Joinery',(.43,.28,.16,1),.60),('Cabinet',(.65,.47,.30,1),.76),
                           ('Counter',(.71,.72,.66,1),.52),('Closet mirror',(.42,.57,.58,1),.28),
                           ('Frosted glass',(.60,.72,.69,1),.5),('Bathroom tile',(.64,.72,.74,1),.65),
                           ('Shower',(.38,.56,.60,1),.52),('Porcelain',(.91,.93,.90,1),.30),
                           ('Metal',(.37,.44,.46,1),.32),('Appliance',(.26,.30,.31,1),.5)]:
    material=bpy.data.materials.new(name);material.diffuse_color=color;material.use_nodes=True
    shader=material.node_tree.nodes.get('Principled BSDF');shader.inputs['Base Color'].default_value=color
    shader.inputs['Roughness'].default_value=rough
    materials[name]=material

model=bpy.data.collections.new('KAHLUA | drawing exterior | metres')
scene.collection.children.link(model)

def move_to_model(o):
    for c in list(o.users_collection):c.objects.unlink(o)
    model.objects.link(o)

def box(name,x0,d0,x1,d1,z0,z1,mat='Plaster'):
    bpy.ops.mesh.primitive_cube_add(size=1,location=local((x0+x1)/2,(d0+d1)/2,(z0+z1)/2))
    o=bpy.context.object;o.name=name;o.dimensions=((x1-x0)*FT,(d1-d0)*FT,z1-z0)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(materials[mat]);move_to_model(o);return o

def slab(name,outline,z0,z1,mat):
    p=[Vector(local(x,d,z0)) for x,d in outline];n=len(p)
    vertices=[tuple(v) for v in p]+[(v.x,v.y,z1) for v in p]
    faces=[]
    for tri in tessellate_polygon([p]):
        ids=[v if isinstance(v,int) else min(range(n),key=lambda i:(p[i]-v).length) for v in tri]
        faces.extend([tuple(reversed(ids)),tuple(i+n for i in ids)])
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],faces);mesh.update()
    o=bpy.data.objects.new(name,mesh);model.objects.link(o);o.data.materials.append(materials[mat])
    return o

slab('Enclosed finished floor | Z=0 m',ENCLOSED,-.1524,0,'Concrete')
# Full covered area stays open; the room floor occupies its own L-shaped footprint.
slab('Covered slab | A101 porch 50 ft | carport -0.1524 m',FLOOR,-.28,-.1524,'Concrete')
kahlua_roof.build(model,materials['Roof'],local,ROOF,2.4384,2.5654,FT)
for i,(x0,d0,x1,d1) in enumerate([(0,0,25.25,.5),(24+10/12,.5,25.25,31),
        (24+10/12,31,31+4/12,31.5),(30+10/12,31.5,31+4/12,54),
        (12+5/12,54,31+4/12,54.5),(12+5/12,51,12+10/12,54),
        (0,50.5,12+10/12,51),(0,.5,5/12,50.5)]):
    box('Raised roof perimeter '+str(i+1),x0,d0,x1,d1,2.5654,2.7178,'Roof')
box('Entrance blade | elevation 11 ft 1 in above grade',-2.5,45.5,12+10/12,46,2.4384,3.2258,'Trim')
box('Full-height entry wing | A101 | offset from A102 band',-2.5,44.5,0,45,-.1524,3.2258,'Trim')
# Five-inch exterior wall strips; openings are actual gaps, not painted rectangles.
T=5/12
H=2.4384

def wall(name,axis,fixed,start,end,openings=(),thickness=T):
    # openings = along-start, along-end, sill, head, type
    cuts=sorted({start,end,*[v for a,b,*_ in openings for v in (a,b)]})
    for a,b in zip(cuts,cuts[1:]):
        hole=next((q for q in openings if q[0]<=a and q[1]>=b),None)
        spans=[(0,H)] if hole is None else [(0,hole[2]),(hole[3],H)]
        for lo,hi in spans:
            if hi-lo<.001:continue
            if axis=='x':box(name,a,fixed-thickness/2,b,fixed+thickness/2,lo,hi)
            else:box(name,fixed-thickness/2,a,fixed+thickness/2,b,lo,hi)
    for a,b,sill,head,kind in openings:
        # Frames and an opaque blue-grey infill avoid expensive transparency on 178 copies.
        inset=.05
        if axis=='x':
            if kind=='entry':
                centre=(a+b)/2
                box('Door 1 | 3 ft aluminum and glass leaf',centre-1.5,fixed-inset,centre+1.5,fixed+inset,sill,head,'Glazing')
                for left,right in [(a,centre-1.5),(centre+1.5,b)]:
                    box('Entry sidelight | clear opening',left,fixed-inset,right,fixed+inset,.08,head-.06,'Glazing')
                for at in [centre-1.5,centre+1.5]:box('Entry mullion',at-.06,fixed-.10,at+.06,fixed+.10,sill,head,'Frames')
                for at in [sill,head-.05,1.0]:box('Door 1 rail',centre-1.5,fixed-.10,centre+1.5,fixed+.10,at,at+.05,'Frames')
                box('Door 1 handle',centre+1.2,fixed+.10,centre+1.25,fixed+.18,.9,1.2,'Entry')
            else:
                box(name+' '+kind,a,fixed-inset,b,fixed+inset,sill,head,'Glazing' if kind=='window' else 'Entry')
            for at in [a,b]:box('Jamb',at-.06,fixed-.10,at+.06,fixed+.10,sill,head,'Frames')
            for at in [sill,head]:box('Rail',a,fixed-.10,b,fixed+.10,at,at+.035,'Frames')
            if kind=='window':
                for j in range(1,5):
                    d=a+(b-a)*j/5;box('Window division',d-.018,fixed-.11,d+.018,fixed+.11,sill,head,'Frames')
        else:
            box(name+' '+kind,fixed-inset,a,fixed+inset,b,sill,head,'Glazing')
            if kind=='door':
                box('Door 2 aluminum rail',fixed-.10,a,fixed+.10,b,1,1.05,'Frames')
                box('Door 2 handle',fixed-.18,b-.30,fixed-.10,b-.25,.9,1.2,'Entry')
            for at in [a,b]:box('Jamb',fixed-.10,at-.06,fixed+.10,at+.06,sill,head,'Frames')
            for at in [sill,head]:box('Rail',fixed-.10,a,fixed+.10,b,at,at+.035,'Frames')
            if kind=='window':
                for j in range(1,9):
                    h=sill+(head-sill)*j/9;box('Louver',fixed-.11,a,fixed+.11,b,h,h+.018,'Frames')

B_SILL=47/12*FT; B_HEAD=B_SILL+(4+7/8/12)*FT
C_SILL=71/12*FT; C_HEAD=C_SILL+(2+1.125/12)*FT
wall('Rear wall','x',.25,0,25.25,[(8+5/12,10+5/12,B_SILL,B_HEAD,'window'),(14+10/12,16+10/12,B_SILL,B_HEAD,'window')],thickness=.5)
wall('Left elevation','d',T/2,.5,44.5,[(6.5,10.5,B_SILL,B_HEAD,'window'),(22.5,25+8/12,0,2.4384,'door'),(33+1/12,37+1/12,B_SILL,B_SILL+(3+10/12)*FT,'window')])
wall('Right elevation','d',25.25-T/2,.5,34,[(6.5,10.5,B_SILL,B_HEAD,'window'),(12.5,14.5,C_SILL,C_HEAD,'window'),(18,20,C_SILL,C_HEAD,'window'),(25,31,B_SILL,B_HEAD,'window')])
wall('Principal bedroom front','x',34.5-.25,12+5/12,25.25,thickness=.5)
wall('Living room carport wall','d',12+10/12-T/2,34.5,44.5)
wall('Entry front','x',45-.25,0,12+10/12,[(5/12+3+5/12,5/12+3+5/12+5+2/12,0,2.4384,'entry')],thickness=.5)
# Storage return and column blades as drawn, not the old four free-standing posts.
box('Storage back return',25.25,31,31+4/12,31.5,-.1524,H)
box('Storage side return',30+11/12,31.5,31+4/12,39,-.1524,H)
for x in [12+5/12,30+11/12]:
    box('Carport front blade column',x,49.5,x+T,54.5,-.1524,H)
box('Entry porch column',0,48,5/12,50,-.1524,H)
# Both scenes share the editable shell and interior. Only the complete scene links the roof.
roof_parts=bpy.data.collections.new('Roof | A102')
scene.collection.children.link(roof_parts)
for part in list(model.objects):
    if part.name.startswith(('Roof field','Raised roof perimeter','Entrance blade | elevation')):
        roof_parts.objects.link(part);model.objects.unlink(part)
interior=bpy.data.collections.new('Interior | A101 and A102')
scene.collection.children.link(interior)
kahlua_interior.build(interior,local,materials,FT)

# Inspectable datum markers are empties, so they do not add visible triangles or enlarge bounds.
for name,pt in [('ORIGIN | finished floor 0 m',(0,0,0)),
                ('CARPORT FRONT | GLB faces negative Z',local((12+5/12+31+4/12)/2,54.5,-.1524)),
                ('CHECK A | rear wall 25 ft 3 in',local(0,0,0)),
                ('CHECK B | rear wall 7.6962 m',local(25.25,0,0))]:
    o=bpy.data.objects.new(name,None);model.objects.link(o);o.location=pt;o.empty_display_size=.3
scene['drawing']='A101 (2/7), A102 (3/7); SEPT 2021, visible revisions 10/JUN/22 and 22/JUN/22'
scene['construction']='Reinforced concrete and block. TIPS is proposed, not represented as approved.'
scene['floor_datum']='Finished enclosed floor 0 m; carport -0.1524 m assumed from elevation. Not site pad elevation.'
scene['coordinates']='Metres. Blender +Y front, +Z up; GLB -Z front, +Y up. No lot rotation.'
for part in scene.objects:
    if part.type=='MESH':
        bm=bmesh.new();bm.from_mesh(part.data)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(part.data);bm.free()
# A camera and lights help the next author inspect the native file; never export these.
bpy.ops.object.camera_add(location=(14,22,14));cam=bpy.context.object;cam.name='Review camera'
cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=23;scene.camera=cam
bpy.ops.object.light_add(type='AREA',location=(0,3,16));bpy.context.object.data.energy=1800;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=15
scene.world.use_nodes=True
sky=scene.world.node_tree.nodes.get('Background')
sky.inputs['Color'].default_value=(.78,.83,.90,1);sky.inputs['Strength'].default_value=.65
day_data=bpy.data.lights.new('Exterior daylight','SUN');day_data.energy=3.2;day_data.angle=.20
day=bpy.data.objects.new('Exterior daylight',day_data);scene.collection.objects.link(day)
day.rotation_euler=Vector((-.55,-.85,-.9)).to_track_quat('-Z','Y').to_euler()
scene.render.engine='CYCLES';scene.cycles.samples=24
scene.render.resolution_x=1200;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.cycles.use_denoising=True;scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=91;scene.render.filepath='//exterior.jpg'
cutaway=bpy.data.scenes.new('02 Kahlua | roof-off interior')
cutaway.unit_settings.system='METRIC';cutaway.unit_settings.scale_length=1
cutaway.collection.children.link(model);cutaway.collection.children.link(interior)
# Plan-view convention: omit the overhead cabinet to reveal the sink beneath.
overhead=interior.children['Interior | overhead cabinets']
scene.collection.children.link(overhead);interior.children.unlink(overhead)
cutaway.world=scene.world.copy();cutaway.world.use_nodes=True
background=cutaway.world.node_tree.nodes.get('Background')
background.inputs['Color'].default_value=(.85,.90,1,1);background.inputs['Strength'].default_value=.55
cam_data=bpy.data.cameras.new('A101 interior review');cam_data.type='ORTHO';cam_data.ortho_scale=18.0
plan_cam=bpy.data.objects.new('Interior camera | rear at top',cam_data);cutaway.collection.objects.link(plan_cam)
target=Vector((0,.2,.65));plan_cam.location=target+Vector((0,1.25,32))
plan_cam.rotation_euler=(target-plan_cam.location).to_track_quat('-Z','Y').to_euler();cutaway.camera=plan_cam
sun_data=bpy.data.lights.new('Cutaway daylight','SUN');sun_data.energy=3.4;sun_data.angle=.24
sun=bpy.data.objects.new('Cutaway daylight',sun_data);cutaway.collection.objects.link(sun)
sun.rotation_euler=Vector((.19,-.15,-1)).to_track_quat('-Z','Y').to_euler()
cutaway.render.engine='CYCLES';cutaway.cycles.samples=32;cutaway.cycles.use_denoising=True
cutaway.render.resolution_x=1000;cutaway.render.resolution_y=1400;cutaway.render.resolution_percentage=100
cutaway.render.image_settings.file_format='JPEG';cutaway.render.image_settings.quality=91
cutaway.render.filepath='//interior-cutaway.jpg'
cutaway['drawing']='A101 floor plan and door schedule; A102 bathroom, kitchen and cabinet details'
cutaway['interpretation']='Door swings follow the open plan symbols. Fixture profiles and finishes are schematic. Refrigerator and range are N.I.C. reference volumes.'
# Frame either native scene when opened in a fresh Blender session.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            region=area.spaces.active.region_3d;region.view_distance=22;region.view_location=(0,0,1)
            region.view_rotation=cam.rotation_euler.to_quaternion();region.view_perspective='CAMERA'
            area.spaces.active.shading.color_type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'kahlua.blend'))
if '--render-exterior' in sys.argv:
    bpy.ops.render.render(write_still=True, scene=scene.name)
if '--render-cutaway' in sys.argv:
    bpy.ops.render.render(write_still=True, scene=cutaway.name)
# Join only the export copies by material; the native file retains named editable parts.
bpy.ops.object.select_all(action='DESELECT')
export=[]
for mat in site_materials:
    copies=[]
    for original in list(model.objects)+list(roof_parts.objects):
        if original.type=='MESH' and original.data.materials[0]==mat:
            o=original.copy();o.data=original.data.copy();scene.collection.objects.link(o);copies.append(o)
    if not copies:continue
    for o in copies:o.select_set(True)
    bpy.context.view_layer.objects.active=copies[0]
    bpy.ops.object.join();o=bpy.context.object;o.name='Kahlua_'+mat.name
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    export.append(o);o.select_set(False)
for o in export:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'kahlua.glb'),export_format='GLB',use_selection=True,
                         export_yup=True,export_apply=True,export_animations=False,export_cameras=False,
                         export_lights=False,export_extras=True,export_texcoords=False)
record={'version':1,'units':'metres','drawing':scene['drawing'],'construction':scene['construction'],
        'origin':{'drawing_x_ft':ORIGIN_X,'drawing_x_sign':-1,'front_z_m':-FRONT,'finished_floor_m':0,'carport_floor_m':-.1524},
        'roof_outline_ft':ROOF,'slab_outline_ft':FLOOR,'enclosed_outline_ft':ENCLOSED,'entrance_blade_ft':BLADE,'entrance_wing_ft':WING,
        'check_dimension':{'label':'A101 rear outside wall: 25 ft 3 in','metres':25.25*FT,
                           'a':[(ORIGIN_X-0)*FT,0,54.5*FT-FRONT],
                           'b':[(ORIGIN_X-25.25)*FT,0,54.5*FT-FRONT]},
        'carport_front_local_m':[(ORIGIN_X-(12+5/12+31+4/12)/2)*FT,-.1524,-FRONT],
        'carport_outer_width_m':(18+11/12)*FT,'carport_clear_width_m':(18+1/12)*FT,
        'roof_envelope_m':[ (31+4/12)*FT,54.5*FT ],
        'total_envelope_m':[ (31+4/12+2.5)*FT,54.5*FT ],
        'materials':len(export),'notes':['Sheet 1 missing. No February 2023 revision entry visible.',
        'Aluminum-and-glass doors follow A101. Colours and opaque glazing are visualization assumptions.',
        'A102 roof has a +3 in ridge and ten labelled 0.00 in edge points. Cricket lines follow the plan; intermediate heights are interpolated. Concealed drainage routing is unverified.',
        'A101 porch floor ends at 50 ft, A102 roof at 51 ft: the 1 ft overhang is retained.',
        'Five-inch walls and blade columns are schematic; reinforcement is not modelled.',
        'A101 entry wing is at drawing depth 44.5–45 ft; A102 upper band is at 45.5–46 ft. The 1 ft (0.3048 m) offset needs confirmation. Both projections are included in fit checks.',
        'Confirm floor/carport step, roof edge, entrance blade projection and opening schedule.']}
(OUT/'model.json').write_text(json.dumps(record,indent=2)+'\n')
print('KAHLUA_EXPORT',json.dumps(record['total_envelope_m']))
