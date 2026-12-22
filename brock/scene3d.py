"""Path-traced (Blender/Cycles) 3D layers for the ep.2 'v3' thumbnails.
1 unit = 100 px of the 1280x720 frame on the plane y=0; X = (px-640)/100, Z = (360-py)/100.
usage: <venv with bpy>/python scene3d.py <debt_bg|debt_type|wall|pitch_type> [res%] [samples]
"""
import bpy, sys, math, random, os
MODE = sys.argv[1]
RES = int(sys.argv[2]) if len(sys.argv) > 2 else 50
SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 96
HERE = os.path.dirname(os.path.abspath(__file__))
D = 15.0
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection


def link(name, data):
    o = bpy.data.objects.new(name, data)
    col.objects.link(o)
    return o


def P(px, py, y=0.0):
    return ((px - 640) / 100, y, (360 - py) / 100)


cam = link('cam', bpy.data.cameras.new('cam'))
cam.location = (0, -D, 0)
cam.rotation_euler = (math.pi / 2, 0, 0)
cam.data.sensor_width = 36
cam.data.lens = 36 * D / 12.8
sc.camera = cam
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 6
sc.cycles.volume_bounces = 0
sc.cycles.sample_clamp_indirect = 6
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 2560, 1440, RES
sc.view_settings.view_transform = 'Standard'
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.color_depth = '16'
w = bpy.data.worlds.new('w')
sc.world = w
w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.004, 0.004, 0.006, 1)


def mat(name, base=(1, 1, 1), rough=0.3, metal=0.0, coat=0.0, emit=None, es=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.05
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = es
    return m


def area(loc, target, size, power, color=(1, 1, 1), sy=None, cam_vis=False):
    from mathutils import Vector
    l = bpy.data.lights.new('a', 'AREA')
    l.shape = 'RECTANGLE'
    l.size, l.size_y = size, sy or size
    l.energy, l.color = power, color
    o = link('a', l)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = cam_vis
    return o


FONT = bpy.data.fonts.load(os.path.join(HERE, 'fonts/Urbanist-Black-static.ttf'))


def text3d(s, left, top, width, depth, face, side, bevel=0.025, y=0.0, track=0.94, yscale=1.0):
    """Extruded type whose ink box starts at px (left, top) and is `width` px wide. Returns the ink bottom in px."""
    c = bpy.data.curves.new(s, 'FONT')
    c.body, c.font, c.size, c.space_character = s, FONT, 1.0, track
    c.resolution_u = 24
    o = link(s, c)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    xs = [v.co.x for v in me.vertices]
    k = width / 100 / (max(xs) - min(xs))
    c.size = k
    c.extrude, c.bevel_depth, c.bevel_resolution = depth / 2, bevel, 5
    c.offset = -bevel * 0.6
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    xs, ys = [v.co.x for v in me.vertices], [v.co.y for v in me.vertices]
    x0, y1, y0 = min(xs), max(ys), min(ys)
    me.materials.clear()
    me.materials.append(face)
    me.materials.append(side)
    for p in me.polygons:
        p.material_index = 0 if p.normal.z > 0.72 else 1
        p.use_smooth = abs(p.normal.z) < 0.999
    o = link(s, me)
    o.rotation_euler = (math.pi / 2, 0, 0)
    o.scale = (1, yscale, 1)
    px = P(left, top, y)
    o.location = (px[0] - x0, y + depth / 2, px[2] - y1 * yscale)
    return top + (y1 - y0) * yscale * 100


def slab(x0, y0, x1, y1, depth, m, y=0.0, r=0.12):
    me = bpy.data.meshes.new('slab')
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bm.to_mesh(me)
    o = link('slab', me)
    a, b = P(x0, y0), P(x1, y1)
    o.scale = (b[0] - a[0], depth, a[2] - b[2])
    o.location = ((a[0] + b[0]) / 2, y + depth / 2, (a[2] + b[2]) / 2)
    me.transform(o.matrix_basis.inverted() @ o.matrix_basis)
    # apply the scale so the bevel stays round
    for v in me.vertices:
        v.co = (v.co.x * o.scale.x, v.co.y * o.scale.y, v.co.z * o.scale.z)
    o.scale = (1, 1, 1)
    bv = o.modifiers.new('b', 'BEVEL')
    bv.width, bv.segments = r, 8
    me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    return o


def haze(density, aniso=0.3, loc=(0, 4, 0), scale=(30, 14, 16)):
    import bmesh
    me = bpy.data.meshes.new('haze')
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bm.to_mesh(me)
    o = link('haze', me)
    o.location, o.scale = loc, scale
    m = bpy.data.materials.new('haze')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    v = nt.nodes.new('ShaderNodeVolumeScatter')
    v.inputs['Density'].default_value = density
    v.inputs['Anisotropy'].default_value = aniso
    nt.links.new(v.outputs[0], out.inputs['Volume'])
    me.materials.append(m)


YEL = (1.0, 0.62, 0.0)


def debt_type():
    face = mat('face', (1.0, 0.60, 0.0), rough=0.20, coat=1.0, emit=(1.0, 0.62, 0.0), es=0.80)
    side = mat('side', (0.85, 0.36, 0.0), rough=0.18, metal=1.0)
    text3d('$250K', 386, 98, 512, 0.95, face, side, bevel=0.04, track=1.03, yscale=1.22)
    area((-6, -9, 7), (0, 0, 1.6), 5, 700)
    area((0, -15.5, 5.5), (0, 0, 1.9), 16, 900, (1, 0.93, 0.75), sy=3.2)
    area((7, -8, 3), (0, 0, 1.6), 2.5, 220, sy=6)
    area((0, 1.5, -2.2), (0, 0.5, 1.6), 7, 260, (1, 0.80, 0.42), sy=2)       # floor bounce on the undersides
    area((0, 6, 6), (0, 0, 1.6), 8, 500, (1, 0.85, 0.5), sy=2)               # top-back rim


def debt_bg():
    fl = mat('floor', (0.03, 0.03, 0.034), rough=0.16, coat=1.0)
    nt = fl.node_tree
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 0.9
    n.inputs['Detail'].default_value = 6
    r = nt.nodes.new('ShaderNodeMapRange')
    r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = 0.03, 0.22
    nt.links.new(n.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], nt.nodes['Principled BSDF'].inputs['Roughness'])
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 10, -2.75))
    bpy.context.object.data.materials.append(fl)
    glow = mat('glow', (0, 0, 0), emit=(1.0, 0.50, 0.02), es=5.5)
    g = text3d('$250K', 386, 98, 512, 0.95, glow, glow, y=0.2, bevel=0.03, track=1.03, yscale=1.22)
    for o in col.objects:
        if o.name.startswith('$250K'):
            o.visible_camera = False
    haze(0.016, 0.55)
    for x, tx in ((-6.5, -1.5), (6.5, 1.5), (-1.6, -4.5), (1.6, 4.5)):
        l = bpy.data.lights.new('s', 'SPOT')
        l.energy, l.spot_size, l.spot_blend, l.shadow_soft_size = 5200, math.radians(24), 1.0, 0.15
        l.color = (1.0, 0.70, 0.26)
        o = link('s', l)
        o.location = (x, 7.5, 7.2)
        from mathutils import Vector
        o.rotation_euler = (Vector((tx, 2.0, -3)) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler()


def wall():
    import bmesh
    rnd = random.Random(140)
    cols, rows = 14, 10
    yes = set(rnd.sample(range(cols * rows), 20))
    Y0 = 5.0
    zoom = (D + Y0) / D
    cw, ch = 12.8 / cols * zoom * 1.03, 7.2 / rows * zoom * 1.03
    dark = mat('card', (0.022, 0.022, 0.028), rough=0.22, coat=1.0)
    x_m = mat('x', (0.32, 0.32, 0.36), rough=0.5, emit=(0.6, 0.6, 0.7), es=0.10)
    red = mat('red', (0.75, 0.012, 0.012), rough=0.25, coat=1.0, emit=(1.0, 0.012, 0.010), es=0.62)
    chk = mat('chk', (1, 1, 1), emit=(1, 1, 1), es=1.6)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, Y0 + 3.2, 0), rotation=(math.pi / 2, 0, 0))
    bpy.context.object.data.materials.append(mat('back', (0.012, 0.008, 0.010), rough=0.6))

    def box(sx, sy, sz, r, m):
        me = bpy.data.meshes.new('b')
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co = (v.co.x * sx, v.co.y * sy, v.co.z * sz)
        if r:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=5, affect='EDGES', profile=0.5)
        bm.to_mesh(me)
        me.materials.append(m)
        for p in me.polygons:
            p.use_smooth = True
        return me
    cm, cr = box(cw * 0.86, 0.22, ch * 0.82, 0.08, dark), box(cw * 0.90, 0.30, ch * 0.86, 0.09, red)
    u = ch * 0.20
    bar = box(u * 2.6, 0.05, 0.055, 0.02, x_m)
    c1, c2 = box(u * 1.25, 0.06, 0.085, 0.03, chk), box(u * 2.35, 0.06, 0.085, 0.03, chk)
    from mathutils import Matrix
    for i in range(cols * rows):
        c, r = i % cols, i // cols
        x, z = (c - (cols - 1) / 2) * cw, ((rows - 1) / 2 - r) * ch
        bend = (x / 6.4) ** 2 * -2.0                                     # cyclorama: ends come toward camera
        ang = math.atan(2 * x / 6.4 ** 2 * 2.0)
        lit = i in yes
        y = Y0 + bend + (-0.55 if lit else rnd.uniform(-0.10, 0.10))
        M = Matrix.Translation((x * 0.93, y, z)) @ Matrix.Rotation(-ang, 4, 'Z')
        o = link('c', cr if lit else cm)
        o.matrix_world = M
        f = -0.19 if lit else -0.125
        if lit:
            a = link('k', c1); a.matrix_world = M @ Matrix.Translation((-u * 0.72, f, -u * 0.16)) @ Matrix.Rotation(math.radians(45), 4, 'Y')
            b = link('k', c2); b.matrix_world = M @ Matrix.Translation((u * 0.42, f, u * 0.10)) @ Matrix.Rotation(math.radians(-48), 4, 'Y')
            pl = bpy.data.lights.new('p', 'POINT')
            pl.energy, pl.color, pl.shadow_soft_size = 26, (1, 0.03, 0.02), 0.3
            q = link('p', pl); q.matrix_world = M @ Matrix.Translation((0, -0.75, 0))
        else:
            for s in (45, -45):
                a = link('x', bar); a.matrix_world = M @ Matrix.Translation((0, f, 0)) @ Matrix.Rotation(math.radians(s), 4, 'Y')
    area((3.5, 1.0, 9), (2.0, Y0, 0), 7, 900, (1, 0.10, 0.08), sy=1.5)     # red wash from above
    area((-9, -4, 7), (0, Y0, 0), 5, 420, (0.75, 0.82, 1.0))               # cool gloss on the dark cards
    haze(0.006, 0.2, loc=(0, 1, 0), scale=(30, 12, 16))
    cam.data.dof.use_dof = False


def pitch_type():
    face = mat('face', (0.95, 0.95, 0.95), rough=0.25, coat=1.0, emit=(1, 1, 1), es=0.62)
    side = mat('side', (0.80, 0.03, 0.03), rough=0.20, metal=0.9, emit=(1, 0.02, 0.02), es=0.10)
    b = text3d('140', 58, 100, 384, 1.5, face, side, bevel=0.05, track=0.92)
    b = text3d('PITCHES', 60, b + 24, 380, 0.8, face, side, bevel=0.025, track=0.96)
    print('INK_BOTTOM', b)
    t = b + 26
    rm = mat('rs', (0.62, 0.006, 0.008), rough=0.18, coat=1.0, emit=(1, 0.012, 0.01), es=0.42)
    slab(58, t, 442, t + 92, 0.7, rm, y=0.0, r=0.16)
    text3d('20 INVESTORS', 91, t + 27, 336, 0.18, face, side, bevel=0.012, y=-0.20, track=0.98)
    print('SLAB', t, t + 96)
    area((-7, -9, 6), (-3.8, 0, 0.6), 4, 420)
    area((2.5, -7, 3), (-3.8, 0, 0.6), 2, 160, (1, 0.35, 0.30), sy=6)
    area((-3.8, 4, 6), (-3.8, 0, 0.6), 8, 420, (1, 0.12, 0.10), sy=2)
    area((-3.8, 1.0, -4.5), (-3.8, 0.4, 0), 6, 240, (1, 0.10, 0.08), sy=2)


{'debt_bg': debt_bg, 'debt_type': debt_type, 'wall': wall, 'pitch_type': pitch_type}[MODE]()
sc.render.film_transparent = MODE.endswith('type')
sc.render.filepath = os.path.join(HERE, f'ep2/r3d/{MODE}.png')
bpy.ops.render.render(write_still=True)
