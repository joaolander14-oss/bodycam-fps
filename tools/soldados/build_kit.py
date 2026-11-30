"""
Kit de soldados para o jogo (Blender 5.x):  blender -b -P build_kit.py -- <saida.glb>
Usa o gerador do soldado (build_soldier.py, mesmo diretório) e modela as variações:
  corpo, cabeça, luvas, botas + coberturas de cabeça (capacete, NVG, boonie, boina, boné, gorro, balaclava, headset, óculos),
  coletes (placas, pesado, peitoral, leve) e mochilas (assalto, ruck, rádio, médico, hidratação) + cartucheira.
Tudo vai no MESMO rig (51 ossos) e é decimado para baixo custo. O jogo monta cada agente escolhendo as peças.
"""
import sys, os, math, runpy
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[-1] if sys.argv[-1].endswith(".glb") else os.path.join(HERE, "soldier_kit.glb")

# ---- carrega o gerador original (sem rodar o __main__) e separa o capacete da cabeça
src = open(os.path.join(HERE, "build_soldier.py"), encoding="utf-8").read()
src = src.replace('if __name__ == "__main__":', "if False:")
src = src.replace('"head": [head] + helmet_parts + face,', '"head": [head] + face, "helmet": helmet_parts,')
src = src.replace("OUT = sys.argv[-1] if len(sys.argv) > 1 else \"out\"\nos.makedirs(OUT, exist_ok=True)", "OUT = '.'")
G = {"__name__": "bs"}
exec(compile(src, "build_soldier.py", "exec"), G)
for k in ("reset", "link", "activate", "apply_mods", "apply_transform", "smooth", "mesh_from_bm", "skin_object", "beveled_box",
          "band_from", "set_material", "snap_to_surface", "principled", "build_all", "build_rig", "weight_object"):
    globals()[k] = G[k]
J = G["J"]
HC = Vector((0.0, 0.0, J["head"].z - 0.03))      # centro do crânio depois do HEAD_DROP

# ---------------------------------------------------------------- utilidades de modelagem
def sphere(name, loc, scale, seg=40, rings=24, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = scale; apply_transform(o); return o

def cut_faces(o, kill_fn):
    bm = bmesh.new(); bm.from_mesh(o.data)
    kill = [f for f in bm.faces if kill_fn(f.calc_center_median(), [v.co for v in f.verts])]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data); bm.free()

def shell(o, thick, bevel=0.0025):
    s = o.modifiers.new("S", 'SOLIDIFY'); s.thickness = -abs(thick); s.use_even_offset = True
    if bevel:
        b = o.modifiers.new("B", 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
    apply_mods(o); smooth(o); return o

def dome(name, loc, rad, zcut, thick, mat, yfun=None):
    o = sphere(name, loc, rad, 48, 28)
    cut_faces(o, lambda c, vs: any(v.z < zcut + (yfun(v.y) if yfun else 0.0) for v in vs))
    shell(o, thick); set_material(o, mat); return o

def cyl(name, loc, r, depth, rot=(0, 0, 0), seg=24, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = scale; apply_transform(o); smooth(o); return o

def uv_cube(o, size=0.45):
    activate(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.cube_project(cube_size=size); bpy.ops.object.mode_set(mode='OBJECT')

def join(objs, name):
    objs = [o for o in objs if o and o.name in bpy.data.objects]
    if not objs: return None
    activate(objs[0])
    for o in objs: o.select_set(True)
    bpy.ops.object.join(); o = bpy.context.active_object; o.name = name; o.data.name = name; return o

def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)

def decimate(o, target):
    t = tris(o)
    if t <= target: return
    activate(o); m = o.modifiers.new("D", 'DECIMATE'); m.decimate_type = 'COLLAPSE'; m.ratio = max(0.02, target / t); m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=m.name); smooth(o)

def solid_mats():
    """Troca os materiais procedurais por cores simples (o jogo recolore por nome)."""
    cols = {"Camuflado": (0.30, 0.30, 0.18), "Balaclava": (0.03, 0.03, 0.03), "Pele": (0.35, 0.22, 0.15), "Esclera": (0.72, 0.68, 0.63), "Iris": (0.1, 0.05, 0.02),
            "Pupila": (0.005, 0.005, 0.005), "Cabelo": (0.03, 0.022, 0.016), "Labios": (0.27, 0.13, 0.095), "Capacete": (0.33, 0.29, 0.2), "Metal": (0.08, 0.08, 0.08),
            "Fitas": (0.12, 0.11, 0.08), "Colete": (0.15, 0.16, 0.095), "Bolsos": (0.2, 0.2, 0.12), "Luvas": (0.04, 0.04, 0.04), "Coturno": (0.36, 0.28, 0.18),
            "Solado": (0.03, 0.03, 0.03), "Lente": (0.02, 0.025, 0.03), "Boina": (0.4, 0.08, 0.1), "Gorro": (0.1, 0.1, 0.11), "Pacote": (0.2, 0.2, 0.12)}
    for m in bpy.data.materials:
        base = m.name.split(".")[0]
        c = cols.get(base)
        if c is None: continue
        m.name = base if m.name != base and base not in bpy.data.materials else m.name
        m.use_nodes = True; nt = m.node_tree
        for n in list(nt.nodes):
            if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
        out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
        b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = 0.8
        nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])

def mat(name, color=(0.2, 0.2, 0.2), rough=0.8):
    m = bpy.data.materials.get(name) or principled(name, color, rough=rough); return m

# ---------------------------------------------------------------- montagem
groups, M, fj = build_all()
M["beret"] = mat("Boina", (0.4, 0.08, 0.1)); M["beanie"] = mat("Gorro", (0.1, 0.1, 0.11)); M["pack"] = mat("Pacote", (0.2, 0.2, 0.12))
M["lens"] = mat("Lente", (0.02, 0.025, 0.03))
rig = build_rig(fj)
body = groups["body"][0]
bpy.context.view_layer.update()

# ---- coberturas de cabeça
H = {}
H["boonie"] = [dome("boonie_d", HC + Vector((0, 0.004, 0.035)), (0.113, 0.128, 0.102), HC.z + 0.032, 0.008, M["camo"]),
               cyl("boonie_b", HC + Vector((0, 0.004, 0.034)), 0.205, 0.03, scale=(1.0, 1.06, 1.0))]
bp = H["boonie"][1]; cut_faces(bp, lambda c, vs: False)
# aba: cone aberto em cima (anel) – cria a partir de um cone e fura o topo
bpy.data.objects.remove(H["boonie"][1]); bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.205, radius2=0.118, depth=0.035, end_fill_type='NOTHING', location=HC + Vector((0, 0.004, 0.036)))
br = bpy.context.active_object; br.name = "boonie_b"; br.scale = (1, 1.06, 1); apply_transform(br); shell(br, 0.006, 0.0); set_material(br, M["camo"]); H["boonie"][1] = br
H["cap"] = [dome("cap_d", HC + Vector((0, 0.002, 0.03)), (0.108, 0.123, 0.092), HC.z + 0.036, 0.007, M["camo"], lambda y: 0.0)]
vis = G["beveled_box"]("cap_v", (0, -0.135, HC.z + 0.036), (0.105, 0.075, 0.008), 0.003, 2, rot=(0.3, 0, 0)); set_material(vis, M["camo"]); H["cap"].append(vis)
H["beret"] = [sphere("beret", HC + Vector((0.02, 0.0, 0.098)), (0.137, 0.142, 0.05), 40, 20, rot=(0, math.radians(12), 0))]
set_material(H["beret"][0], M["beret"])
bd = G["beveled_box"]("beret_badge", (-0.07, -0.085, HC.z + 0.105), (0.03, 0.01, 0.026), 0.003, 2); set_material(bd, M["metal"]); H["beret"].append(bd)
H["beanie"] = [dome("beanie", HC + Vector((0, 0.003, 0.005)), (0.106, 0.121, 0.125), HC.z + 0.028, 0.008, M["beanie"], lambda y: -0.012 * max(0.0, -y / 0.1))]
H["bala"] = []
bal = sphere("bala", HC + Vector((0, 0.004, 0.0)), (0.094, 0.107, 0.124), 48, 28)
cut_faces(bal, lambda c, vs: c.z < HC.z - 0.085 or (c.y < -0.04 and abs(c.x) < 0.058 and HC.z - 0.018 < c.z < HC.z + 0.043))
shell(bal, 0.0035, 0.0); set_material(bal, M["bala"]); H["bala"].append(bal)
# headset: arco + conchas + microfone
arc = [(0.098 * math.cos(t), 0.0, HC.z + 0.02 + 0.125 * math.sin(t)) for t in [0.15 + i * (math.pi - 0.3) / 9 for i in range(10)]]
band = skin_object("hs_band", arc, [(i, i + 1) for i in range(9)], [(0.005, 0.011)] * 10, subsurf=1); set_material(band, M["strap"])
cups = []
for s in (1, -1):
    cp = cyl("hs_cup", (s * 0.105, 0.0, HC.z - 0.005), 0.038, 0.034, rot=(0, math.radians(90), 0), scale=(1.0, 1.0, 1.0)); set_material(cp, M["strap"]); cups.append(cp)
mic = skin_object("hs_mic", [(0.100, -0.012, HC.z - 0.015), (0.088, -0.07, HC.z - 0.05), (0.035, -0.105, HC.z - 0.062)], [(0, 1), (1, 2)], [(0.003, 0.003)] * 3, subsurf=1); set_material(mic, M["strap"])
tip = sphere("hs_tip", (0.035, -0.108, HC.z - 0.062), (0.011, 0.011, 0.011), 12, 8); set_material(tip, M["metal"])
H["headset"] = [band, mic, tip] + cups
# óculos
gl = []
for s in (1, -1):
    r = cyl("gl_lens", (s * 0.034, -0.1035, HC.z + 0.004), 0.021, 0.0025, rot=(math.radians(90), 0, 0), seg=20); set_material(r, M["lens"]); gl.append(r)
    fr = skin_object("gl_fr", [(s * 0.034 + 0.021 * math.cos(a), -0.1045, HC.z + 0.004 + 0.021 * math.sin(a)) for a in [i * 2 * math.pi / 14 for i in range(14)]] + [(s * 0.034 + 0.021, -0.1045, HC.z + 0.004)],
                     [(i, i + 1) for i in range(14)], [(0.0016, 0.0022)] * 15, subsurf=0); set_material(fr, M["metal"]); gl.append(fr)
    tm = skin_object("gl_arm", [(s * 0.055, -0.100, HC.z + 0.006), (s * 0.086, -0.04, HC.z + 0.008), (s * 0.088, 0.0, HC.z + 0.004)], [(0, 1), (1, 2)], [(0.0018, 0.0022)] * 3, subsurf=0); set_material(tm, M["metal"]); gl.append(tm)
gl.append(G["beveled_box"]("gl_bridge", (0, -0.1045, HC.z + 0.008), (0.024, 0.003, 0.003), 0.001, 1)); set_material(gl[-1], M["metal"])
H["glasses"] = gl
# NVG: aproveita a caixa original e acrescenta os tubos
nvg_old = [o for o in groups["helmet"] if o.name.startswith("NVG")]
groups["helmet"] = [o for o in groups["helmet"] if not o.name.startswith("NVG")]
nvg = nvg_old[:]
for s in (1, -1):
    tb = cyl("nvg_tube", (s * 0.026, -0.168, HC.z + 0.088), 0.019, 0.07, rot=(math.radians(90), 0, 0), seg=18); set_material(tb, M["metal"]); nvg.append(tb)
nbox = G["beveled_box"]("nvg_box", (0, -0.146, HC.z + 0.088), (0.09, 0.05, 0.045), 0.006, 2); set_material(nbox, M["metal"]); nvg.append(nbox)
H["nvg"] = nvg

# ---- coletes
def back_y(z, objs):
    bm_obj = objs[0]; bv = BVHTree.FromObject(bm_obj, bpy.context.evaluated_depsgraph_get())
    h, _, _, _ = bv.ray_cast(Vector((0, 1.0, z)), Vector((0, -1, 0))); return h.y if h else 0.16
plate_vest = groups["vest"][0]
radio_objs = [o for o in groups["vest"] if o.name.startswith(("Radio", "Antena"))]
hydr_objs = [o for o in groups["vest"] if o.name.startswith("Hidratacao")]
groups["vest"] = [o for o in groups["vest"] if o not in radio_objs and o not in hydr_objs]
V = {"plate": groups["vest"]}

def vest_from(name, keep, off, thick, subs=1):
    o = band_from(body, name, keep, off, thick, subsurf=subs); set_material(o, M["vest"]); return o
chest_v = vest_from("chest_v", lambda c: (1.20 < c.z < 1.455 and abs(c.x) < 0.178) or (1.40 <= c.z < 1.515 and 0.05 < abs(c.x) < 0.14 and abs(c.y) < 0.2), 0.014, 0.016)
cvb = BVHTree.FromObject(chest_v, bpy.context.evaluated_depsgraph_get()); cp = []
for x in (-0.085, 0.0, 0.085):
    h, _ = snap_to_surface(cvb, x, 1.31)
    if h: cp.append(G["beveled_box"]("cp_mag", h + Vector((0, -0.032, 0)), (0.074, 0.05, 0.115), 0.008, 3)); cp.append(G["beveled_box"]("cp_flap", h + Vector((0, -0.061, 0.048)), (0.076, 0.008, 0.035), 0.003, 2))
h, _ = snap_to_surface(cvb, 0.0, 1.43)
if h: cp.append(G["beveled_box"]("cp_util", h + Vector((0, -0.02, 0)), (0.14, 0.03, 0.05), 0.006, 2))
for o in cp: set_material(o, M["pouch"])
V["chest"] = [chest_v] + cp
light_v = vest_from("light_v", lambda c: (1.40 <= c.z < 1.515 and 0.05 < abs(c.x) < 0.14 and abs(c.y) < 0.2) or (abs(c.z - 1.33) < 0.025 and abs(c.x) < 0.178), 0.012, 0.01)
lp = []
lvb = BVHTree.FromObject(light_v, bpy.context.evaluated_depsgraph_get())
for x in (-0.07, 0.07):
    h, _ = snap_to_surface(lvb, x, 1.33)
    if h: lp.append(G["beveled_box"]("lp_pouch", h + Vector((0, -0.024, -0.03)), (0.075, 0.04, 0.09), 0.007, 2))
for o in lp: set_material(o, M["pouch"])
V["light"] = [light_v] + lp
# pesado: placas + ombreiras + proteção da virilha + bolsas laterais grandes
hv = vest_from("heavy_v", lambda c: (1.02 < c.z < 1.46 and abs(c.x) < 0.19) or (1.40 <= c.z < 1.515 and 0.05 < abs(c.x) < 0.14 and abs(c.y) < 0.2), 0.02, 0.03)
hx = []
for s in (1, -1):
    ps = sphere("pauldron", (s * 0.255, 0.0, 1.465), (0.09, 0.075, 0.05), 20, 12); set_material(ps, M["vest"]); hx.append(ps)
hx.append(G["beveled_box"]("groin", (0, -0.13, 0.9), (0.15, 0.035, 0.15), 0.01, 3)); hx[-1].data.materials.append(M["vest"]); set_material(hx[-1], M["vest"])
hvb = BVHTree.FromObject(hv, bpy.context.evaluated_depsgraph_get())
for x in (-0.09, 0.0, 0.09):
    h, _ = snap_to_surface(hvb, x, 1.15)
    if h: hx.append(G["beveled_box"]("hv_mag", h + Vector((0, -0.03, 0)), (0.078, 0.06, 0.14), 0.008, 3)); set_material(hx[-1], M["pouch"])
for s in (1, -1):
    hx.append(G["beveled_box"]("hv_side", (s * 0.225, 0.0, 1.16), (0.06, 0.1, 0.14), 0.01, 3)); set_material(hx[-1], M["pouch"])
V["heavy"] = [hv] + hx

# ---- mochilas
yb = back_y(1.30, [plate_vest])
K = {}
K["hydr"] = hydr_objs
K["assault"] = [G["beveled_box"]("ak_box", (0, yb + 0.085, 1.30), (0.31, 0.15, 0.37), 0.02, 4), G["beveled_box"]("ak_top", (0, yb + 0.09, 1.52), (0.27, 0.13, 0.08), 0.015, 3)]
K["ruck"] = [G["beveled_box"]("rk_box", (0, yb + 0.12, 1.28), (0.34, 0.2, 0.52), 0.025, 4), G["beveled_box"]("rk_lid", (0, yb + 0.12, 1.57), (0.31, 0.2, 0.08), 0.02, 3),
             cyl("rk_roll", (0, yb + 0.25, 1.03), 0.07, 0.36, rot=(0, math.radians(90), 0), seg=20)]
K["radio"] = [G["beveled_box"]("rd_box", (0, yb + 0.06, 1.32), (0.27, 0.12, 0.30), 0.015, 3), G["beveled_box"]("rd_ctl", (0.08, yb + 0.125, 1.42), (0.1, 0.02, 0.06), 0.004, 2),
              skin_object("rd_ant", [(0.1, yb + 0.12, 1.45), (0.1, yb + 0.12, 2.1)], [(0, 1)], [0.005, 0.003], subsurf=1)]
K["medic"] = [G["beveled_box"]("md_box", (0, yb + 0.085, 1.30), (0.31, 0.16, 0.38), 0.02, 4), G["beveled_box"]("md_lid", (0, yb + 0.09, 1.52), (0.3, 0.17, 0.08), 0.015, 3)]
for k, objs in K.items():
    for o in objs:
        if k == "hydr": continue
        set_material(o, M["metal"] if o.name == "rd_ant" else M["pack"])
bandolier = []
for s in (1, -1):
    bandolier.append(G["beveled_box"]("bd_band", (0, -0.17, 1.28), (0.05, 0.03, 0.42), 0.006, 2, rot=(0, s * 0.55, 0)))
    for i in range(5):
        t = (i - 2) * 0.075   # pente de cartuchos ao longo da fita diagonal
        bandolier.append(G["beveled_box"]("bd_cart", (t * math.sin(s * 0.55), -0.188, 1.28 + t * math.cos(0.55)), (0.026, 0.022, 0.05), 0.003, 1, rot=(0, s * 0.55, 0)))
for o in bandolier: set_material(o, M["strap"])

# ---------------------------------------------------------------- pesos e junção
sides = lambda *b: [x + s for x in b for s in (".L", ".R")]
def W(objs, allowed, pw=3.0, aware=True, topk=3):
    for o in objs:
        if o and o.type == 'MESH': weight_object(o, rig, allowed, power=pw, topk=topk, side_aware=aware)
bonesH = ["head"]; bonesT = ["spine", "chest"]
for k, objs in H.items(): W(objs, bonesH, 1.0)
for k, objs in V.items(): W(objs, bonesT, 3.0)
for k, objs in K.items(): W(objs, bonesT, 3.0)
W(bandolier, bonesT, 3.0)
W(radio_objs, bonesT, 3.0)
W(groups["helmet"], bonesH, 1.0)
W(groups["head"], bonesH, 1.0)
W(groups["body"], ["hips", "spine", "chest", "neck", "head"] + sides("thigh", "shin", "foot", "shoulder", "upper_arm", "forearm", "hand"), 5.0)
W(groups["belt"], ["hips", "spine"], 3.0); W(groups["collar"], ["chest", "neck"], 3.0); W(groups["gaiter"], ["chest", "neck", "head"], 4.0)
W(groups["thighR"], ["thigh.R"], 1.0); W(groups["knee"], sides("thigh", "shin"), 4.0)
fingers = ["indicador", "medio", "anelar", "minimo", "polegar"]
for g, sf in (("gloveL", ".L"), ("gloveR", ".R")):
    bl = [b.name for b in rig.data.bones if any(b.name.startswith(a) for a in ["forearm" + sf, "hand" + sf] + [f + "_" for f in fingers]) and b.name.endswith(sf)]
    W(groups[g], bl, 6.0, False, 2)
for g, sfx in (("bootL", [".L"]), ("bootR", [".R"])):
    W(groups[g], ["shin" + sfx[0], "foot" + sfx[0], "toe" + sfx[0]], 4.0)

P = {}   # peças finais
P["P_body"] = join(groups["body"] + groups["collar"] + groups["gaiter"] + groups["belt"] + groups["knee"] + groups["thighR"], "P_body")
P["P_head"] = join(groups["head"], "P_head")
P["P_gloves"] = join(groups["gloveL"] + groups["gloveR"], "P_gloves")
P["P_boots"] = join(groups["bootL"] + groups["bootR"], "P_boots")
P["H_helmet"] = join(groups["helmet"], "H_helmet")
for k, objs in H.items(): P["H_" + k] = join(objs, "H_" + k)
for k, objs in V.items(): P["V_" + k] = join(objs, "V_" + k)
for k, objs in K.items(): P["K_" + k] = join(objs, "K_" + k)
P["X_bandolier"] = join(bandolier, "X_bandolier")
P["K_radio_chest"] = join(radio_objs, "K_radio_chest")
# UV camuflado (cubo) só onde há camuflagem
for n in ("P_body", "H_boonie", "H_cap"): uv_cube(P[n], 0.5)
BUDGET = {"P_body": 7000, "P_head": 4500, "P_gloves": 1600, "P_boots": 900, "H_helmet": 1500, "H_nvg": 500, "H_boonie": 900, "H_cap": 700, "H_beret": 400, "H_beanie": 700, "H_bala": 1200,
          "H_headset": 700, "H_glasses": 500, "V_plate": 3200, "V_heavy": 3200, "V_chest": 1800, "V_light": 700, "K_hydr": 500, "K_assault": 600, "K_ruck": 900, "K_radio": 700, "K_medic": 600,
          "X_bandolier": 500, "K_radio_chest": 400}
solid_mats()
report = []
for n, o in P.items():
    if o is None: continue
    before = tris(o); decimate(o, BUDGET.get(n, 1000)); report.append((n, before, tris(o)))
    m = o.modifiers.new("Armature", 'ARMATURE'); m.object = rig; o.parent = rig; o.matrix_parent_inverse = rig.matrix_world.inverted()
for n, b, a in report: print("PART %-14s %6d -> %5d" % (n, b, a))
print("TOTAL", sum(a for _, _, a in report))
# remove sobras que não entraram em peças (ex.: objetos órfãos)
keep = set(o.name for o in P.values() if o) | {rig.name}
for o in list(bpy.data.objects):
    if o.name not in keep: bpy.data.objects.remove(o)
for o in bpy.context.scene.objects: o.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=False, export_skins=True, export_animations=False,
                          export_yup=True, export_vertex_color='ACTIVE', export_image_format='NONE')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(OUT), "soldier_kit.blend"))
print("EXPORT", OUT, os.path.getsize(OUT))
