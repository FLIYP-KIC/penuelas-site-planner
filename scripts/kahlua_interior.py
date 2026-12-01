"""Kahlua interior in drawing feet. A101 sets the layout; A102 details the fixtures."""
import math

import bpy
from mathutils import Vector


class Fittings:
    def __init__(self, root, local, materials, foot):
        self.root = root
        self.local = local
        self.materials = materials
        self.foot = foot

    def group(self, name):
        self.collection = bpy.data.collections.new(name)
        self.root.children.link(self.collection)

    def mesh(self, name, coords, faces, material):
        points = [Vector(self.local(x, d, z * self.foot)) for x, d, z in coords]
        origin = sum(points, Vector()) / len(points)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([p - origin for p in points], [], faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        obj.location = origin
        obj.data.materials.append(self.materials[material])
        self.collection.objects.link(obj)
        return obj

    def box(self, name, x0, d0, x1, d1, z0, z1, mat):
        coords = [(x, d, z) for z in (z0, z1)
                  for x, d in ((x0,d0),(x1,d0),(x1,d1),(x0,d1))]
        return self.mesh(name, coords, [(0,3,2,1),(4,5,6,7),(0,1,5,4),
                                        (1,2,6,5),(2,3,7,6),(3,0,4,7)], mat)

    def round_part(self, name, x, d, rings, mat, sides=32):
        """Closed oval section. Reversing radii inside the rim forms a recessed bowl."""
        coords = []
        for rx, rd, z in rings:
            for i in range(sides):
                angle = 2 * math.pi * i / sides
                coords.append((x + rx * math.cos(angle), d + rd * math.sin(angle), z))
        faces = [tuple(reversed(range(sides)))]
        for row in range(len(rings)-1):
            for i in range(sides):
                a = row*sides+i
                b = row*sides+(i+1)%sides
                faces.append((a,b,b+sides,a+sides))
        faces.append(tuple(range(len(coords)-sides,len(coords))))
        return self.mesh(name, coords, faces, mat)


def hinged_leaf(fit, name, hinge_x, hinge_d, along, sign):
    """Schedule type 3, 3 ft leaf in its drawn open position, 7 ft 11 in high."""
    width, thickness = 3, 1.375/12
    if along == 'x':
        x0, x1 = sorted((hinge_x, hinge_x+sign*width))
        d0, d1 = hinge_d, hinge_d+thickness
    else:
        x0, x1 = hinge_x, hinge_x+thickness
        d0, d1 = sorted((hinge_d, hinge_d+sign*width))
    door = fit.box(name, x0,d0,x1,d1, 1/48,7+11/12+1/48, 'Joinery')
    door['schedule'] = 'A101 door 3; shown open as drawn'


def sliding_front(fit, name, x, d, span, along, mat):
    # A101 tags 4/5/6. Leaf widths include the 2 in overlap from the printed door schedule. Track depth is schematic.
    for i, (a,b) in enumerate(((0,span/2+1/12),(span/2-1/12,span))):
        offset = i*.095
        if along == 'd':
            bounds = (x+offset,d+a,x+offset+.08,d+b)
        else:
            bounds = (x+a,d+offset,x+b,d+offset+.08)
        fit.box(name+' leaf '+str(i+1), *bounds,.04,7+11/12,mat)


def partitions(fit):
    fit.group('Interior | partitions and hinged doors')
    wall = lambda name,a,b,c,d: fit.box(name,a,b,c,d,0,8,'Plaster')
    inner_left, inner_right = 5/12, 25.25-5/12
    spine_left, spine_right = 12+5/12,12+10/12
    wall('Rear bedrooms | dividing wall',spine_left,.5,spine_right,11)
    wall('Rear west bedroom | hall wall',inner_left,10.5,9.25,11)
    wall('Rear east bedroom | hall wall',16,10.5,inner_right,11)
    wall('Primary bedroom | hall and living partition',spine_left,16,spine_right,34)
    wall('Bathrooms | jamb between entries',16,14+2/12,16.5,18+4/12)
    wall('Bathrooms | shared plumbing wall',16.5,16,inner_right,16.5)
    wall('Primary closet | back wall',16,21.5,inner_right,22)
    wall('Primary closet | return',16,22,16.5,24)
    wall('Laundry | short return',inner_left,13.5,inner_left+2.5,14)
    # The primary bedroom, dressing passage and second bath share one entry from the hall.
    hinged_leaf(fit,'Rear west bedroom | door 3',spine_left-.20,10.5,'d',-1)
    hinged_leaf(fit,'Rear east bedroom | door 3',spine_right+.075,10.5,'d',-1)
    hinged_leaf(fit,'Primary bedroom | door 3',spine_right+.075,16.20,'d',1)
    hinged_leaf(fit,'Hall bathroom | door 3',16.35,11.08,'x',1)
    hinged_leaf(fit,'Primary bathroom | door 3',16.35,21.33,'x',1)
    fit.group('Interior | closets')
    for side, left, right, front in [('West',10+5/12,spine_left,10+5/12),
                                      ('East',spine_right,14+10/12,14+10/12-.17)]:
        wall(side+' closet | return',left,6+10/12,right,7+4/12)
        sliding_front(fit,side+' rear closet | type 4',front,.5+2/12,6,'d','Closet mirror')
    sliding_front(fit,'Primary closet | type 6',16.5+2/12,23.83,8,'x','Closet mirror')
    sliding_front(fit,'Laundry | type 5',inner_left+2.5,13.77,4+8/12,'x','Frosted glass')


def sink(fit, name, x, d, rx, rd, height, mat):
    rings=[(.62*rx,.62*rd,height-.42),(.96*rx,.96*rd,height-.09),
           (rx,rd,height),(.87*rx,.87*rd,height),(.70*rx,.70*rd,height-.19),
           (.26*rx,.26*rd,height-.34)]
    fit.round_part(name,x,d,rings,mat)
    fit.round_part(name+' | drain',x,d,[(.055,.055,height-.341),(.055,.055,height-.335)],'Metal',16)


def bathrooms(fit):
    inner_right=25.25-5/12
    for name,start,wall,sign in [('Hall bath',11,16,-1),('Primary bath',16.5,16.5,1)]:
        fit.group('Interior | '+name)
        finish='Bathroom tile'
        fit.box(name+' | floor',16.5,start,inner_right,start+5,.002,.012,finish)
        # A102 dimensions from inside jamb: sink 1 ft 6 in, WC another 2 ft 5 in,
        # 2 ft 6 in shower at the far end, tiled return up to 5 ft 3 in.
        sx=18
        sy=wall+sign*.71
        fit.round_part(name+' | pedestal',sx,sy,[(.30,.31,.015),(.20,.23,1.85),(.36,.36,2.25)],'Porcelain')
        sink(fit,name+' | lavatory',sx,sy,.82,.67,2.65,'Porcelain')
        fit.box(name+' | tap',sx-.05,wall+sign*.25-.06,sx+.05,wall+sign*.25+.06,2.6,2.94,'Metal')
        tx=sx+2+5/12
        ty=wall+sign*1.31
        fit.round_part(name+' | WC pedestal',tx,ty,[(.47,.61,.012),(.38,.43,.60),(.49,.65,1.10)],'Porcelain')
        sink(fit,name+' | WC bowl',tx,ty,.67,.89,1.46,'Porcelain')
        da,db=sorted((wall+sign*.06,wall+sign*.64))
        fit.box(name+' | cistern',tx-.63,da,tx+.63,db,1.16,2.40,'Porcelain')
        shower=inner_right-2.5
        fit.box(name+' | shower pan',shower,start,inner_right,start+5,.014,.055,'Shower')
        fit.box(name+' | shower curb',shower,start,shower+.16,start+5,.055,8/12,'Bathroom tile')
        fit.box(name+' | tiled shared wall',shower,min(wall,wall+sign*.02),inner_right,max(wall,wall+sign*.02),.056,5.25,'Shower')
        fit.round_part(name+' | shower drain',inner_right-1,start+2.5,[(.10,.10,.055),(.10,.10,.062)],'Metal',16)


def kitchen(fit):
    fit.group('Interior | kitchen and laundry')
    wall=5/12
    # A102: 2 ft wall counter, 3 ft 6 in aisle, 3 ft island including the 1 ft overhang.
    island=wall+2+3.5
    fit.box('Island | cabinet base',island+.06,17.04,island+1.96,22.46,.03,2.85,'Cabinet')
    fit.box('Island | 5 ft 6 in worktop',island,17,island+3,22.5,2.85,3,'Counter')
    fit.box('Island | range position (N.I.C.)',island+.06,18.5,island+1.96,21,3,3.035,'Appliance')
    for x in (island+.55,island+1.43):
        for d in (19.03,20.44):
            fit.round_part('Range | schematic cook zone',x,d,[(.29,.29,3.035),(.29,.29,3.044)],'Metal',20)
    # Leave a real opening in the counter and the cabinet for the double sink.
    fit.box('Sink base | left gable',wall,17,wall+2,17.08,.03,2.85,'Cabinet')
    fit.box('Sink base | right gable',wall,22.42,wall+2,22.5,.03,2.85,'Cabinet')
    fit.box('Sink base | front',wall+1.87,17.08,wall+1.94,22.42,.03,2.85,'Cabinet')
    for name,x0,d0,x1,d1 in [('rear',wall,17,wall+2,18.32),('front',wall,21.14,wall+2,22.5),
                             ('wall strip',wall,18.32,wall+.27,21.14),('rim',wall+1.69,18.32,wall+2,21.14)]:
        fit.box('Sink counter | '+name,x0,d0,x1,d1,2.85,3,'Counter')
    fit.box('Double sink | mounting flange',wall+.27,18.32,wall+1.69,21.14,2.53,2.58,'Metal')
    for d in (19.03,20.43):
        sink(fit,'Kitchen | sink bowl',wall+.98,d,.72,.71,3.01,'Metal')
    fit.box('Kitchen | faucet',wall+.21,19.68,wall+.34,19.81,3,3.82,'Metal')
    fit.box('Kitchen | spout',wall+.21,19.68,wall+.95,19.81,3.72,3.82,'Metal')
    fit.box('Kitchen | refrigerator position (N.I.C.)',wall+.02,14.06,wall+2.42,16.94,.02,6.05,'Appliance')
    fit.box('Laundry | utility sink base',wall+.08,11.36,wall+1.77,13.27,.02,2.42,'Cabinet')
    sink(fit,'Laundry | utility sink',wall+.93,12.32,.87,1.02,2.82,'Porcelain')
    fit.box('Laundry | washer position',5.12,11.06,7.57,13.38,.02,3.04,'Appliance')
    fit.round_part('Laundry | top lid',6.34,12.25,[(.77,.82,3.04),(.77,.82,3.05)],'Metal')
    fit.box('Laundry | end cabinet',7.64,11,9.25,14,.03,7.90,'Cabinet')
    fit.group('Interior | overhead cabinets')
    fit.box('Kitchen | upper cabinet',wall,17,wall+1,22.5,4.5,6.5,'Cabinet')


def build(root, local, materials, foot):
    fit=Fittings(root,local,materials,foot)
    partitions(fit)
    bathrooms(fit)
    kitchen(fit)
