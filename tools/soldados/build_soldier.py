"""
Gera um soldado tático 3D no Blender (bpy), com rig e materiais.
Uso: python3 build_soldier.py <pasta_saida>
"""
import sys, os, math
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

OUT = sys.argv[-1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------ util
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj

def activate(obj):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

def apply_mods(obj):
    activate(obj)
    for m in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)

def apply_transform(obj):
    activate(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

def smooth(obj, angle=None):
    for p in obj.data.polygons:
        p.use_smooth = True

def flat(obj):
    for p in obj.data.polygons:
        p.use_smooth = False

def mesh_from_bm(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))

def skin_object(name, verts, edges, radii, subsurf=2):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, edges, [])
    obj = link(bpy.data.objects.new(name, me))
    mod = obj.modifiers.new("Skin", 'SKIN')
    mod.use_smooth_shade = True
    for i, r in enumerate(radii):
        sv = me.skin_vertices[0].data[i]
        sv.radius = r if isinstance(r, tuple) else (r, r)
    # raiz em cada ilha
    seen = set()
    adj = {i: [] for i in range(len(verts))}
    for a, b in edges:
        adj[a].append(b); adj[b].append(a)
    for i in range(len(verts)):
        if i in seen:
            continue
        me.skin_vertices[0].data[i].use_root = True
        stack = [i]
        while stack:
            k = stack.pop()
            if k in seen:
                continue
            seen.add(k)
            stack.extend(adj[k])
    if subsurf:
        s = obj.modifiers.new("Sub", 'SUBSURF')
        s.levels = subsurf
        s.render_levels = subsurf
    apply_mods(obj)
    smooth(obj)
    return obj

def mirror_copy(obj, name):
    new = obj.copy()
    new.data = obj.data.copy()
    new.name = name
    link(new)
    new.scale.x *= -1
    apply_transform(new)
    bm = bmesh.new(); bm.from_mesh(new.data)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(new.data); bm.free()
    return new

def beveled_box(name, loc, size, bevel=0.004, segs=2, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    apply_transform(o)
    m = o.modifiers.new("Bev", 'BEVEL')
    m.width = bevel
    m.segments = segs
    m.limit_method = 'NONE'
    apply_mods(o)
    smooth(o)
    o.data.shade_smooth() if hasattr(o.data, "shade_smooth") else None
    return o

def band_from(src, name, keep_fn, offset, thickness, subsurf=0):
    """Duplica parte de uma malha (faces cujo centro passa em keep_fn), empurra
    ao longo da normal e dá espessura. Usado para colete, cinto, óculos."""
    bm = bmesh.new()
    bm.from_mesh(src.data)
    bm.normal_update()
    kill = [f for f in bm.faces if not keep_fn(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * offset
    o = mesh_from_bm(name, bm)
    s = o.modifiers.new("Solid", 'SOLIDIFY')
    s.thickness = thickness
    s.offset = 1.0
    s.use_even_offset = True
    if subsurf:
        ss = o.modifiers.new("Sub", 'SUBSURF'); ss.levels = subsurf
    apply_mods(o)
    smooth(o)
    return o

def set_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)

def snap_to_surface(bvh, x, z, from_front=True, y_from=-1.0):
    d = Vector((0, 1, 0)) if from_front else Vector((0, -1, 0))
    origin = Vector((x, y_from if from_front else -y_from, z))
    hit, nrm, idx, dist = bvh.ray_cast(origin, d)
    return hit, nrm

# ------------------------------------------------------------------ materiais
def principled(name, color, rough=0.8, metal=0.0, spec=0.4):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    return m

def add_noise_color(mat, scale, detail, ramp_stops, bump=0.0, coord_scale=(1, 1, 1)):
    """Cor procedural (camuflado / variação de tecido) ligada ao Base Color."""
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = coord_scale
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    prev = None
    for i, (sc, stops) in enumerate(ramp_stops):
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = sc
        nz.inputs["Detail"].default_value = detail
        nz.inputs["Roughness"].default_value = 0.55
        if "Distortion" in nz.inputs:
            nz.inputs["Distortion"].default_value = 0.6
        L.new(mp.outputs["Vector"], nz.inputs["Vector"])
        cr = N.new("ShaderNodeValToRGB")
        cr.color_ramp.interpolation = 'CONSTANT' if len(ramp_stops) > 1 else 'LINEAR'
        els = cr.color_ramp.elements
        # pos 0 e 1 existem
        els[0].position = stops[0][0]; els[0].color = (*stops[0][1], 1 if len(stops[0]) < 3 else stops[0][2])
        els[1].position = stops[1][0]; els[1].color = (*stops[1][1], 1 if len(stops[1]) < 3 else stops[1][2])
        for p, c, *a in stops[2:]:
            e = els.new(p); e.color = (*c, a[0] if a else 1)
        L.new(nz.outputs["Fac"], cr.inputs["Fac"])
        if prev is None:
            prev = cr.outputs["Color"]
        else:
            mix = N.new("ShaderNodeMix")
            mix.data_type = 'RGBA'
            L.new(cr.outputs["Alpha"], mix.inputs[0])
            L.new(prev, mix.inputs[6])
            L.new(cr.outputs["Color"], mix.inputs[7])
            prev = mix.outputs[2]
    L.new(prev, b.inputs["Base Color"])
    if bump > 0:
        nb = N.new("ShaderNodeTexNoise")
        nb.inputs["Scale"].default_value = 400
        nb.inputs["Detail"].default_value = 2
        L.new(mp.outputs["Vector"], nb.inputs["Vector"])
        bp = N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.002
        L.new(nb.outputs["Fac"], bp.inputs["Height"])
        L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return mat

def make_materials():
    M = {}
    tan = (0.43, 0.37, 0.26)
    olive = (0.26, 0.26, 0.15)
    brown = (0.27, 0.19, 0.11)
    dark = (0.10, 0.09, 0.06)
    camo = principled("Camuflado", tan, rough=0.9)
    add_noise_color(camo, 0, 4, [
        (7.0, [(0.0, tan), (0.48, olive), (0.62, tan)]),
        (11.0, [(0.0, brown, 0.0), (0.60, brown, 1.0), (0.70, brown, 0.0)]),
        (17.0, [(0.0, dark, 0.0), (0.66, dark, 1.0), (0.73, dark, 0.0)]),
    ], bump=0.25)
    M["camo"] = camo

    vest = principled("Colete", (0.15, 0.16, 0.095), rough=0.85)
    add_noise_color(vest, 0, 3, [
        (40.0, [(0.0, (0.13, 0.14, 0.085)), (1.0, (0.165, 0.175, 0.105))]),
    ], bump=0.4)
    M["vest"] = vest
    M["pouch"] = add_noise_color(principled("Bolsos", (0.27, 0.25, 0.16), rough=0.85), 0, 3, [
        (40.0, [(0.0, (0.145, 0.155, 0.095)), (1.0, (0.18, 0.19, 0.115))]),
    ], bump=0.4)
    M["glove"] = add_noise_color(principled("Luvas", (0.04, 0.04, 0.04), rough=0.65), 0, 2, [
        (60.0, [(0.0, (0.025, 0.025, 0.025)), (1.0, (0.045, 0.045, 0.042))]),
    ], bump=0.3)
    M["boot"] = add_noise_color(principled("Coturno", (0.40, 0.31, 0.20), rough=0.75), 0, 2, [
        (25.0, [(0.0, (0.33, 0.25, 0.15)), (1.0, (0.40, 0.31, 0.19))]),
    ], bump=0.3)
    M["sole"] = principled("Solado", (0.03, 0.03, 0.03), rough=0.9)
    M["helmet"] = add_noise_color(principled("Capacete", (0.40, 0.35, 0.25), rough=0.6), 0, 3, [
        (12.0, [(0.0, (0.33, 0.29, 0.20)), (1.0, (0.39, 0.34, 0.24))]),
    ], bump=0.15)
    M["bala"] = add_noise_color(principled("Balaclava", (0.03, 0.03, 0.03), rough=0.95), 0, 2, [
        (80.0, [(0.0, (0.02, 0.02, 0.02)), (1.0, (0.04, 0.04, 0.04))]),
    ], bump=0.5)
    skin = principled("Pele", (0.30, 0.18, 0.12), rough=0.5, spec=0.5)
    sb = skin.node_tree.nodes["Principled BSDF"]
    if "Subsurface Weight" in sb.inputs:
        sb.inputs["Subsurface Weight"].default_value = 0.12
        sb.inputs["Subsurface Radius"].default_value = (0.012, 0.005, 0.003)
        sb.inputs["Subsurface Scale"].default_value = 0.4
    add_noise_color(skin, 0, 4, [
        (90.0, [(0.0, (0.27, 0.16, 0.105)), (1.0, (0.32, 0.195, 0.13))]),
    ], bump=0.12)
    nt = skin.node_tree; Nn, Ll = nt.nodes, nt.links
    bsdf = Nn["Principled BSDF"]
    base_src = bsdf.inputs["Base Color"].links[0].from_socket
    ca = Nn.new("ShaderNodeVertexColor"); ca.layer_name = "Mascara"
    sep = Nn.new("ShaderNodeSeparateColor")
    Ll.new(ca.outputs["Color"], sep.inputs["Color"])
    bn = Nn.new("ShaderNodeTexNoise"); bn.inputs["Scale"].default_value = 900; bn.inputs["Detail"].default_value = 2
    br = Nn.new("ShaderNodeValToRGB")
    br.color_ramp.elements[0].color = (0.035, 0.024, 0.018, 1); br.color_ramp.elements[1].color = (0.15, 0.095, 0.065, 1)
    Ll.new(bn.outputs["Fac"], br.inputs["Fac"])
    def mix(a, b_col, fac):
        mx = Nn.new("ShaderNodeMix"); mx.data_type = 'RGBA'
        Ll.new(fac, mx.inputs[0]); Ll.new(a, mx.inputs[6])
        if isinstance(b_col, tuple): mx.inputs[7].default_value = b_col
        else: Ll.new(b_col, mx.inputs[7])
        return mx.outputs[2]
    c1 = mix(base_src, br.outputs["Color"], sep.outputs[0])        # barba
    c2 = mix(c1, (0.21, 0.11, 0.08, 1), sep.outputs[1])            # lábios
    hr = Nn.new("ShaderNodeValToRGB")
    hr.color_ramp.elements[0].color = (0.015, 0.011, 0.008, 1); hr.color_ramp.elements[1].color = (0.05, 0.037, 0.026, 1)
    Ll.new(bn.outputs["Fac"], hr.inputs["Fac"])
    c3 = mix(c2, hr.outputs["Color"], sep.outputs[2])              # cabelo raspado
    Ll.new(c3, bsdf.inputs["Base Color"])
    M["skin"] = skin
    M["lips"] = principled("Labios", (0.27, 0.13, 0.095), rough=0.4)
    M["beard"] = add_noise_color(principled("Barba", (0.2, 0.13, 0.09), rough=0.6), 0, 3, [
        (700.0, [(0.0, (0.13, 0.085, 0.06)), (1.0, (0.27, 0.165, 0.11))]),
    ], bump=0.3)
    M["hair"] = add_noise_color(principled("Cabelo", (0.03, 0.022, 0.016), rough=0.8), 0, 4, [
        (500.0, [(0.0, (0.02, 0.015, 0.011)), (1.0, (0.06, 0.045, 0.032))]),
    ], bump=0.6)
    M["eyewhite"] = principled("Esclera", (0.72, 0.68, 0.63), rough=0.15, spec=0.8)
    M["iris"] = principled("Iris", (0.10, 0.05, 0.022), rough=0.2, spec=0.8)
    M["pupil"] = principled("Pupila", (0.005, 0.005, 0.005), rough=0.05, spec=0.9)
    M["lens"] = principled("Lente", (0.02, 0.025, 0.03), rough=0.05, metal=0.6, spec=0.8)
    M["metal"] = principled("Metal", (0.08, 0.08, 0.08), rough=0.4, metal=0.9)
    M["strap"] = principled("Fitas", (0.12, 0.11, 0.08), rough=0.85)
    return M

# ------------------------------------------------------------------ geometria
ARM_ANGLE = math.radians(42)
ADIR = Vector((math.cos(ARM_ANGLE), 0, -math.sin(ARM_ANGLE)))
SHOULDER = Vector((0.205, 0.0, 1.44))
ELBOW = SHOULDER + ADIR * 0.29
WRIST = ELBOW + ADIR * 0.255
J = {
    "pelvis": Vector((0, 0.0, 0.98)),
    "spine1": Vector((0, 0.005, 1.10)),
    "spine2": Vector((0, 0.0, 1.25)),
    "chest": Vector((0, -0.005, 1.37)),
    "neck0": Vector((0, 0.01, 1.49)),
    "neck1": Vector((0, 0.012, 1.60)),
    "head": Vector((0, 0.0, 1.68)),
    "headtop": Vector((0, 0.0, 1.80)),
    "hip": Vector((0.095, 0.0, 0.94)),
    "thigh": Vector((0.10, -0.005, 0.74)),
    "knee": Vector((0.105, 0.0, 0.52)),
    "calf": Vector((0.108, 0.02, 0.36)),
    "ankle": Vector((0.11, 0.02, 0.10)),
    "toe": Vector((0.115, -0.15, 0.03)),
    "clav": Vector((0.07, 0.0, 1.43)),
    "shoulder": SHOULDER,
    "elbow": ELBOW,
    "wrist": WRIST,
}

def build_body():
    names = ["pelvis", "spine1", "spine2", "chest", "neck0", "neck1"]
    V, R = [], []
    idx = {}
    def add(key, co, r):
        idx[key] = len(V); V.append(tuple(co)); R.append(r)
    add("pelvis", J["pelvis"], (0.143, 0.105))
    add("spine1", J["spine1"], (0.142, 0.104))
    add("spine2", J["spine2"], (0.163, 0.114))
    add("chest", J["chest"], (0.188, 0.127))
    add("neck0", J["neck0"], (0.084, 0.080))
    add("neck1", J["neck1"], (0.073, 0.076))
    E = [(idx["pelvis"], idx["spine1"]), (idx["spine1"], idx["spine2"]),
         (idx["spine2"], idx["chest"]), (idx["chest"], idx["neck0"]),
         (idx["neck0"], idx["neck1"])]
    for s in (1, -1):
        m = lambda v: Vector((v.x * s, v.y, v.z))
        sf = "L" if s > 0 else "R"
        add("hip" + sf, m(J["hip"]), 0.092)
        add("thigh" + sf, m(J["thigh"]), 0.090)
        add("knee" + sf, m(J["knee"]), 0.060)
        add("calf" + sf, m(J["calf"]), 0.064)
        add("ankle" + sf, m(J["ankle"]), 0.045)
        E += [(idx["pelvis"], idx["hip" + sf]), (idx["hip" + sf], idx["thigh" + sf]),
              (idx["thigh" + sf], idx["knee" + sf]), (idx["knee" + sf], idx["calf" + sf]),
              (idx["calf" + sf], idx["ankle" + sf])]
        add("clav" + sf, m(J["clav"]), 0.088)
        add("sh" + sf, m(J["shoulder"]), 0.071)
        mid_u = m(J["shoulder"].lerp(J["elbow"], 0.45))
        add("bi" + sf, mid_u, 0.064)
        add("el" + sf, m(J["elbow"]), 0.046)
        add("fa" + sf, m(J["elbow"].lerp(J["wrist"], 0.35)), 0.051)
        add("wr" + sf, m(J["wrist"]), 0.034)
        E += [(idx["chest"], idx["clav" + sf]), (idx["clav" + sf], idx["sh" + sf]),
              (idx["sh" + sf], idx["bi" + sf]), (idx["bi" + sf], idx["el" + sf]),
              (idx["el" + sf], idx["fa" + sf]), (idx["fa" + sf], idx["wr" + sf])]
    body = skin_object("Corpo", V, E, R, subsurf=2)
    return body

def _g(d2, sig):
    return math.exp(-d2 / (2 * sig * sig))

def build_head():
    """Cabeça esculpida por deformação procedural de uma esfera densa."""
    C = J["head"]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=110, radius=1, location=C)
    h = bpy.context.active_object
    h.name = "Cabeca"
    RX, RY, RZ = 0.086, 0.099, 0.115
    h.scale = (RX, RY, RZ)
    apply_transform(h)
    for v in h.data.vertices:
        x, y, z = v.co.x - C.x, v.co.y - C.y, v.co.z - C.z
        fy = max(0.0, -y / RY)                       # 0 = lado/trás, 1 = frente
        m = min(1.0, max(0.0, (fy - 0.25) / 0.4))    # máscara do rosto
        m2 = m * m * (3 - 2 * m)
        # crânio mais longo atrás, rosto um pouco achatado
        if y > 0 and z > -0.03:
            y *= 1.07
        # mandíbula: estreita para o queixo
        if z < -0.015:
            t = min(1.0, (-0.015 - z) / 0.10)
            x *= 1.0 - t * (0.02 + 0.13 * fy)
            if y > 0:
                y *= 1.0 - 0.25 * t          # nuca recolhe para o pescoço
        # têmporas levemente afundadas
        for sd in (1, -1):
            y_t = _g((z - 0.035) ** 2 + (y + 0.045) ** 2, 0.018)
            x -= sd * 0.003 * y_t if x * sd > 0 else 0
        dy = 0.0
        dx = 0.0
        for sd in (1, -1):
            ex = sd * 0.031
            # órbitas
            dy += 0.010 * _g(1.25 * (x - ex) ** 2 + 1.7 * (z - 0.006) ** 2, 0.0105)
            # arco das sobrancelhas
            dy -= 0.0105 * _g(0.40 * (x - sd * 0.030) ** 2 + 3.2 * (z - 0.025) ** 2, 0.012)
            # maçãs do rosto
            ck = _g((x - sd * 0.047) ** 2 + 1.4 * (z + 0.008) ** 2, 0.014)
            dy -= 0.005 * ck
            dx += sd * 0.004 * ck
            # asas do nariz
            dy -= 0.0075 * _g((x - sd * 0.0138) ** 2 + (z + 0.031) ** 2, 0.006)
            # sulcos nasolabiais
            dy += 0.0012 * _g((abs(x) - (0.020 + (-0.035 - z) * 0.35)) ** 2, 0.0030) * \
                  _g((z + 0.050) ** 2, 0.012)
            # cantos da boca
            dy += 0.0012 * _g((x - sd * 0.024) ** 2 + (z + 0.053) ** 2, 0.004)
        # projeção geral do rosto e borda externa da órbita
        dy -= 0.008 * _g(0.7 * x * x + 0.8 * (z + 0.02) ** 2, 0.040)
        for sd in (1, -1):
            dy -= 0.0045 * _g((x - sd * 0.050) ** 2 + 1.2 * (z - 0.004) ** 2, 0.009)
        # nariz (perfil)
        if z > 0.018:
            pz = 0.0055 * max(0, 1 - (z - 0.018) / 0.014)
        elif z > -0.024:
            tt = (0.018 - z) / 0.042
            pz = 0.0055 + (0.0265 - 0.0055) * tt ** 1.15
        elif z > -0.038:
            tt = (-0.024 - z) / 0.014
            pz = 0.0265 * (1 - tt) + 0.004 * tt
        else:
            pz = 0.004 * max(0, 1 - (-0.038 - z) / 0.006)
        wx = 0.0072 + 0.0060 * (pz / 0.0265)
        dy -= pz * math.exp(-(x * x) / (2 * wx * wx))
        # filtro (philtrum)
        dy -= 0.002 * _g(x * x * 2.5 + (z + 0.042) ** 2, 0.005)
        # lábios
        dy -= 0.0038 * _g(0.55 * x * x + 3.5 * (z + 0.0475) ** 2, 0.011)
        dy -= 0.0045 * _g(0.55 * x * x + 3.0 * (z + 0.0595) ** 2, 0.011)
        dy += 0.0032 * _g(x * x, 0.017) * _g((z + 0.0530) ** 2, 0.0016)   # linha da boca
        # sulco abaixo do lábio e queixo
        dy += 0.0025 * _g(x * x + 3 * (z + 0.068) ** 2, 0.008)
        dy -= 0.0105 * _g(0.45 * x * x + 1.2 * (z + 0.087) ** 2, 0.013)
        # ângulo da mandíbula marcado
        for sd in (1, -1):
            jw = _g((x - sd * 0.060) ** 2 + 1.5 * (z + 0.068) ** 2 + 0.6 * (y + 0.035) ** 2, 0.014)
            dx += sd * 0.007 * jw
            dy -= 0.002 * jw
        v.co = Vector((x + dx * m2, y + dy * m2, z)) + C
    smooth(h)
    # materiais por região (pele / lábios / cabelo raspado)
    return h

def _ss(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)

def head_regions(h):
    """Máscara suave (R=barba, G=lábios, B=cabelo) gravada como cor de vértice."""
    C = J["head"]
    me = h.data
    attr = me.color_attributes.new("Mascara", 'FLOAT_COLOR', 'POINT')
    for v in me.vertices:
        c = v.co - C
        x, y, z = c.x, c.y, c.z
        front = _ss(-0.045, -0.065, y)
        lu = 1 - ((x / 0.0228) ** 2 + ((z + 0.0485) / 0.0064) ** 2)
        ll = 1 - ((x / 0.0208) ** 2 + ((z + 0.0592) / 0.0070) ** 2)
        lips = min(1.0, max(0.0, max(lu, ll) * 3.0)) * front
        beard = max(_ss(-0.020, -0.036, z), _ss(-0.002, -0.020, z) * _ss(0.05, 0.075, abs(x))) * _ss(0.05, 0.01, y) * (1 - lips)
        beard *= 1 - 0.3 * _ss(-0.060, -0.030, y) * _ss(-0.035, -0.020, z)   # suaviza sob o nariz
        hair_back = _ss(-0.005, 0.025, y) * _ss(-0.085, -0.06, z)
        hair_top = _ss(0.030, 0.045, z) * _ss(-0.06, -0.04, y)
        hair_side = _ss(0.072, 0.080, abs(x)) * _ss(0.0, 0.03, z) * _ss(-0.03, -0.01, y)
        hair = max(hair_back, hair_top, hair_side)
        attr.data[v.index].color = (beard, lips, hair, 1.0)

def build_face_details(head, M):
    """Olhos, pálpebras, sobrancelhas e orelhas."""
    C = J["head"]
    bvh = BVHTree.FromObject(head, bpy.context.evaluated_depsgraph_get())
    parts = []
    for sd in (1, -1):
        ex, ez = sd * 0.032, C.z + 0.005
        hit, _ = snap_to_surface(bvh, ex, ez)
        R = 0.0118
        ec = Vector((ex, hit.y + R - 0.0045, ez))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=R, location=ec)
        eye = bpy.context.active_object; eye.name = "Olho"; smooth(eye)
        set_material(eye, M["eyewhite"])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.0058,
                                             location=ec + Vector((0, -R + 0.0012, 0)))
        iris = bpy.context.active_object; iris.name = "Iris"; iris.scale.y = 0.35
        apply_transform(iris); smooth(iris); set_material(iris, M["iris"])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.0026,
                                             location=ec + Vector((0, -R + 0.0003, 0)))
        pup = bpy.context.active_object; pup.name = "Pupila"; pup.scale.y = 0.3
        apply_transform(pup); smooth(pup); set_material(pup, M["pupil"])
        parts += [eye, iris, pup]
        # pálpebras: cascas de pele sobre o globo, abertura amendoada
        for upper in (True, False):
            RL = R + 0.0011
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=RL)
            bmesh.ops.translate(bm, vec=ec, verts=bm.verts)
            def keep(f):
                c = f.calc_center_median()
                dx = c.x - ex
                if c.y > ec.y + 0.003:
                    return False
                if upper:
                    return c.z - ez > 0.0026 - 28 * dx * dx
                return c.z - ez < -0.0050 + 22 * dx * dx
            kill = [f for f in bm.faces if not keep(f)]
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            bmesh.ops.delete(bm, geom=[vv for vv in bm.verts if not vv.link_faces], context='VERTS')
            lid = mesh_from_bm("Palpebra", bm)
            sol = lid.modifiers.new("S", 'SOLIDIFY'); sol.thickness = 0.0016; sol.offset = 1
            sub = lid.modifiers.new("Sub", 'SUBSURF'); sub.levels = 1
            apply_mods(lid); smooth(lid)
            set_material(lid, M["skin"]); parts.append(lid)
            # linha dos cílios na borda
            edge_pts = []
            for i in range(9):
                t = -1 + 2 * i / 8
                dx = t * 0.0112
                zz = ez + ((0.0026 - 28 * dx * dx) if upper else (-0.0050 + 22 * dx * dx))
                rr = RL + 0.0004
                yy = ec.y - math.sqrt(max(0.0, rr * rr - dx * dx - (zz - ez) ** 2))
                edge_pts.append((ex + dx, yy, zz))
            lash = skin_object("Cilios", edge_pts, [(i, i + 1) for i in range(8)],
                               [0.0011 if upper else 0.0007] * 9, subsurf=1)
            set_material(lash, M["hair"] if upper else M["lips"]); parts.append(lash)
        # sobrancelha
        pts = []
        for i in range(5):
            a = i / 4
            xx = sd * (0.016 + a * 0.032)
            zz = C.z + 0.022 + 0.0025 * math.sin(a * math.pi * 0.8) - a * 0.002
            hb, _ = snap_to_surface(bvh, xx, zz)
            pts.append((xx, hb.y + 0.0006, zz))
        brow = skin_object("Sobrancelha", pts, [(i, i + 1) for i in range(4)],
                           [0.0043, 0.0045, 0.0041, 0.0034, 0.0024], subsurf=2)
        set_material(brow, M["hair"]); parts.append(brow)
        # orelha
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1,
                                             location=(sd * 0.084, C.y + 0.012, C.z - 0.002))
        ear = bpy.context.active_object; ear.name = "Orelha"
        ear.scale = (0.011, 0.020, 0.031); ear.rotation_euler = (math.radians(-12), sd * math.radians(-18), 0)
        apply_transform(ear)
        for v in ear.data.vertices:   # concha da orelha
            lx = (v.co.x - sd * 0.084) * sd
            if lx > 0.004:
                d = (v.co.y - C.y - 0.010) ** 2 + (v.co.z - C.z + 0.002) ** 2
                v.co.x -= sd * 0.006 * _g(d, 0.011)
        smooth(ear); set_material(ear, M["skin"]); parts.append(ear)
    return parts

def build_glove(side=1):
    """Mão esquerda (side=1) construída no referencial do punho."""
    u = ADIR.copy()                         # ao longo do braço
    n = Vector((-math.sin(ARM_ANGLE), 0, -math.cos(ARM_ANGLE)))  # normal da palma (para dentro/baixo)
    v = u.cross(n).normalized()             # transversal (frente/trás)
    if v.y > 0:
        v = -v                              # v aponta para frente (-Y): lado do indicador
    W = J["wrist"]
    P = lambda a, b, c: W + u * a + v * b + n * c

    # palma
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for vv in bm.verts:
        if vv.co.x < 0:
            vv.co.y *= 0.84; vv.co.z *= 0.85
    M = Matrix((
        (u.x * 0.098, v.x * 0.090, n.x * 0.040, 0),
        (u.y * 0.098, v.y * 0.090, n.y * 0.040, 0),
        (u.z * 0.098, v.z * 0.090, n.z * 0.040, 0),
        (0, 0, 0, 1)))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    c = P(0.052, 0.0, 0.002)
    bmesh.ops.translate(bm, vec=c, verts=bm.verts)
    palm = mesh_from_bm("Palma", bm)
    bv = palm.modifiers.new("Bev", 'BEVEL'); bv.width = 0.017; bv.segments = 4
    ss = palm.modifiers.new("Sub", 'SUBSURF'); ss.levels = 2
    apply_mods(palm); smooth(palm)

    # punho da luva (manga)
    cuffV = [tuple(P(-0.05, 0, 0)), tuple(P(-0.01, 0, 0)), tuple(P(0.014, 0, 0))]
    cuff = skin_object("Punho", cuffV, [(0, 1), (1, 2)], [0.036, 0.040, 0.036], subsurf=2)

    # dedos: (offset transversal, comprimentos falanges, raio, curvatura)
    fingers = {
        "indicador": (0.027, (0.041, 0.025, 0.020), 0.0112, 0.16),
        "medio":     (0.009, (0.045, 0.027, 0.021), 0.0116, 0.18),
        "anelar":    (-0.009, (0.042, 0.026, 0.020), 0.0110, 0.20),
        "minimo":    (-0.026, (0.033, 0.020, 0.017), 0.0098, 0.22),
    }
    V, E, R = [], [], []
    finger_joints = {}
    for name, (off, segs, rad, curl) in fingers.items():
        base = P(0.092 - abs(off) * 0.25, off, 0.002)
        d = u.copy()
        # leve abertura dos dedos
        d = (d + v * (off * 0.8)).normalized()
        pts = [base]
        ang = 0.0
        for i, L in enumerate(segs):
            ang += curl * (1 + i * 0.5)
            dd = (d * math.cos(ang) + n * math.sin(ang)).normalized()
            pts.append(pts[-1] + dd * L)
        finger_joints[name] = pts
        s = len(V)
        for i, p in enumerate(pts):
            V.append(tuple(p)); R.append(rad * 1.08 * (1.0 - 0.12 * i / 3))
        E += [(s + i, s + i + 1) for i in range(3)]
    # polegar
    tb = P(0.030, 0.030, 0.008)
    td = (u * 0.80 + v * 0.42 + n * 0.08).normalized()
    pts = [tb]
    for i, L in enumerate((0.040, 0.032, 0.026)):
        dd = (td + n * (0.10 * i) - v * (0.18 * i)).normalized()
        pts.append(pts[-1] + dd * L)
    finger_joints["polegar"] = pts
    s = len(V)
    for i, p in enumerate(pts):
        V.append(tuple(p)); R.append((0.0145, 0.0128, 0.0115, 0.0105)[i])
    E += [(s + i, s + i + 1) for i in range(3)]
    dedos = skin_object("Dedos", V, E, R, subsurf=2)

    # junta tudo
    activate(palm)
    for o in (cuff, dedos):
        o.select_set(True)
    bpy.ops.object.join()
    glove = bpy.context.active_object
    glove.name = "Luva.L"
    return glove, finger_joints

def build_boot():
    a = J["ankle"]
    V = [(a.x, a.y + 0.005, 0.25), (a.x, a.y + 0.01, 0.12), (a.x, a.y + 0.03, 0.06),
         (a.x + 0.003, a.y - 0.05, 0.055), (a.x + 0.006, a.y - 0.13, 0.045), (a.x + 0.008, a.y - 0.165, 0.045)]
    R = [(0.056, 0.058), (0.058, 0.062), (0.050, 0.055), (0.050, 0.050), (0.046, 0.044), (0.040, 0.038)]
    E = [(i, i + 1) for i in range(len(V) - 1)]
    boot = skin_object("Coturno.L", V, E, R, subsurf=2)
    # sola plana
    for v in boot.data.vertices:
        if v.co.z < 0.012:
            v.co.z = 0.0
        # topo alinhado
    boot.data.update()
    return boot

def build_helmet():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=40, radius=1, location=(0, 0.004, 1.695))
    h = bpy.context.active_object
    h.name = "Capacete"
    h.scale = (0.112, 0.126, 0.122)
    apply_transform(h)
    bm = bmesh.new(); bm.from_mesh(h.data)
    def cut(co):
        c = 1.668 - co.y * 0.36
        if abs(co.x) > 0.06 and abs(co.y) < 0.06:     # recorte alto sobre as orelhas
            c += 0.028 * (1 - abs(co.y) / 0.06)
        return c
    kill = [f for f in bm.faces if any(vv.co.z < cut(vv.co) for vv in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(h.data); bm.free()
    s = h.modifiers.new("Solid", 'SOLIDIFY'); s.thickness = -0.011; s.use_even_offset = True
    b = h.modifiers.new("Bev", 'BEVEL'); b.width = 0.003; b.segments = 2; b.limit_method = 'ANGLE'
    apply_mods(h); smooth(h)
    return h

def build_all():
    reset()
    M = make_materials()
    parts = []   # (obj, allowed_bones_prefixes)

    body = build_body()
    # materiais do corpo: camuflado + balaclava no pescoço
    body.data.materials.append(M["camo"]); body.data.materials.append(M["bala"])
    for p in body.data.polygons:
        c = p.center
        p.material_index = 1 if (c.z > 1.47 and abs(c.x) < 0.09) else 0

    head = build_head()
    set_material(head, M["skin"])
    head_regions(head)
    face = build_face_details(head, M)

    helmet = build_helmet(); set_material(helmet, M["helmet"])
    glasses_parts = []
    hb = BVHTree.FromObject(helmet, bpy.context.evaluated_depsgraph_get())
    acc = []
    # suporte NVG frontal
    hit, nrm = snap_to_surface(hb, 0.0, 1.767)
    if hit:
        acc.append(beveled_box("NVG", hit + Vector((0, -0.008, 0)), (0.048, 0.018, 0.034), 0.004))
    # trilhos laterais
    for s in (1, -1):
        o = Vector((s * 1.0, 0.0, 1.715))
        d = Vector((-s, 0, 0))
        h2, n2, _, _ = hb.ray_cast(o, d)
        if h2:
            acc.append(beveled_box("Trilho", h2 + Vector((s * 0.002, 0.0, 0)), (0.010, 0.10, 0.016), 0.003))
    # velcro no topo
    acc.append(beveled_box("Velcro", (0, 0.03, 1.818), (0.07, 0.10, 0.005), 0.002))
    # jugular
    for s in (1, -1):
        acc.append(skin_object("Jugular", [(s * 0.088, 0.01, 1.66), (s * 0.078, -0.02, 1.60), (s * 0.02, -0.07, 1.575)],
                               [(0, 1), (1, 2)], [(0.004, 0.009)] * 3, subsurf=1))
    for o in acc:
        set_material(o, M["metal"] if o.name.startswith("NVG") else M["strap"] if o.name.startswith("Jugular") else M["helmet"])
    helmet_parts = [helmet] + acc

    # colete
    def vest_keep(c):
        if 1.035 < c.z < 1.455 and abs(c.x) < 0.182:
            return True
        if 1.40 <= c.z < 1.515 and 0.05 < abs(c.x) < 0.14 and abs(c.y) < 0.2:
            return True
        return False
    vest = band_from(body, "Colete", vest_keep, 0.016, 0.022, subsurf=1)
    set_material(vest, M["vest"])
    vb = BVHTree.FromObject(vest, bpy.context.evaluated_depsgraph_get())

    pouches = []
    # porta-carregadores (3) no abdômen
    for x in (-0.072, 0.0, 0.072):
        h, _ = snap_to_surface(vb, x, 1.16)
        if h:
            p = beveled_box("PortaCarregador", h + Vector((0, -0.028, 0)), (0.064, 0.055, 0.13), 0.008, 3)
            pouches.append(p)
            # aba
            pouches.append(beveled_box("Aba", h + Vector((0, -0.058, 0.055)), (0.066, 0.008, 0.04), 0.003, 2))
    # bolsa administrativa no peito
    h, _ = snap_to_surface(vb, 0.0, 1.31)
    if h:
        pouches.append(beveled_box("BolsaAdm", h + Vector((0, -0.018, 0)), (0.15, 0.035, 0.10), 0.008, 3))
    # rádio (lado esquerdo do peito)
    h, _ = snap_to_surface(vb, 0.105, 1.36)
    if h:
        pouches.append(beveled_box("Radio", h + Vector((0, -0.025, 0)), (0.05, 0.045, 0.10), 0.007, 3))
        pouches.append(skin_object("Antena", [tuple(h + Vector((0.012, -0.03, 0.05))), tuple(h + Vector((0.02, -0.03, 0.20)))],
                                   [(0, 1)], [0.004, 0.003], subsurf=1))
    # bolsas laterais
    for s in (1, -1):
        o = Vector((s * 1.0, 0.0, 1.17))
        h2, _, _, _ = vb.ray_cast(o, Vector((-s, 0, 0)))
        if h2:
            pouches.append(beveled_box("BolsaLateral", h2 + Vector((s * 0.03, 0.01, 0)), (0.05, 0.09, 0.11), 0.008, 3))
    # placa traseira / mochila de hidratação
    o = Vector((0, 1.0, 1.25))
    h2, _, _, _ = vb.ray_cast(o, Vector((0, -1, 0)))
    if h2:
        pouches.append(beveled_box("Hidratacao", h2 + Vector((0, 0.04, 0.0)), (0.22, 0.07, 0.30), 0.02, 4))
    for p in pouches:
        set_material(p, M["metal"] if p.name.startswith("Antena") else M["pouch"])
    # fitas MOLLE horizontais no colete
    molle = []
    for z in (1.10, 1.14, 1.18, 1.22):
        molle.append(band_from(vest, "Molle", lambda c, z=z: abs(c.z - z) < 0.006 and c.y < -0.02, 0.002, 0.002))
    for mo in molle:
        set_material(mo, M["strap"])

    # gola de balaclava (neck gaiter): cobre o pescoço e funde na mandíbula
    gaiter = skin_object("GolaBalaclava",
        [(0, 0.012, 1.47), (0, 0.016, 1.52), (0, 0.010, 1.565), (0, -0.002, 1.595)],
        [(0, 1), (1, 2), (2, 3)],
        [(0.096, 0.090), (0.086, 0.087), (0.082, 0.090), (0.075, 0.084)], subsurf=2)
    set_material(gaiter, M["bala"])
    # gola da camisa de combate
    collar = skin_object("Gola", [(0, 0.012, 1.475), (0, 0.014, 1.53)], [(0, 1)], [(0.114, 0.106), (0.102, 0.100)], subsurf=2)
    set_material(collar, M["camo"])
    # cinto
    belt = band_from(body, "Cinto", lambda c: 0.965 < c.z < 1.022, 0.012, 0.012)
    set_material(belt, M["strap"])
    h, _ = snap_to_surface(BVHTree.FromObject(belt, bpy.context.evaluated_depsgraph_get()), 0.0, 0.993)
    buckle = beveled_box("Fivela", h + Vector((0, -0.004, 0)), (0.05, 0.01, 0.035), 0.003) if h else None
    if buckle: set_material(buckle, M["metal"])

    # coldre na coxa direita
    hol = beveled_box("Coldre", (-0.17, 0.0, 0.82), (0.04, 0.09, 0.17), 0.012, 3, rot=(0.15, 0, 0))
    set_material(hol, M["pouch"])
    holstrap = beveled_box("FitaColdre", (-0.11, 0.0, 0.76), (0.13, 0.16, 0.025), 0.01, 3)
    # fita da perna: anel ao redor da coxa
    bodyb = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    bpy.data.objects.remove(holstrap)
    legstrap = band_from(body, "FitaPerna", lambda c: 0.745 < c.z < 0.77 and c.x < -0.02, 0.006, 0.004)
    set_material(legstrap, M["strap"])

    # joelheiras
    kneepads = []
    for s in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1,
                                             location=(s * 0.106, -0.042, 0.53))
        k = bpy.context.active_object; k.name = "Joelheira"
        k.scale = (0.052, 0.022, 0.065)
        apply_transform(k); smooth(k)
        set_material(k, M["pouch"]); kneepads.append(k)

    # luvas
    gloveL, fj = build_glove()
    gloveL.data.materials.clear(); gloveL.data.materials.append(M["glove"])
    gloveR = mirror_copy(gloveL, "Luva.R")

    bootL = build_boot()
    bootL.data.materials.append(M["boot"]); bootL.data.materials.append(M["sole"])
    for p in bootL.data.polygons:
        p.material_index = 1 if p.center.z < 0.03 else 0
    bootR = mirror_copy(bootL, "Coturno.R")

    HEAD_DROP = 0.03
    for o in [head] + helmet_parts + face:
        for vv in o.data.vertices:
            vv.co.z -= HEAD_DROP
    groups = {
        "body": [body],
        "head": [head] + helmet_parts + face,
        "vest": [vest] + pouches + molle,
        "belt": [belt] + ([buckle] if buckle else []),
        "collar": [collar],
        "gaiter": [gaiter],
        "thighR": [hol, legstrap],
        "knee": kneepads,
        "gloveL": [gloveL], "gloveR": [gloveR],
        "bootL": [bootL], "bootR": [bootR],
    }
    return groups, M, fj

# ------------------------------------------------------------------ rig
def build_rig(fj):
    arm = bpy.data.armatures.new("RigSoldado")
    rig = link(bpy.data.objects.new("RigSoldado", arm))
    activate(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.edit_bones
    def bone(name, h, t, parent=None, connect=False):
        b = eb.new(name); b.head = h; b.tail = t
        if parent: b.parent = eb[parent]; b.use_connect = connect
        return b
    bone("hips", J["pelvis"] + Vector((0, 0, -0.05)), J["spine1"])
    bone("spine", J["spine1"], J["spine2"], "hips", True)
    bone("chest", J["spine2"], J["neck0"] + Vector((0, 0, -0.04)), "spine", True)
    bone("neck", J["neck0"], J["neck1"], "chest")
    bone("head", J["neck1"], J["headtop"] - Vector((0, 0, 0.03)), "neck", True)
    for s, sf in ((1, "L"), (-1, "R")):
        m = lambda v: Vector((v.x * s, v.y, v.z))
        bone("thigh." + sf, m(J["hip"]), m(J["knee"]), "hips")
        bone("shin." + sf, m(J["knee"]), m(J["ankle"]), "thigh." + sf, True)
        bone("foot." + sf, m(J["ankle"]), m(Vector((J["toe"].x, -0.10, 0.04))), "shin." + sf, True)
        bone("toe." + sf, m(Vector((J["toe"].x, -0.10, 0.04))), m(Vector((J["toe"].x, -0.17, 0.04))), "foot." + sf, True)
        bone("shoulder." + sf, m(J["clav"]), m(J["shoulder"]), "chest")
        bone("upper_arm." + sf, m(J["shoulder"]), m(J["elbow"]), "shoulder." + sf, True)
        bone("forearm." + sf, m(J["elbow"]), m(J["wrist"]), "upper_arm." + sf, True)
        bone("hand." + sf, m(J["wrist"]), m(J["wrist"] + ADIR * 0.085), "forearm." + sf, True)
        for fname, pts in fj.items():
            prev = "hand." + sf
            for i in range(3):
                nm = f"{fname}_{i+1}.{sf}"
                bone(nm, m(pts[i]), m(pts[i + 1]), prev, i > 0)
                prev = nm
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig

def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (p - (a + ab * t)).length

def weight_object(obj, rig, allowed, power=5.0, topk=3, side_aware=True):
    bones = [b for b in rig.data.bones if any(b.name.startswith(a) for a in allowed)]
    segs = [(b.name, b.head_local.copy(), b.tail_local.copy()) for b in bones]
    vgs = {}
    for v in obj.data.vertices:
        p = v.co
        cand = []
        for name, a, b in segs:
            if side_aware and abs(p.x) > 0.03:
                if name.endswith(".L") and p.x < 0: continue
                if name.endswith(".R") and p.x > 0: continue
            d = seg_dist(p, a, b)
            cand.append((d, name))
        if not cand:
            continue
        cand.sort()
        cand = cand[:topk]
        ws = [(1.0 / max(d, 0.004) ** power, n) for d, n in cand]
        tot = sum(w for w, _ in ws)
        for w, n in ws:
            w /= tot
            if w < 0.02: continue
            if n not in vgs:
                vgs[n] = obj.vertex_groups.get(n) or obj.vertex_groups.new(name=n)
            vgs[n].add([v.index], w, 'REPLACE')

def rig_and_join(groups, rig):
    sides = lambda *b: [x + s for x in b for s in (".L", ".R")]
    fingers = ["indicador", "medio", "anelar", "minimo", "polegar"]
    rules = {
        "body": (["hips", "spine", "chest", "neck", "head"] + sides("thigh", "shin", "foot", "shoulder", "upper_arm", "forearm", "hand"), 5.0),
        "head": (["head"], 1),
        "vest": (["spine", "chest"], 3.0),
        "belt": (["hips", "spine"], 3.0),
        "collar": (["chest", "neck"], 3.0),
        "gaiter": (["chest", "neck", "head"], 4.0),
        "thighR": (["thigh.R"], 1),
        "knee": (sides("thigh", "shin"), 4.0),
        "gloveL": (["forearm.L", "hand.L"] + [f"{f}_" for f in fingers], 6.0),
        "gloveR": (["forearm.R", "hand.R"] + [f"{f}_" for f in fingers], 6.0),
        "bootL": (["shin.L", "foot.L", "toe.L"], 4.0),
        "bootR": (["shin.R", "foot.R", "toe.R"], 4.0),
    }
    allobjs = []
    for g, objs in groups.items():
        allowed, pw = rules[g]
        for o in objs:
            if g in ("gloveL", "gloveR"):
                sf = ".L" if g == "gloveL" else ".R"
                allowed2 = [a if a.endswith(sf) else a for a in allowed]
                # dedos: filtra só o lado correto
                bl = [b.name for b in rig.data.bones if any(b.name.startswith(a) for a in allowed2) and b.name.endswith(sf)]
                weight_object(o, rig, bl, power=pw, topk=2, side_aware=False)
            else:
                weight_object(o, rig, allowed, power=pw)
            allobjs.append(o)
    activate(groups["body"][0])
    for o in allobjs:
        o.select_set(True)
    bpy.ops.object.join()
    sold = bpy.context.active_object
    sold.name = "Soldado"
    sold.data.name = "Soldado"
    # limpa materiais duplicados mantendo ordem
    m = sold.modifiers.new("Armature", 'ARMATURE'); m.object = rig
    sold.parent = rig
    return sold

# ------------------------------------------------------------------ cena / render
def setup_scene():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 900
    sc.render.resolution_y = 1200
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items] else 'None'
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.42, 0.44, 0.47, 1); bg.inputs["Strength"].default_value = 0.18
    # chão
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    fl = bpy.context.active_object; fl.name = "Chao"
    fm = principled("Chao", (0.32, 0.32, 0.33), rough=0.8); set_material(fl, fm)
    def area(name, loc, energy, size, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.size = size; ld.color = color
        lo = link(bpy.data.objects.new(name, ld)); lo.location = loc
        d = Vector((0, 0, 1.1)) - Vector(loc)
        lo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        return lo
    area("Key", (-2.2, -2.8, 3.0), 260, 2.0, (1.0, 0.96, 0.9))
    area("Fill", (2.8, -2.0, 1.6), 70, 3.0, (0.85, 0.9, 1.0))
    area("Rim", (0.5, 3.0, 2.8), 260, 1.5)
    cd = bpy.data.cameras.new("Cam"); cd.lens = 70
    cam = link(bpy.data.objects.new("Cam", cd)); sc.camera = cam
    return cam

def shoot(cam, path, loc, target=(0, 0, 0.95), lens=70):
    cam.location = loc
    cam.data.lens = lens
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
    groups, M, fj = build_all()
    rig = build_rig(fj)
    sold = rig_and_join(groups, rig)
    smooth(sold)
    activate(sold)
    print("VERTS", len(sold.data.vertices), "FACES", len(sold.data.polygons))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "soldado_tmp.blend"))
