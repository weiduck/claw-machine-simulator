# -*- coding: utf-8 -*-
"""出預覽圖（靜態、低取樣，本機輕量）
用法：blender -b 飛絡力_F17Q.blend --python 出圖_F17Q.py -- [縮放%] [取樣數] [鏡頭名...]
三種尺寸共用：換成 飛絡力_F09W_L.blend 或 飛絡力_F03J_XL.blend，檔名前面會自動加上 F09W_L_、F03J_XL_。
"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "預覽圖")
os.makedirs(OUT, exist_ok=True)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
pct = int(argv[0]) if len(argv) > 0 else 100
spp = int(argv[1]) if len(argv) > 1 else 72
only = argv[2:]
STEM = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
PRE = "" if STEM == "飛絡力_F17Q" else STEM.replace("飛絡力_", "") + "_"
SHOTS = {  # 鏡頭名: (寬, 高, 開門角度)
    "01_正面斜角": (1200, 1600, 0), "02_正面": (1200, 1600, 0), "03_左側面": (1200, 1600, 0),
    "04_背面斜角": (1200, 1600, 0), "05_控制箱特寫": (1600, 1200, 0), "06_爪子與天車": (1600, 1200, 105),
    "07_開門看內部": (1200, 1600, 105),
}
sc = bpy.context.scene
sc.render.engine = "CYCLES"
cy = sc.cycles
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == "METAL")
    cy.device = "GPU"
except Exception as e:
    print("GPU 不可用，改 CPU", e)
cy.samples = spp
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.03
cy.use_denoising = True
cy.max_bounces = 8; cy.transparent_max_bounces = 12; cy.glossy_bounces = 4; cy.diffuse_bounces = 3
cy.caustics_reflective = False; cy.caustics_refractive = False
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"
sc.render.resolution_percentage = pct
hinge = bpy.data.objects.get("前門鉸鍊軸_轉這個開門")
for name, (w, h, ang) in SHOTS.items():
    if only and name not in only:
        continue
    cam = bpy.data.objects.get(name)
    if cam is None:
        print("找不到鏡頭", name); continue
    sc.camera = cam
    sc.render.resolution_x = w; sc.render.resolution_y = h
    if hinge:
        hinge.rotation_euler[2] = math.radians(ang)
    sc.render.filepath = os.path.join(OUT, PRE + name + ("" if pct == 100 else "_草稿") + ".png")
    bpy.ops.render.render(write_still=True)
    print("已出圖", sc.render.filepath)
if hinge:
    hinge.rotation_euler[2] = 0
