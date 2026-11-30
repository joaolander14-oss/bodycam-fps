# Pré-visualização: monta combinações de peças do kit e renderiza (Workbench). blender -b -P prev_kit.py -- <glb> <png>
import bpy, sys, os
from mathutils import Vector
GLB, PNG = sys.argv[-2], sys.argv[-1]
combos = [("H_helmet","V_plate","K_assault"), ("H_boonie","V_chest","K_ruck"), ("H_beret","V_light","K_hydr"), ("H_bala","V_heavy","K_radio"),
          ("H_cap","V_plate","K_medic"), ("H_headset","V_chest","K_hydr"), ("H_beanie","V_light","K_assault"), ("H_nvg","V_plate","K_hydr")]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
objs = {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH'}
print("MESHES", sorted(objs))
always = ["P_body", "P_head", "P_gloves", "P_boots"]
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
sc.render.resolution_x = 2000; sc.render.resolution_y = 680
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = 5.9; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -6, 0.95); cam.rotation_euler = (1.5708, 0, 0)
rig = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE'][0]
# desenha cada combinação lado a lado: duplica as peças (cópias ligadas ao mesmo rig não funcionam bem; usa posição por instância de render em passes)
for i, c in enumerate(combos):
    for o in objs.values(): o.hide_render = True
    for n in always + list(c):
        if n in objs: objs[n].hide_render = False
    for vn, loc, rot in (("f", (0, -6, 0.95), (1.5708, 0, 0)), ("b", (0, 6, 0.95), (1.5708, 0, 3.14159)), ("s", (6, 0, 0.95), (1.5708, 0, 1.5708))):
        cam.location = loc; cam.rotation_euler = rot
        sc.render.filepath = PNG.replace(".png", "_%s%d.png" % (vn, i)); bpy.ops.render.render(write_still=True)
print("done")
