# -*- coding: utf-8 -*-
"""選物販賣機二代三種尺寸並排的預覽圖（靜態、低取樣，本機輕量）
用法：blender -b --factory-startup --python 出圖_全系列.py -- [縮放%] [取樣數] [鏡頭名...]
會讀同資料夾的三個 .blend（先跑 建模_二代.py 產生），由左到右排 M、L、XL，正面切齊。
產出：../預覽圖/全系列_*.png、全系列_二代.blend（三台並排的場景檔）
"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "預覽圖")
os.makedirs(OUT, exist_ok=True)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
pct = int(argv[0]) if len(argv) > 0 else 100
spp = int(argv[1]) if len(argv) > 1 else 72
only = argv[2:]
MM = 0.001
GAP = 350.0          # 機台之間的間距（mm）
LINEUP = [  # 尺寸代號、名稱、.blend、根 collection、驗算檔
    ("M", "標準台", "飛絡力_F17Q.blend", "飛絡力F17Q", "尺寸驗算.json"),
    ("L", "中型", "飛絡力_F09W_L.blend", "飛絡力F09W", "尺寸驗算_L.json"),
    ("XL", "巨無霸", "飛絡力_F03J_XL.blend", "飛絡力F03J", "尺寸驗算_XL.json"),
]
FONT_TC = os.path.expanduser("~/Library/Fonts/_dl_huninn/jf-openhuninn-2.1.ttf")
FONT_FALLBACK = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"; sc.unit_settings.length_unit = "MILLIMETERS"
try:
    F_TC = bpy.data.fonts.load(FONT_TC)
except Exception:
    F_TC = bpy.data.fonts.load(FONT_FALLBACK)

specs = []
for size, name, blend, root, chk in LINEUP:
    with open(os.path.join(ROOT, "驗算", chk), encoding="utf-8") as f:
        rep = json.load(f)
    specs.append((rep["官方規格_mm"], rep["模型外框_mm"]))
total = sum(s[0]["W"] for s in specs) + GAP * (len(specs) - 1)
x = -total / 2
M_INK = bpy.data.materials.new("標示字")
M_INK.diffuse_color = (0.03, 0.03, 0.035, 1)
try:
    M_INK.use_nodes = True
    b = next(n for n in M_INK.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.03, 0.03, 0.035, 1); b.inputs["Roughness"].default_value = 0.8
except Exception as e:
    print("標示字材質用預設", e)
LABELS = bpy.data.collections.new("標示"); sc.collection.children.link(LABELS)


def label(body, size, loc):
    cu = bpy.data.curves.new("標示字", "FONT")
    cu.body = body; cu.size = size * MM; cu.extrude = 0.5 * MM; cu.font = F_TC
    cu.align_x = "CENTER"; cu.align_y = "BOTTOM"
    cu.materials.append(M_INK)
    o = bpy.data.objects.new("標示_" + body, cu); LABELS.objects.link(o)
    o.location = Vector(loc) * MM; o.rotation_euler = (math.pi / 2, 0, 0)
    return o


centers = []
for (size, name, blend, root, chk), (spec, dims) in zip(LINEUP, specs):
    path = os.path.join(HERE, blend)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        missing = [n for n in (root, "擺飾_獎品") if n not in src.collections]
        if missing:
            raise SystemExit("%s 裡找不到 %s" % (blend, missing))
        dst.collections = [root, "擺飾_獎品"]
        model = blend.replace("飛絡力_", "").replace(".blend", "").split("_")[0]
    cx = x + spec["W"] / 2
    centers.append(cx)
    for col in dst.collections:
        if col.name.startswith("擺飾"):
            col.name = "擺飾_獎品_" + size
        sc.collection.children.link(col)
        for o in col.all_objects:
            if o.parent is None:
                o.matrix_basis = Matrix.Translation((cx * MM, 0, 0)) @ o.matrix_basis
    label("%s %s（%s）" % (name, size, model), 100, (cx, 0, spec["H"] + 190))
    label("寬 %d × 深 %d × 高 %d mm" % (spec["W"], spec["D"], spec["H"]), 60, (cx, 0, spec["H"] + 75))
    print("排好", size, "中心 X", round(cx, 1), "官方", spec, "模型", dims)
    x += spec["W"] + GAP

# ---------------------------------------------------------------- 棚、燈、鏡頭
STUDIO = bpy.data.collections.new("攝影棚"); sc.collection.children.link(STUDIO)
me = bpy.data.meshes.new("地板")
me.from_pydata([Vector(p) * MM for p in ((-30000, -30000, 0), (30000, -30000, 0), (30000, 30000, 0), (-30000, 30000, 0))], [], [(0, 1, 2, 3)])
fm = bpy.data.materials.new("棚地板"); fm.diffuse_color = (0.78, 0.79, 0.8, 1)
try:
    fm.use_nodes = True
    b = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.78, 0.79, 0.8, 1); b.inputs["Roughness"].default_value = 0.55
except Exception as e:
    print("地板材質用預設", e)
me.materials.append(fm)
STUDIO.objects.link(bpy.data.objects.new("地板", me))
world = bpy.data.worlds.new("棚光"); sc.world = world
try:
    world.use_nodes = True
except Exception:
    pass
bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
if bg:
    bg.inputs[0].default_value = (0.86, 0.89, 0.93, 1); bg.inputs[1].default_value = 0.45


def light(name, loc, target, power, size):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = power; ld.size = size * MM
    o = bpy.data.objects.new(name, ld); STUDIO.objects.link(o)
    o.location = Vector(loc) * MM
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o


light("主燈", (4200, -5600, 5400), (0, 300, 1000), 820, 5200)
light("補燈", (-6200, -1600, 3600), (0, 300, 900), 340, 4200).visible_glossy = False
light("背光", (-1000, 5600, 4400), (0, 300, 1000), 270, 4200)


def cam(name, loc, target, lens=50):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.02; cd.clip_end = 300
    o = bpy.data.objects.new(name, cd); STUDIO.objects.link(o)
    o.location = Vector(loc) * MM
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


SHOTS = {  # 鏡頭名: (寬, 高)
    "全系列_01_並排斜角": (2000, 1250), "全系列_02_並排正面": (2000, 1250),
}
cam("全系列_01_並排斜角", (2350, -7200, 1650), (-60, 250, 1130), 50)
cam("全系列_02_並排正面", (0, -9000, 1150), (0, 0, 1150), 60)
sc.camera = bpy.data.objects["全系列_01_並排斜角"]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "全系列_二代.blend"), compress=True)

sc.render.engine = "CYCLES"
sc.view_settings.view_transform = "Standard"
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
for name, (w, h) in SHOTS.items():
    if only and name not in only:
        continue
    sc.camera = bpy.data.objects[name]
    sc.render.resolution_x = w; sc.render.resolution_y = h
    sc.render.filepath = os.path.join(OUT, name + ("" if pct == 100 else "_草稿") + ".png")
    bpy.ops.render.render(write_still=True)
    print("已出圖", sc.render.filepath)
