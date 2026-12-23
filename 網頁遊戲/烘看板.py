# -*- coding: utf-8 -*-
# 把看板（底圖＋紅字＋廠牌小字）和背面銘牌各拍成一張平面圖，網頁遊戲拿來當貼圖，省掉幾萬個三角形。
# 用法：blender -b blender/飛絡力_F17Q.blend    -P 網頁遊戲/烘看板.py -- 網頁遊戲/build/tex
#       blender -b blender/飛絡力_F09W_L.blend  -P 網頁遊戲/烘看板.py -- 網頁遊戲/build/tex _L
#       blender -b blender/飛絡力_F03J_XL.blend -P 網頁遊戲/烘看板.py -- 網頁遊戲/build/tex _XL
# 第二個參數是檔名後綴（要和 .blend 裡貼圖名的後綴一樣）。銘牌三台文字相同，只在沒有後綴（M）時烘一次。
# 拍的範圍從零件外框量，不寫死尺寸。不存檔，不會改到 .blend。
import bpy, sys, os
from math import pi
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0]
SUF = argv[1] if len(argv) > 1 else ''
os.makedirs(OUT, exist_ok=True)
MM = 0.001

sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'FLAT'
sc.display.shading.color_type = 'TEXTURE'
sc.display.shading.show_shadows = False
sc.display.shading.show_cavity = False
sc.display.shading.show_object_outline = False
sc.display.render_aa = '16'
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.render.film_transparent = False
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 84
sc.render.resolution_percentage = 100

for m in bpy.data.materials:
    nt = m.node_tree
    if nt:
        t = next((n for n in nt.nodes if n.type == 'TEX_IMAGE'), None)
        if t: nt.nodes.active = t

cam_d = bpy.data.cameras.new('烘圖相機'); cam_d.type = 'ORTHO'
cam = bpy.data.objects.new('烘圖相機', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam_d.clip_start = 0.01; cam_d.clip_end = 10


def bb(name):
    ob = bpy.data.objects[name]
    c = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
    lo = [min(v[i] for v in c) / MM for i in range(3)]; hi = [max(v[i] for v in c) / MM for i in range(3)]
    return lo, hi, [(a + b) / 2 for a, b in zip(lo, hi)]


def shot(name, keep, loc, rot, width_mm, height_mm, px_w):
    for ob in bpy.data.objects:
        ob.hide_render = not (ob.name in keep)
    cam.location = [v * MM for v in loc]; cam.rotation_euler = rot
    cam_d.ortho_scale = max(width_mm, height_mm) * MM
    sc.render.resolution_x = px_w
    sc.render.resolution_y = round(px_w * height_mm / width_mm)
    sc.render.filepath = os.path.join(OUT, name + '.jpg')
    bpy.ops.render.render(write_still=True)
    print('烘好', name, '%.0f×%.0f mm' % (width_mm, height_mm), sc.render.resolution_x, sc.render.resolution_y,
          [o for o in keep if o not in bpy.data.objects])


lo, hi, c = bb('看板底圖_正面')
shot('看板底圖_正面' + SUF, ['看板底圖_正面', '看板字_紅', '廠牌字_正面'],
     (c[0], -1000, c[2]), (pi / 2, 0, 0), hi[0] - lo[0], hi[2] - lo[2], 1388)
lo, hi, c = bb('看板底圖_右')
shot('看板底圖_側面' + SUF, ['看板底圖_右', '看板字_紅_右'],
     (hi[0] + 1000, c[1], c[2]), (pi / 2, 0, pi / 2), hi[1] - lo[1], hi[2] - lo[2], 1180)
if not SUF:
    lo, hi, c = bb('銘牌')
    shot('銘牌', ['銘牌', '銘牌字1', '銘牌字2', '銘牌字3'],
         (c[0], hi[1] + 1000, c[2]), (pi / 2, 0, pi), hi[0] - lo[0], hi[2] - lo[2], 560)
