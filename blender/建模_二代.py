# -*- coding: utf-8 -*-
"""飛絡力「選物販賣機二代」全系列 Blender 重建模型：標準台 M（F17Q）、中型 L（F09W）、巨無霸 XL（F03J）
用法：blender -b --factory-startup --python 建模_二代.py -- M     （或 L、XL；不寫就是 M）
產出：飛絡力_F17Q.blend／飛絡力_F09W_L.blend／飛絡力_F03J_XL.blend、textures/*.png、../驗算/尺寸驗算*.json
單位：程式裡一律 mm，進 Blender 時乘 0.001 變公尺。
座標：X=寬（玩家的右手邊為 +X），Y=深（機台正面在 Y=0，往後為 +Y），Z=高（地面 0）。
"""
import bpy, bmesh, math, os, sys, json, random
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SIZE = (ARGV[0] if ARGV else "M").upper()
OUTDIR = os.path.abspath(ARGV[1]) if len(ARGV) > 1 else None     # 測試用：整份產出改放別的資料夾
BLEND_DIR = OUTDIR or HERE
CHECK_DIR = OUTDIR or os.path.join(ROOT, "驗算")
TEX = os.path.join(BLEND_DIR, "textures")
os.makedirs(TEX, exist_ok=True)
MM = 0.001
pi = math.pi

# ---------------------------------------------------------------- 機型與尺寸（mm）
# W、D、H 是官方外框（三個來源一致，見 README）。
# 其餘欄位都是從「三台並排的尺寸圖」量的照片推定，誤差約 ±10 mm；claw、prize、front、back 是看照片判斷的。
SIZES = {
    "M": dict(model="F17Q", name="標準台", W=802, D=870, H=1910, cast=100.0, mid=(913.0, 941.0), head=1665.0,
              bxc=15.0, gate=(60.0, 190.0, 187.0, 270.0), hole=(210.0, 250.0), svc=(68.0, 120.0),
              claw=1.0, prize=(22, 1.0), front="door", back="holo", sign=84.0, sign_side=64.0,
              tex_sign=(1400, 350), tex_sign_s=(1200, 350), tex_art=(1024, 1100), tex_art_s=(880, 1100), cam=1.0),
    "L": dict(model="F09W", name="中型", W=1000, D=1085, H=2010, cast=118.0, mid=(928.0, 960.0), head=1732.0,
              bxc=14.0, gate=(80.0, 248.0, 250.0, 342.0), hole=(290.0, 320.0), svc=(176.0, 120.0),
              claw=1.6, prize=(30, 1.25), front="door", back="holo", sign=110.0, sign_side=96.0,
              tex_sign=(1400, 324), tex_sign_s=(1200, 308), tex_art=(1200, 1008), tex_art_s=(1100, 1030), cam=1.12),
    "XL": dict(model="F03J", name="巨無霸", W=1140, D=1150, H=2110, cast=118.0, mid=(935.0, 985.0), head=1811.0,
               bxc=-27.0, gate=(80.0, 248.0, 250.0, 342.0), hole=(330.0, 360.0), svc=(181.0, 160.0),
               claw=2.0, hang=55.0, prize=(34, 1.45), front="slide", back="glass", sign=128.0, sign_side=104.0,
               tex_sign=(1400, 308), tex_sign_s=(1200, 314), tex_art=(1360, 1000), tex_art_s=(1140, 1000), cam=1.22),
}
if SIZE not in SIZES:
    raise SystemExit("機型只能是 M、L、XL，收到：" + SIZE)
P = SIZES[SIZE]
SUF = "" if SIZE == "M" else "_" + SIZE     # M 的檔名維持原樣（網頁遊戲在用）
SEED0 = {"M": 0, "L": 100, "XL": 200}[SIZE]  # 彩繪和獎品的亂數種子，三台不撞圖
SPEC = dict(W=P["W"], D=P["D"], H=P["H"])    # 官方規格
W = float(P["W"])
H = float(P["H"])
BOX_OUT = 180.0       # 推定：控制箱含投幣器凸出量（三種尺寸的控制箱在照片上一樣大，當成同一個零件）
D_BODY = P["D"] - BOX_OUT    # 推定：機身深（總深扣掉控制箱凸出）
CAST_H = P["cast"]    # 照片量：腳輪高
HW = W / 2
POST = 40.0           # 角柱寬
Z0 = CAST_H           # 機身底
Z_BASE = Z0 + 38.0    # 下框上緣
Z_MID0, Z_MID1 = P["mid"]    # 中橫樑
Z_HEAD = P["head"]    # 看板箱下緣
Z_FLOOR = Z_MID1 + 44.0      # 檯面板上緣
PLUSH = 12.0          # 絨布厚
FX = HW - 27          # 檯面半寬
HOLE_W, HOLE_D = P["hole"]   # 洞口寬、深
XC, YC = -FX + HOLE_W / 2, 32.0 + HOLE_D / 2     # 爪子待機位置（洞口正上方）
CS = P["claw"]        # 爪子放大倍率（推定：大台用大爪）
BDZ = Z_MID0 - 913.0  # 控制箱跟著中橫樑升高的量
FONT_TC = os.path.expanduser("~/Library/Fonts/_dl_huninn/jf-openhuninn-2.1.ttf")
FONT_FALLBACK = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"

# ---------------------------------------------------------------- 場景
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "MILLIMETERS"


def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c


ROOTC = coll("飛絡力" + P["model"])
NAMES = ["01_機殼", "02_看板", "03_前門", "04_側窗與背板", "05_下櫃面板", "06_控制箱",
         "07_出貨口", "08_維修門", "09_內部檯面", "10_天車與爪子", "11_腳輪", "12_燈條", "13_銘牌"]
C = {n: coll(n, ROOTC) for n in NAMES}
DECO = coll("擺飾_獎品")
STUDIO = coll("攝影棚")


# ---------------------------------------------------------------- 顏色與材質
def srgb(hexstr):
    hexstr = hexstr.lstrip("#")
    v = [int(hexstr[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in v)


def principled(m):
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(b.outputs[0], out.inputs["Surface"])
    return b


def mat(name, color, rough=0.5, metal=0.0, emis=None, emis_s=0.0, sheen=0.0, coat=0.0, bump=0.0, bump_scale=600.0):
    m = bpy.data.materials.new(name)
    b = principled(m)

    def S(k, v):
        if k in b.inputs:
            b.inputs[k].default_value = v
    S("Base Color", (*color, 1)); S("Roughness", rough); S("Metallic", metal)
    S("Sheen Weight", sheen); S("Coat Weight", coat)
    if emis is not None:
        S("Emission Color", (*emis, 1)); S("Emission Strength", emis_s)
    if bump > 0:
        nt = m.node_tree
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = bump_scale
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        nt.links.new(nz.outputs[0], bp.inputs["Height"])
        nt.links.new(bp.outputs[0], b.inputs["Normal"])
    m.diffuse_color = (*color, 1)
    return m


def mat_img(name, img, rough=0.4, metal=0.0, emis_s=0.0):
    m = mat(name, (1, 1, 1), rough, metal)
    nt = m.node_tree; b = principled(m)
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if emis_s > 0:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emis_s
    return m


def mat_glass(name, tint=(0.94, 0.98, 0.96), base_refl=0.035):
    """薄玻璃：透明 + 邊角反光，不做折射（省運算）。"""
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (*tint, 1)
    try:
        gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    except Exception:
        gl = nt.nodes.new("ShaderNodeBsdfAnisotropic")
    gl.inputs["Roughness"].default_value = 0.02
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 4.0
    ma = nt.nodes.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"
    ma.inputs[1].default_value = 0.6; ma.inputs[2].default_value = base_refl
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], pw.inputs[0]); nt.links.new(pw.outputs[0], ma.inputs[0])
    nt.links.new(ma.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    m.diffuse_color = (*tint, 0.18)
    return m


M_YEL = mat("黃色烤漆", srgb("#FFC400"), rough=0.32, coat=0.3)
M_YEL_IN = mat("黃色內壁", srgb("#F2B800"), rough=0.6)
M_WHITE = mat("白色壓克力", srgb("#F4F4F0"), rough=0.4)
M_CHROME = mat("鍍鉻", (0.82, 0.82, 0.84), rough=0.12, metal=1.0)
M_STEEL = mat("鍍鋅鐵件", (0.55, 0.56, 0.58), rough=0.38, metal=1.0)
M_ALU = mat("鋁軌", (0.74, 0.75, 0.77), rough=0.3, metal=1.0)
M_BLACK = mat("黑色塑膠", (0.015, 0.015, 0.017), rough=0.45)
M_RUBBER = mat("黑色橡膠輪", (0.02, 0.02, 0.022), rough=0.8)
M_SMOKE = mat("出貨口茶色蓋板", (0.03, 0.018, 0.012), rough=0.06, coat=0.6)
M_DARK = mat("出貨槽深灰", (0.05, 0.05, 0.055), rough=0.7)
M_PLUSH = mat("粉紅絨布", srgb("#FF8FC0"), rough=1.0, sheen=1.0, bump=0.8, bump_scale=900)
M_WOOD = mat("木板底面", srgb("#C9A26B"), rough=0.7)
M_ORANGE = mat("天車橘色", srgb("#F28A1A"), rough=0.4)
M_BRASS = mat("線圈標籤黃銅", (0.85, 0.62, 0.2), rough=0.3, metal=1.0)
M_STRING = mat("吊繩", (0.9, 0.9, 0.88), rough=0.8)
M_RED_TXT = mat("看板紅字", srgb("#E0101C"), rough=0.35)
M_DKRED = mat("看板深紅邊", srgb("#6E0A10"), rough=0.4)
M_WHT_TXT = mat("看板白邊", srgb("#FFFFFF"), rough=0.4)
M_BLUE_TXT = mat("廠牌藍字", srgb("#143C9C"), rough=0.4)
M_YEL_TXT = mat("出貨口黃字", srgb("#FFD21E"), rough=0.4, emis=srgb("#FFD21E"), emis_s=0.3)
M_BTN = mat("綠色按鈕", srgb("#27D43C"), rough=0.2, emis=srgb("#27D43C"), emis_s=0.6, coat=0.5)
M_BALL = mat("搖桿球頭", srgb("#FFD84A"), rough=0.08, coat=1.0)
M_SEG = mat("顯示器紅字", srgb("#FF1A10"), rough=0.4, emis=srgb("#FF1A10"), emis_s=4.0)
M_LABEL = mat("投幣器貼紙", srgb("#F2C230"), rough=0.5)
M_PLATE = mat("銘牌鋁板", (0.8, 0.8, 0.8), rough=0.35, metal=1.0)
M_INK = mat("銘牌黑字", (0.01, 0.01, 0.01), rough=0.6)
M_LEDBAR = mat("內部白光燈條", (1, 1, 1), rough=0.5, emis=(1.0, 0.95, 0.86), emis_s=3.0)
M_GLASS = mat_glass("玻璃")
M_ACRYL = mat_glass("透明壓克力", tint=(0.97, 0.99, 1.0), base_refl=0.07)
LED_COLS = [srgb("#FF3030"), srgb("#30E060"), srgb("#3A7CFF"), srgb("#FFE040")]
M_LEDS = [mat("LED_%d" % i, c, rough=0.3, emis=c, emis_s=3.0) for i, c in enumerate(LED_COLS)]
M_LEDSTRIP = mat("LED燈條底座", srgb("#F8F8F4"), rough=0.35)


# ---------------------------------------------------------------- 貼圖（numpy 自己畫，原創圖案）
def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    a = np.asarray(a, np.float32); b = np.asarray(b, np.float32)
    return a * (1 - t[..., None]) + b * t[..., None]


def hexf(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


YEL, LYEL, ORA, RED = hexf("#FFD21E"), hexf("#FFF27A"), hexf("#FF8A12"), hexf("#E3261B")
PAL = [hexf(c) for c in ("#3FA0F0", "#FF6FAE", "#63CC45", "#FFFFFF", "#A070F0", "#32C8C8", "#F04848")]


def grid(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return xx, yy


def bubble(col, xx, yy, cx, cy, r, c):
    d = np.hypot(xx - cx, yy - cy)
    sh = (1 - sstep(r * 0.85, r * 1.3, np.hypot(xx - (cx + 0.14 * r), yy - (cy - 0.14 * r)))) * 0.28
    col *= (1 - sh[..., None])
    m = 1 - sstep(r - 1.5, r + 1.5, d)
    t = np.clip(d / r, 0, 1)
    base = c[None, None, :] * (1.08 - 0.5 * t ** 2.2)[..., None]
    hl = (1 - sstep(0.0, 0.45 * r, np.hypot(xx - (cx - 0.36 * r), yy - (cy + 0.38 * r)))) * 0.8
    base = base * (1 - hl[..., None]) + hl[..., None]
    col[:] = col * (1 - m[..., None]) + base * m[..., None]


def sparkle(col, xx, yy, cx, cy, s):
    dx = np.abs(xx - cx) / s; dy = np.abs(yy - cy) / s
    m = 1 - sstep(0.85, 1.0, np.sqrt(dx) + np.sqrt(dy))
    col[:] = col * (1 - m[..., None]) + m[..., None]


def art_panel(w, h, seed, center=(0.5, 0.52), n_bub=9, keepout=None):
    rng = random.Random(seed)
    xx, yy = grid(w, h)
    cx, cy = center[0] * w, center[1] * h
    d = np.hypot(xx - cx, yy - cy) / w
    ang = np.arctan2(yy - cy, xx - cx)
    col = lerp(YEL, ORA, sstep(0.10, 0.50, d))
    col = lerp(col, RED, sstep(0.50, 0.95, d))
    spiral = 0.5 + 0.5 * np.cos(d * 2 * np.pi * 6.5 - ang)
    col = lerp(col, LYEL, sstep(0.55, 0.95, spiral) * (1 - sstep(0.42, 0.72, d)) * 0.65)
    rays = 0.5 + 0.5 * np.cos(ang * 16)
    col = lerp(col, ORA, sstep(0.75, 1.0, rays) * sstep(0.4, 0.9, d) * 0.3)
    placed = []
    tries = 0
    while len(placed) < n_bub and tries < 400:
        tries += 1
        r = rng.uniform(0.05, 0.13) * w
        bx = rng.uniform(r * 0.6, w - r * 0.6); by = rng.uniform(r * 0.6, h - r * 0.6)
        if any(math.hypot(bx - px, by - py) < (r + pr) * 1.05 for px, py, pr in placed):
            continue
        if keepout and keepout(bx / w, by / h):
            continue
        placed.append((bx, by, r))
        bubble(col, xx, yy, bx, by, r, PAL[rng.randrange(len(PAL))])
    for _ in range(10):
        sparkle(col, xx, yy, rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0.012, 0.03) * w)
    return col


def art_marquee(w, h, seed):
    rng = random.Random(seed)
    xx, yy = grid(w, h)
    u = xx / w; v = yy / h
    col = lerp(ORA, YEL, sstep(0.0, 0.5, 1 - np.abs(v - 0.5) * 2) * 0.9)
    col = lerp(col, RED, sstep(0.75, 1.0, np.abs(u - 0.5) * 2) * 0.6)
    rays = 0.5 + 0.5 * np.cos(np.arctan2(yy - h * 0.5, xx - w * 0.5) * 22)
    col = lerp(col, LYEL, sstep(0.7, 1.0, rays) * 0.25)
    for _ in range(14):
        side = rng.choice((0, 1))
        bx = (rng.uniform(0.01, 0.09) if side == 0 else rng.uniform(0.91, 0.99)) * w
        bubble(col, xx, yy, bx, rng.uniform(0.1, 0.9) * h, rng.uniform(0.07, 0.2) * h, PAL[rng.randrange(len(PAL))])
    for _ in range(8):
        sparkle(col, xx, yy, rng.uniform(0.1, 0.9) * w, rng.choice((rng.uniform(0.03, 0.14), rng.uniform(0.86, 0.97))) * h, 0.06 * h)
    return col


def art_holo(n=512, cells=8):
    xx, yy = grid(n, n)
    u = xx / n * cells; v = yy / n * cells
    a = u + v; b = u - v
    ia = np.floor(a); ib = np.floor(b); fa = a - ia; fb = b - ib
    hue = (((ia * 3 + ib * 5) % 8) / 8.0 + 0.18 * fa + 0.1 * fb)
    col = np.stack([0.83 + 0.15 * np.cos(2 * np.pi * (hue + k / 3.0)) for k in range(3)], -1).astype(np.float32)
    facet = 0.78 + 0.22 * (np.abs(fa - 0.5) + np.abs(fb - 0.5))
    edge = np.minimum(np.minimum(fa, 1 - fa), np.minimum(fb, 1 - fb))
    col = col * facet[..., None] * (0.82 + 0.18 * sstep(0.0, 0.08, edge))[..., None]
    return col


def art_boxtop(w, h):
    xx, yy = grid(w, h)
    d = np.hypot(xx - w * 0.5, (yy - h * 0.5) * 1.15) / w
    col = lerp(YEL, ORA, sstep(0.05, 0.55, d))
    ring = 0.5 + 0.5 * np.cos(d * 2 * np.pi * 11)
    col = lerp(col, RED, sstep(0.7, 1.0, ring) * 0.45)
    col = lerp(col, RED, sstep(0.52, 0.75, d) * 0.7)
    return col


def save_img(name, arr):
    h, w, _ = arr.shape
    img = bpy.data.images.new(name, w, h, alpha=False)
    rgba = np.ones((h, w, 4), np.float32); rgba[..., :3] = np.clip(arr, 0, 1)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = os.path.join(TEX, name + ".png"); img.file_format = "PNG"; img.save()
    return img


if SIZE == "M":
    KEEP = (0.3, 0.75, 0.38, 0.95)      # 控制箱蓋住的範圍不放泡泡
else:
    _pw, _ph = W - 2 * POST, Z_MID0 - Z_BASE
    KEEP = ((P["bxc"] - 185 + HW - POST) / _pw, (P["bxc"] + 185 + HW - POST) / _pw, (464 + BDZ - Z_BASE) / _ph - 0.04, 0.97)
TA, TAS, TS, TSS = P["tex_art"], P["tex_art_s"], P["tex_sign"], P["tex_sign_s"]
IMG_FRONT = save_img("下櫃正面彩繪" + SUF, art_panel(TA[0], TA[1], 11 + SEED0, n_bub=9 if SIZE == "M" else 12,
                                               keepout=lambda u, v: KEEP[0] < u < KEEP[1] and KEEP[2] < v < KEEP[3]))
IMG_SIDE_L = save_img("下櫃左側彩繪" + SUF, art_panel(TAS[0], TAS[1], 23 + SEED0, n_bub=10))
IMG_SIDE_R = save_img("下櫃右側彩繪" + SUF, art_panel(TAS[0], TAS[1], 37 + SEED0, n_bub=10))
ARR_MARQ = art_marquee(TS[0], TS[1], 5 + SEED0)        # 看板字的白邊、深紅邊在「02 看板」那段畫上去
ARR_MARQ_S = art_marquee(TSS[0], TSS[1], 8 + SEED0)
IMG_MARQ = save_img("看板底圖_正面" + SUF, ARR_MARQ)
IMG_MARQ_S = save_img("看板底圖_側面" + SUF, ARR_MARQ_S)
IMG_HOLO = save_img("背板雷射鑽石紋" + SUF, art_holo())
IMG_BOXTOP = save_img("控制箱面板彩繪" + SUF, art_boxtop(700, 400))
M_ART_F = mat_img("下櫃正面彩繪", IMG_FRONT, rough=0.3)
M_ART_L = mat_img("下櫃左側彩繪", IMG_SIDE_L, rough=0.3)
M_ART_R = mat_img("下櫃右側彩繪", IMG_SIDE_R, rough=0.3)
M_MARQ = mat_img("看板底圖_正面", IMG_MARQ, rough=0.25, emis_s=0.3)
M_MARQ_S = mat_img("看板底圖_側面", IMG_MARQ_S, rough=0.25, emis_s=0.3)
M_HOLO = mat_img("背板雷射鑽石紋", IMG_HOLO, rough=0.16, metal=0.85)
M_BOXTOP = mat_img("控制箱面板彩繪", IMG_BOXTOP, rough=0.3)


# ---------------------------------------------------------------- 幾何小工具
def shade(me, angle=40):
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    try:
        me.set_sharp_from_angle(angle=math.radians(angle))
    except Exception:
        pass
    me.update()


def new_obj(name, me, c, m=None):
    o = bpy.data.objects.new(name, me)
    c.objects.link(o)
    if m is not None:
        me.materials.append(m)
    return o


def box(name, x0, x1, y0, y1, z0, z1, m, c, bevel=0.0):
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx * MM, sy * MM, sz * MM), verts=bm.verts)
    bevel = min(bevel, 0.45 * min(sx, sy, sz))
    if bevel > 0.05:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel * MM, segments=2, profile=0.5, affect="EDGES")
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if bevel > 0.05:
        shade(me, 35)
    o = new_obj(name, me, c, m)
    o.location = ((x0 + x1) / 2 * MM, (y0 + y1) / 2 * MM, (z0 + z1) / 2 * MM)
    return o


def cyl(name, r, h, loc, m, c, axis="Z", seg=32, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r * MM,
                          radius2=(r if r2 is None else r2) * MM, depth=h * MM)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); shade(me)
    o = new_obj(name, me, c, m)
    o.location = Vector(loc) * MM
    if axis == "X":
        o.rotation_euler = (0, pi / 2, 0)
    elif axis == "Y":
        o.rotation_euler = (pi / 2, 0, 0)
    return o


def sphere(name, r, loc, m, c, scale=(1, 1, 1), seg=32):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r * MM)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); shade(me, 80)
    o = new_obj(name, me, c, m)
    o.location = Vector(loc) * MM; o.scale = scale
    return o


def quad(name, pts, m, c, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    """四點順序：從觀看者看是 左下、右下、右上、左上。"""
    me = bpy.data.meshes.new(name)
    me.from_pydata([Vector(p) * MM for p in pts], [], [(0, 1, 2, 3)])
    me.update()
    uvl = me.uv_layers.new(name="UV")
    for l in me.loops:
        uvl.data[l.index].uv = uv[l.vertex_index]
    return new_obj(name, me, c, m)


def curve(name, pts, radius, m, c, kind="NURBS", res=4):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = radius * MM; cu.bevel_resolution = res; cu.use_fill_caps = True
    sp = cu.splines.new(kind)
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q[0] * MM, q[1] * MM, q[2] * MM, 1)
    if kind == "NURBS":
        sp.use_endpoint_u = True; sp.order_u = 3; sp.resolution_u = 8
    cu.materials.append(m)
    o = bpy.data.objects.new(name, cu); c.objects.link(o)
    return o


_fonts = {}


def font(path):
    if path not in _fonts:
        try:
            _fonts[path] = bpy.data.fonts.load(path)
        except Exception:
            _fonts[path] = None
    return _fonts[path]


F_TC = font(FONT_TC) or font(FONT_FALLBACK)
F_BOLD = font("/System/Library/Fonts/Supplemental/Arial Bold.ttf")
F_ROUND = font("/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf")
ROT_FRONT = (pi / 2, 0, 0)          # 字面朝 -Y（正面）
ROT_LEFT = (pi / 2, 0, -pi / 2)     # 字面朝 -X
ROT_RIGHT = (pi / 2, 0, pi / 2)     # 字面朝 +X
ROT_BACK = (pi / 2, 0, pi)          # 字面朝 +Y


def text(name, body, size, loc, rot, m, c, fnt=None, extrude=0.5, offset=0.0, spacing=1.0, shear=0.0):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body; cu.size = size * MM; cu.extrude = extrude * MM; cu.offset = offset * MM
    cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.space_character = spacing; cu.shear = shear
    if fnt is not None:
        cu.font = fnt
    cu.materials.append(m)
    o = bpy.data.objects.new(name, cu); c.objects.link(o)
    o.location = Vector(loc) * MM; o.rotation_euler = rot
    return o


def xform(objs, M):
    """把用局部 mm 座標建好的物件整組搬到定位。"""
    for o in objs:
        o.matrix_basis = M @ o.matrix_basis


def T(x, y, z):
    return Matrix.Translation((x * MM, y * MM, z * MM))


# ================================================================ 01 機殼
c = C["01_機殼"]
for sx in (-1, 1):
    for (y0, y1) in ((0, POST), (D_BODY - POST, D_BODY)):
        box("角柱", sx * (HW - POST), sx * HW, y0, y1, Z0, H - 18, M_YEL, c, bevel=2.5)
for (za, zb, nm) in ((Z0, Z_BASE, "下框"), (Z_MID0, Z_MID1, "中橫樑")):
    box(nm + "_前", -HW + POST, HW - POST, 0, POST, za, zb, M_YEL, c, bevel=1.5)
    box(nm + "_後", -HW + POST, HW - POST, D_BODY - POST, D_BODY, za, zb, M_YEL, c, bevel=1.5)
    for sx in (-1, 1):
        box(nm + "_側", sx * (HW - POST), sx * HW, POST, D_BODY - POST, za, zb, M_YEL, c, bevel=1.5)
# 看板箱（機頂，裡面藏天車）
box("看板箱_前", -HW + POST, HW - POST, 4, 30, Z_HEAD, H - 18, M_YEL, c, bevel=1.5)
box("看板箱_後", -HW + POST, HW - POST, D_BODY - 30, D_BODY - 4, Z_HEAD, H - 18, M_YEL, c, bevel=1.5)
for sx in (-1, 1):
    box("看板箱_側", sx * (HW - 30), sx * (HW - 4), POST, D_BODY - POST, Z_HEAD, H - 18, M_YEL, c, bevel=1.5)
box("頂板", -HW, HW, 0, D_BODY, H - 18, H, M_YEL, c, bevel=2.5)
box("底板", -HW + POST, HW - POST, POST, D_BODY - POST, Z0, Z0 + 18, M_YEL_IN, c)
box("頂板內側白板", -HW + 30, HW - 30, 30, D_BODY - 30, H - 20, H - 18, M_WHITE, c)

# ================================================================ 02 看板
c = C["02_看板"]
ZS0, ZS1 = Z_HEAD + 37.0, H - 35.0
ZT = (ZS0 + ZS1) / 2 + 4
SIGN = "選物販賣機II代"
YS0, YS1 = 50.0, D_BODY - 50.0
SGW = HW - 54.0                               # 正面看板半寬
SIGN_F, SIGN_S = P["sign"], P["sign_side"]    # 看板字大小（正面、側面）
kf, ks = SIGN_F / 84.0, SIGN_S / 64.0


def text_mask(body, size, w_mm, px_w, px_h, dz_mm, fnt):
    """把字（不外擴）正對著拍成遮罩：回傳 (px_h, px_w) 的 0–1 陣列，第 0 列是下緣。"""
    import tempfile
    tmp = bpy.data.collections.new("_遮罩"); scene.collection.children.link(tmp)
    cu = bpy.data.curves.new("_遮罩字", "FONT")
    cu.body = body; cu.size = size * MM; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    if fnt is not None:
        cu.font = fnt
    o = bpy.data.objects.new("_遮罩字", cu); tmp.objects.link(o)
    o.location = (0, 0, dz_mm * MM); o.rotation_euler = ROT_FRONT
    cd = bpy.data.cameras.new("_遮罩相機"); cd.type = "ORTHO"; cd.ortho_scale = w_mm * MM
    cd.clip_start = 0.01; cd.clip_end = 10
    co = bpy.data.objects.new("_遮罩相機", cd); tmp.objects.link(co)
    co.location = (0, -1, 0); co.rotation_euler = (pi / 2, 0, 0)
    hidden = [ob for ob in bpy.data.objects if ob not in (o, co) and not ob.hide_render]
    for ob in hidden:
        ob.hide_render = True
    r = scene.render
    keep = (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent, r.filepath, scene.camera)
    path = os.path.join(tempfile.gettempdir(), "_f17q_字遮罩_%s_%d.png" % (SIZE, os.getpid()))
    r.engine = "BLENDER_WORKBENCH"; r.resolution_x = px_w; r.resolution_y = px_h; r.resolution_percentage = 100
    r.film_transparent = True; r.filepath = path
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
    scene.display.render_aa = "16"; scene.camera = co
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    a = np.empty(px_w * px_h * 4, np.float32); img.pixels.foreach_get(a)
    mask = a.reshape(px_h, px_w, 4)[..., 3].copy()
    bpy.data.images.remove(img)
    (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent, r.filepath, scene.camera) = keep
    for ob in hidden:
        ob.hide_render = False
    bpy.data.objects.remove(o); bpy.data.objects.remove(co)
    bpy.data.curves.remove(cu); bpy.data.cameras.remove(cd); bpy.data.collections.remove(tmp)
    try:
        os.remove(path)
    except OSError:
        pass
    return mask


def dilate(m, r):
    """灰階膨脹（半徑 r 像素的圓）：把字的遮罩往外長一圈，當描邊。"""
    R = int(math.ceil(r)); h, w = m.shape
    pad = np.pad(m, R); out = m.copy()
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            if (dx or dy) and dx * dx + dy * dy <= r * r:
                np.maximum(out, pad[R + dy:R + dy + h, R + dx:R + dx + w], out=out)
    return out


def paint_sign(img, arr, size, w_mm, edges):
    """看板字的描邊畫進底圖：edges＝(深紅邊, 白邊, 紅字外擴) 的 mm。
    原本用文字物件的外擴來做描邊，「機」字會冒出一根尖刺（字型輪廓的問題），所以改成畫在底圖上。"""
    h, w, _ = arr.shape
    m = text_mask(SIGN, size, w_mm, w, h, ZT - (ZS0 + ZS1) / 2, F_TC)
    k = w / w_mm
    for e, colr in zip(edges, (hexf("#6E0A10"), hexf("#FFFFFF"), hexf("#E0101C"))):
        arr[:] = lerp(arr, colr, dilate(m, e * k))
    rgba = np.ones((h, w, 4), np.float32); rgba[..., :3] = np.clip(arr, 0, 1)
    img.pixels.foreach_set(rgba.ravel()); img.save()


paint_sign(IMG_MARQ, ARR_MARQ, SIGN_F, 2 * SGW, (7.5 * kf, 5.0 * kf, 1.2 * kf))
paint_sign(IMG_MARQ_S, ARR_MARQ_S, SIGN_S, YS1 - YS0, (6.2 * ks, 4.0 * ks, 1.0 * ks))
box("看板燈箱_正面", -SGW, SGW, 1, 4, ZS0, ZS1, M_WHITE, c)
quad("看板底圖_正面", [(-SGW, 0.7, ZS0), (SGW, 0.7, ZS0), (SGW, 0.7, ZS1), (-SGW, 0.7, ZS1)], M_MARQ, c)
text("看板字_紅", SIGN, SIGN_F, (0, 0.3, ZT), ROT_FRONT, M_RED_TXT, c, F_TC, extrude=0.3)
text("廠牌字_正面", "FEILOLI", 15 * kf, (SGW - 47 * kf, 0.2, ZS0 + 13 * kf), ROT_FRONT, M_BLUE_TXT, c, F_BOLD, extrude=0.2, shear=0.3)
for sx, rot, nm in ((-1, ROT_LEFT, "左"), (1, ROT_RIGHT, "右")):
    xo = sx * (HW - 1.8)
    box("看板燈箱_" + nm, sx * (HW - 4), xo, YS0, YS1, ZS0, ZS1, M_WHITE, c)
    xi = sx * (HW - 1.5)
    if sx < 0:
        pts = [(xi, YS1, ZS0), (xi, YS0, ZS0), (xi, YS0, ZS1), (xi, YS1, ZS1)]
    else:
        pts = [(xi, YS0, ZS0), (xi, YS1, ZS0), (xi, YS1, ZS1), (xi, YS0, ZS1)]
    quad("看板底圖_" + nm, pts, M_MARQ_S, c)
    ym = D_BODY / 2
    text("看板字_紅_" + nm, SIGN, SIGN_S, (sx * (HW - 1.0), ym, ZT), rot, M_RED_TXT, c, F_TC, extrude=0.3)

# ================================================================ 03 前門
c = C["03_前門"]
DX = HW - POST - 3          # 門半寬（M：358）
DZ0, DZ1 = Z_MID1 + 3, Z_HEAD - 3
ZL = (DZ0 + DZ1) / 2        # 門鎖高度
BAR = 40.0
if P["front"] == "door":
    # 標準台、中型：整片玻璃門，可開，鉸鍊在玩家右手邊
    door = []
    door.append(box("前門框_左", -DX, -DX + BAR, 0, 30, DZ0, DZ1, M_YEL, c, bevel=2))
    door.append(box("前門框_右", DX - BAR, DX, 0, 30, DZ0, DZ1, M_YEL, c, bevel=2))
    door.append(box("前門框_下", -DX + BAR, DX - BAR, 0, 30, DZ0, DZ0 + BAR, M_YEL, c, bevel=2))
    door.append(box("前門框_上", -DX + BAR, DX - BAR, 0, 30, DZ1 - BAR, DZ1, M_YEL, c, bevel=2))
    door.append(box("前門玻璃", -DX + BAR - 6, DX - BAR + 6, 12, 17, DZ0 + BAR - 6, DZ1 - BAR + 6, M_GLASS, c))
    door.append(cyl("前門鎖", 9.5, 5, (-DX + 20, -2.5, ZL), M_CHROME, c, axis="Y"))
    door.append(box("前門鎖孔", -DX + 19, -DX + 21, -5.4, -5, ZL - 5, ZL + 5, M_BLACK, c))
    for zz in (DZ0 + 126, DZ1 - 122):
        door.append(cyl("前門鉸鍊", 5, 70, (DX + 1.5, -3, zz), M_CHROME, c, seg=16))
    hinge = bpy.data.objects.new("前門鉸鍊軸_轉這個開門", None)
    hinge.empty_display_type = "SINGLE_ARROW"; hinge.empty_display_size = 0.3
    c.objects.link(hinge)
    hinge.location = (DX * MM, 0, DZ0 * MM)
    for o in door:
        o.parent = hinge
        o.matrix_parent_inverse = Matrix.Translation(hinge.location).inverted()
else:
    # 巨無霸：照片上正面沒有門框，推定是左右兩片玻璃拉門（外片往玩家左手邊拉開）
    GXW = HW - POST
    OV = 30.0               # 兩片玻璃在中間重疊的半寬
    box("拉門上軌", -GXW, GXW, 2, 32, DZ1 - 30, DZ1, M_YEL, c, bevel=1.5)
    box("拉門下軌", -GXW, GXW, 2, 32, DZ0, DZ0 + 30, M_YEL, c, bevel=1.5)
    box("拉門玻璃_左（內片，固定）", -GXW, OV, 20, 25, DZ0 + 24, DZ1 - 24, M_GLASS, c)
    slide = []
    slide.append(box("拉門玻璃_右（外片）", -OV, GXW, 8, 13, DZ0 + 24, DZ1 - 24, M_GLASS, c))
    slide.append(box("拉門邊條", -OV - 20, -OV + 20, 3, 17, DZ0 + 30, DZ1 - 30, M_YEL, c, bevel=2))
    slide.append(cyl("拉門鎖", 15, 12, (-OV, -3, ZL), M_BLACK, c, axis="Y"))
    slide.append(cyl("拉門鎖心", 6, 2, (-OV, -9.5, ZL), M_CHROME, c, axis="Y", seg=16))
    rail = bpy.data.objects.new("前門拉門_沿X移動開門", None)
    rail.empty_display_type = "SINGLE_ARROW"; rail.empty_display_size = 0.3
    rail.rotation_euler = (0, -pi / 2, 0)
    c.objects.link(rail)
    rail.location = (GXW * MM, 0, DZ0 * MM)
    bpy.context.view_layer.update()
    for o in slide:
        o.parent = rail
        o.matrix_parent_inverse = rail.matrix_world.inverted()

# ================================================================ 04 側窗與背板
c = C["04_側窗與背板"]
for sx, nm in ((-1, "左"), (1, "右")):
    box("側窗玻璃_" + nm, sx * (HW - 13), sx * (HW - 8), POST, D_BODY - POST, Z_FLOOR, Z_HEAD - 35, M_GLASS, c)
    box("側窗下飾條_" + nm, sx * (HW - 26), sx * HW, POST, D_BODY - POST, Z_MID1, Z_FLOOR, M_YEL, c, bevel=1.5)
    box("側窗上飾條_" + nm, sx * (HW - 26), sx * HW, POST, D_BODY - POST, Z_HEAD - 35, Z_HEAD, M_YEL, c, bevel=1.5)
    for (ya, yb) in ((POST, POST + 22), (D_BODY - POST - 22, D_BODY - POST)):
        box("側窗直飾條_" + nm, sx * (HW - 26), sx * HW, ya, yb, Z_FLOOR, Z_HEAD - 35, M_YEL, c, bevel=1.5)
if P["back"] == "holo":
    box("上背板", -HW + POST, HW - POST, D_BODY - 22, D_BODY - 4, Z_MID1, Z_HEAD, M_YEL, c)
    YB = D_BODY - 22.6
    quad("背板雷射鑽石紋", [(-HW + POST, YB, Z_MID1), (HW - POST, YB, Z_MID1), (HW - POST, YB, Z_HEAD), (-HW + POST, YB, Z_HEAD)],
         M_HOLO, c, uv=((0, 0), (4, 0), (4, 4), (0, 4)))
else:
    # 巨無霸：照片上看得穿到機台後面，推定背面也是玻璃
    box("後窗玻璃", -HW + POST, HW - POST, D_BODY - 13, D_BODY - 8, Z_FLOOR, Z_HEAD - 35, M_GLASS, c)
    box("後窗下飾條", -HW + POST, HW - POST, D_BODY - 26, D_BODY, Z_MID1, Z_FLOOR, M_YEL, c, bevel=1.5)
    box("後窗上飾條", -HW + POST, HW - POST, D_BODY - 26, D_BODY, Z_HEAD - 35, Z_HEAD, M_YEL, c, bevel=1.5)
    for (xa, xb) in ((-HW + POST, -HW + POST + 22), (HW - POST - 22, HW - POST)):
        box("後窗直飾條", xa, xb, D_BODY - 26, D_BODY, Z_FLOOR, Z_HEAD - 35, M_YEL, c, bevel=1.5)

# ================================================================ 05 下櫃面板
c = C["05_下櫃面板"]
box("下櫃前板", -HW + POST, HW - POST, 4, 22, Z_BASE, Z_MID0, M_YEL_IN, c)
quad("下櫃正面彩繪", [(-HW + POST, 3.5, Z_BASE), (HW - POST, 3.5, Z_BASE), (HW - POST, 3.5, Z_MID0), (-HW + POST, 3.5, Z_MID0)], M_ART_F, c)
for sx, nm, mm_ in ((-1, "左", M_ART_L), (1, "右", M_ART_R)):
    box("下櫃側板_" + nm, sx * (HW - 22), sx * (HW - 4), POST, D_BODY - POST, Z_BASE, Z_MID0, M_YEL_IN, c)
    xi = sx * (HW - 3.5)
    ya, yb = POST, D_BODY - POST
    if sx < 0:
        pts = [(xi, yb, Z_BASE), (xi, ya, Z_BASE), (xi, ya, Z_MID0), (xi, yb, Z_MID0)]
    else:
        pts = [(xi, ya, Z_BASE), (xi, yb, Z_BASE), (xi, yb, Z_MID0), (xi, ya, Z_MID0)]
    quad("下櫃側面彩繪_" + nm, pts, mm_, c)
box("下櫃後板", -HW + POST, HW - POST, D_BODY - 22, D_BODY - 4, Z_BASE, Z_MID0, M_YEL, c)
for i in range(9):
    zz = Z0 + 160 + i * 22
    box("後板散熱孔", -110, 110, D_BODY - 4.5, D_BODY - 3.5, zz, zz + 9, M_BLACK, c)
PCX, PCZ = -(HW - 151), Z0 + 100           # 電源線出口
cyl("電源線出口", 11, 8, (PCX, D_BODY - 4, PCZ), M_BLACK, c, axis="Y")
curve("電源線", [(PCX, D_BODY, PCZ), (PCX, D_BODY + 45, PCZ - 10), (PCX - 12, D_BODY + 60, 120), (PCX - 35, D_BODY + 45, 40),
              (PCX - 80, D_BODY + 30, 8), (PCX - 180, D_BODY + 60, 5), (PCX - 270, D_BODY + 10, 5)], 3.5, M_BLACK, c)

# ================================================================ 06 控制箱（三種尺寸用同一個）
c = C["06_控制箱"]
BXC = P["bxc"]             # 控制箱中心（照片量）
BW = 334.0
BP = BOX_OUT - 13          # 箱體本身凸出 167，加投幣器共 180
BZ0, BZF, BZB = 464.0 + BDZ, 820.0 + BDZ, 866.0 + BDZ
bx0, bx1 = BXC - BW / 2, BXC + BW / 2
bm = bmesh.new()
vs = [bm.verts.new(Vector(p) * MM) for p in
      [(bx0, 0, BZ0), (bx1, 0, BZ0), (bx1, -BP, BZ0), (bx0, -BP, BZ0),
       (bx0, 0, BZB), (bx1, 0, BZB), (bx1, -BP, BZF), (bx0, -BP, BZF)]]
for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
    bm.faces.new([vs[i] for i in f])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bmesh.ops.bevel(bm, geom=bm.edges[:], offset=2.5 * MM, segments=2, profile=0.5, affect="EDGES")
me = bpy.data.meshes.new("控制箱體"); bm.to_mesh(me); bm.free(); shade(me, 35)
new_obj("控制箱體", me, c, M_YEL)
# 斜面板（往玩家方向傾斜）
slope = math.atan2(BZB - BZF, BP)
SL = math.hypot(BP, BZB - BZF)
M_TOP = T(BXC, -BP / 2, (BZF + BZB) / 2) @ Matrix.Rotation(slope, 4, "X")
top = []
top.append(box("操作面板", -BW / 2 - 6, BW / 2 + 6, -SL / 2 - 6, SL / 2, 0, 6, M_YEL, c, bevel=1.5))
top.append(quad("操作面板彩繪", [(-BW / 2, -SL / 2 - 1, 6.3), (BW / 2, -SL / 2 - 1, 6.3), (BW / 2, SL / 2 - 6, 6.3), (-BW / 2, SL / 2 - 6, 6.3)], M_BOXTOP, c))
JX, JY = 0.0, 8.0
top.append(cyl("搖桿底盤", 27, 3, (JX, JY, 7.8), M_BLACK, c))
top.append(cyl("搖桿防塵套", 17, 14, (JX, JY, 16), M_BLACK, c, r2=7))
top.append(cyl("搖桿軸", 4, 66, (JX, JY, 42), M_CHROME, c, seg=20))
top.append(sphere("搖桿球頭", 17.5, (JX, JY, 86), M_BALL, c))
KX, KY = -104.0, 0.0
top.append(cyl("按鈕外圈", 23, 6, (KX, KY, 9), M_BLACK, c))
top.append(sphere("按鈕", 17.5, (KX, KY, 11.5), M_BTN, c, scale=(1, 1, 0.5)))
SX_, SY_ = 104.0, 14.0
top.append(box("顯示器外框", SX_ - 29, SX_ + 29, SY_ - 18, SY_ + 18, 6, 10, M_BLACK, c, bevel=1))
top.append(text("顯示器數字", "00", 24, (SX_, SY_, 10.3), (0, 0, 0), M_SEG, c, F_BOLD, extrude=0.15, spacing=1.15, shear=0.15))
for sx in (-1, 1):
    for sy in (-1, 1):
        top.append(cyl("面板螺絲", 3.5, 1.2, (sx * (BW / 2 - 12), sy * (SL / 2 - 14) - 3, 6.8), M_CHROME, c, seg=12))
xform(top, M_TOP)
# 投幣門
YF = -BP
PX0, PX1, PZ0, PZ1 = BXC - 122, BXC + 145, 486.0 + BDZ, 800.0 + BDZ
box("投幣門", PX0, PX1, YF - 3, YF, PZ0, PZ1, M_YEL, c, bevel=1.2)
cyl("投幣門鎖", 9.5, 5, (PX1 - 17, YF - 5, 640 + BDZ), M_CHROME, c, axis="Y")
box("投幣門鎖孔", PX1 - 18, PX1 - 16, YF - 7.8, YF - 7.4, 635 + BDZ, 645 + BDZ, M_BLACK, c)
for zz in (560 + BDZ, 730 + BDZ):
    cyl("投幣門鉸鍊", 4, 45, (PX0 - 2, YF - 3, zz), M_CHROME, c, seg=12)
for i, cx_ in enumerate((BXC - 34, BXC + 58)):
    n = "投幣器%d_" % (i + 1)
    box(n + "面板", cx_ - 31, cx_ + 31, YF - 8, YF - 3, 638 + BDZ, 766 + BDZ, M_CHROME, c, bevel=2.5)
    box(n + "入幣座", cx_ - 16, cx_ + 16, YF - 12.6, YF - 8, 722 + BDZ, 758 + BDZ, M_STEEL, c, bevel=2)
    box(n + "入幣孔", cx_ - 2, cx_ + 2, YF - 13, YF - 12.6, 726 + BDZ, 754 + BDZ, M_BLACK, c)
    box(n + "貼紙", cx_ - 22, cx_ + 22, YF - 8.5, YF - 8, 698 + BDZ, 714 + BDZ, M_LABEL, c)
    box(n + "退幣鈕", cx_ - 8, cx_ + 8, YF - 13, YF - 8, 664 + BDZ, 690 + BDZ, M_CHROME, c, bevel=2)
    box(n + "退幣口", cx_ - 17, cx_ + 17, YF - 8.6, YF - 8, 642 + BDZ, 658 + BDZ, M_BLACK, c)

# ================================================================ 07 出貨口
c = C["07_出貨口"]
GATE = P["gate"]           # 離左緣、寬、下緣高、高（照片量）
GX0 = -HW + GATE[0]; GX1 = GX0 + GATE[1]; GZ0 = GATE[2]; GZ1 = GZ0 + GATE[3]
gk = GATE[1] / 190.0
box("出貨口外框", GX0, GX1, -8, 3.5, GZ0, GZ1, M_BLACK, c, bevel=5)
box("出貨口蓋板", GX0 + 14, GX1 - 14, -10.5, -8, GZ0 + 14, GZ1 - 18, M_SMOKE, c, bevel=1)
cyl("出貨口蓋板軸", 4, GATE[1] - 20, ((GX0 + GX1) / 2, -9, GZ1 - 14), M_STEEL, c, axis="X", seg=12)
gxm = (GX0 + GX1) / 2; gzm = (GZ0 + GZ1) / 2
text("出貨口字1", "PRIZE", 30 * gk, (gxm, -10.8, gzm + 28 * gk), ROT_FRONT, M_YEL_TXT, c, F_ROUND, extrude=0.2)
text("出貨口字2", "OUT", 30 * gk, (gxm, -10.8, gzm - 10 * gk), ROT_FRONT, M_YEL_TXT, c, F_ROUND, extrude=0.2)

# ================================================================ 08 維修門
c = C["08_維修門"]
SX1 = HW - P["svc"][0]; SX0 = SX1 - P["svc"][1]     # 離右緣、寬（照片量）
SZ0 = Z_BASE + 10; SZ1 = SZ0 + 332
box("維修門", SX0, SX1, -3, 3.5, SZ0, SZ1, M_YEL, c, bevel=1.5)
for zz in (SZ1 - 44, SZ0 + 52):
    cyl("維修門鎖", 8.5, 5, (SX1 - 18, -5, zz), M_CHROME, c, axis="Y")
    box("維修門鎖孔", SX1 - 19, SX1 - 17, -7.8, -7.4, zz - 5, zz + 5, M_BLACK, c)
for zz in (SZ0 + 82, SZ1 - 80):
    cyl("維修門鉸鍊", 4, 45, (SX0 - 2, -3, zz), M_CHROME, c, seg=12)

# ================================================================ 09 內部檯面
c = C["09_內部檯面"]
PXW = HW - 14         # 絨布鋪到玻璃內側
HOLE_X1 = -FX + HOLE_W      # 洞口右緣
HOLE_Y0, HOLE_Y1 = 32.0, 32.0 + HOLE_D
YI1 = D_BODY - 22.0
box("檯面板_主", HOLE_X1, FX, 32, YI1, Z_FLOOR - 30, Z_FLOOR, M_WOOD, c)
box("檯面板_洞口後", -FX, HOLE_X1, HOLE_Y1, YI1, Z_FLOOR - 30, Z_FLOOR, M_WOOD, c)
box("絨布_主", HOLE_X1, PXW, 32, YI1, Z_FLOOR, Z_FLOOR + PLUSH, M_PLUSH, c, bevel=4)
box("絨布_洞口後", -PXW, HOLE_X1, HOLE_Y1, YI1, Z_FLOOR, Z_FLOOR + PLUSH, M_PLUSH, c, bevel=4)
FENCE = 140.0               # 洞口擋板高（三台一樣；太高的話大爪夾著獎品回洞口會撞到）
box("洞口擋板_右", HOLE_X1 - 4, HOLE_X1, HOLE_Y0, HOLE_Y1 + 4, Z_FLOOR, Z_FLOOR + FENCE, M_ACRYL, c)
box("洞口擋板_後", -PXW, HOLE_X1 - 4, HOLE_Y1, HOLE_Y1 + 4, Z_FLOOR, Z_FLOOR + FENCE, M_ACRYL, c)
CH0 = GZ0 + 3               # 出貨槽底
CH_HI = GZ0 + 13 + 130 * HOLE_D / 250.0     # 滑板後緣高
box("出貨槽_右壁", HOLE_X1, HOLE_X1 + 3, 24, HOLE_Y1, CH0, Z_FLOOR - 30, M_DARK, c)
box("出貨槽_後壁", -FX, HOLE_X1 + 3, HOLE_Y1, HOLE_Y1 + 3, CH0, Z_FLOOR - 30, M_DARK, c)
box("出貨槽_左壁", -FX - 3, -FX, 24, HOLE_Y1, CH0, Z_FLOOR - 30, M_DARK, c)
quad("出貨槽_滑板", [(-FX, 24, GZ0 + 13), (HOLE_X1, 24, GZ0 + 13), (HOLE_X1, HOLE_Y1, CH_HI), (-FX, HOLE_Y1, CH_HI)], M_DARK, c)
box("內部燈條_前", -(HW - 71), HW - 71, 34, 46, Z_HEAD - 14, Z_HEAD - 6, M_LEDBAR, c)
for sx in (-1, 1):
    box("內部燈條_側", sx * (HW - 40), sx * (HW - 30), 60, D_BODY - 60, Z_HEAD - 14, Z_HEAD - 6, M_LEDBAR, c)

# ================================================================ 10 天車與爪子
c = C["10_天車與爪子"]
RZ = Z_HEAD + 40.0
for sx in (-1, 1):
    box("天車Y軌", sx * (HW - 59), sx * (HW - 39), 45, D_BODY - 45, RZ, RZ + 30, M_ALU, c, bevel=1)
    for yy_ in (70, D_BODY - 70):
        box("Y軌吊架", sx * (HW - 56), sx * (HW - 42), yy_ - 12, yy_ + 12, RZ + 30, H - 18, M_STEEL, c)
    box("天車端座", sx * (HW - 67), sx * (HW - 31), YC - 38, YC + 38, RZ + 30, RZ + 74, M_ORANGE, c, bevel=2)
    for dy in (-24, 24):
        cyl("端座滾輪", 11, 10, (sx * (HW - 49), YC + dy, RZ + 41), M_BLACK, c, axis="X", seg=20)
box("天車橫樑", -(HW - 67), HW - 67, YC - 15, YC + 15, RZ + 36, RZ + 70, M_ALU, c, bevel=1)
cyl("Y軸馬達", 18, 52, (HW - 101, YC + 46, RZ + 52), M_STEEL, c, axis="Y")
TZ1 = RZ + 34
TZ0 = TZ1 - 84
box("爪座_本體", XC - 46, XC + 46, YC - 56, YC + 56, TZ0, TZ1, M_ORANGE, c, bevel=2.5)
box("爪座_上夾板", XC - 46, XC + 46, YC - 22, YC + 22, RZ + 70, RZ + 76, M_ORANGE, c, bevel=1)
for dy in (-19, 19):
    box("爪座_側夾板", XC - 46, XC + 46, YC + dy - 3, YC + dy + 3, TZ1, RZ + 70, M_ORANGE, c)
cyl("X軸馬達", 17, 48, (XC + 30, YC - 78, TZ0 + 50), M_STEEL, c, axis="Y")
cyl("捲線馬達", 17, 48, (XC - 68, YC, TZ0 + 34), M_STEEL, c, axis="X")
cyl("捲線輪", 15, 20, (XC, YC, TZ0 - 2), M_BLACK, c, axis="Y", seg=24)
CZ1 = Z_HEAD - 117.0 + P.get("hang", 0.0)   # 線圈頂（還沒放大前）；hang：大爪把吊繩收短，夾著獎品才過得了洞口擋板
CZ0 = CZ1 - 72
ZHANG = CZ1 + 12             # 吊點：爪子繞這一點放大
cyl("吊繩", 0.9, (TZ0 - 2) - (CZ1 + 12), (XC, YC, ((TZ0 - 2) + (CZ1 + 12)) / 2), M_STRING, c, seg=8)
claw = []
claw.append(cyl("爪子吊環", 5, 12, (XC, YC, CZ1 + 6), M_STEEL, c, seg=16))
claw.append(cyl("爪子線圈外殼", 23, 72, (XC, YC, (CZ0 + CZ1) / 2), M_STEEL, c))
claw.append(cyl("爪子線圈標籤", 23.4, 40, (XC, YC, (CZ0 + CZ1) / 2), M_BRASS, c))
claw.append(cyl("爪子線圈上蓋", 24.5, 5, (XC, YC, CZ1 - 2.5), M_BLACK, c))
claw.append(cyl("爪子線圈下蓋", 24.5, 5, (XC, YC, CZ0 + 2.5), M_BLACK, c))
claw.append(cyl("爪子中心軸", 4, 78, (XC, YC, CZ0 - 39), M_CHROME, c, seg=16))
claw.append(cyl("爪子上座", 17, 9, (XC, YC, CZ0 - 5), M_STEEL, c))
claw.append(cyl("爪子滑套", 9, 14, (XC, YC, CZ0 - 40), M_STEEL, c, seg=20))
claw.append(cyl("爪子軸底帽", 6, 6, (XC, YC, CZ0 - 79), M_STEEL, c, seg=16))
PRONG = [(15, -6), (40, -16), (68, -46), (80, -88), (76, -126), (60, -156), (40, -172), (35, -166)]
for k in range(3):
    a = math.radians(90 + 120 * k)
    ca, sa = math.cos(a), math.sin(a)
    pts = [(XC + r * ca, YC + r * sa, CZ0 + dz) for r, dz in PRONG]
    claw.append(curve("爪片%d" % (k + 1), pts, 3.4, M_CHROME, c))
    claw.append(curve("爪片連桿%d" % (k + 1), [(XC + 9 * ca, YC + 9 * sa, CZ0 - 40), (XC + 62 * ca, YC + 62 * sa, CZ0 - 32)], 2.2, M_STEEL, c, kind="POLY"))
    claw.append(sphere("爪片連桿銷%d" % (k + 1), 4, (XC + 62 * ca, YC + 62 * sa, CZ0 - 32), M_STEEL, c, seg=12))
if CS != 1.0:               # 大台用大爪：整組繞吊點放大
    xform(claw, T(XC, YC, ZHANG) @ Matrix.Scale(CS, 4) @ T(-XC, -YC, -ZHANG))
# 捲線（彈簧電線）
A = Vector((XC + 40, YC + 30, TZ0)); B = Vector((XC + 14 * CS, YC + 8 * CS, ZHANG - 12 * CS))
ax = (B - A).normalized()
u1 = ax.cross(Vector((0, 1, 0))).normalized(); u2 = ax.cross(u1).normalized()
pts = []
TURNS, PER = 15, 14
for i in range(TURNS * PER + 1):
    t = i / (TURNS * PER)
    ctr = A.lerp(B, t) + Vector((34, 20, 0)) * math.sin(pi * t)
    ph = 2 * pi * TURNS * t
    p = ctr + u1 * (7.5 * math.cos(ph)) + u2 * (7.5 * math.sin(ph))
    pts.append((p.x, p.y, p.z))
curve("爪子彈簧電線", pts, 1.5, M_BLACK, c, kind="POLY", res=2)

# ================================================================ 11 腳輪
c = C["11_腳輪"]
KCAST = CAST_H / 100.0       # 腳輪照機身底的高度等比放大
CXW = HW - 60
for (cx_, cy_, ang) in ((-CXW, 60, 20), (CXW, 60, -35), (-CXW, D_BODY - 60, 160), (CXW, D_BODY - 60, 200)):
    g = []
    g.append(box("腳輪座板", -36, 36, -36, 36, 96, 100, M_STEEL, c, bevel=1))
    g.append(cyl("腳輪轉盤", 23, 11, (0, 0, 90.5), M_STEEL, c))
    g.append(box("腳輪叉頂", -19, 19, -14, 40, 80, 85, M_STEEL, c))
    for sx in (-1, 1):
        g.append(box("腳輪叉片", sx * 16, sx * 19, 2, 42, 26, 82, M_STEEL, c, bevel=1))
    g.append(cyl("腳輪", 37.5, 28, (0, 22, 37.5), M_RUBBER, c, axis="X", seg=40))
    g.append(cyl("腳輪輪轂", 20, 29, (0, 22, 37.5), M_WHITE, c, axis="X", seg=24))
    g.append(cyl("腳輪軸", 4, 42, (0, 22, 37.5), M_CHROME, c, axis="X", seg=12))
    MC = T(cx_, cy_, 0) @ Matrix.Rotation(math.radians(ang), 4, "Z")
    if KCAST != 1.0:
        MC = MC @ Matrix.Scale(KCAST, 4)
    xform(g, MC)

# ================================================================ 12 燈條（前角柱四色 LED）
c = C["12_燈條"]
for sx, nm in ((-1, "左"), (1, "右")):
    xs = sx * (HW - 20)
    box("LED燈條底座_" + nm, xs - 6, xs + 6, -1.5, 0, Z0 + 50, H - 30, M_LEDSTRIP, c)
    bm = bmesh.new()
    n = 0
    z = Z0 + 62.0
    while z < H - 40:
        ret = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=3.4 * MM,
                                        matrix=Matrix.Translation((xs * MM, -1.8 * MM, z * MM)) @ Matrix.Diagonal((1, 0.6, 1, 1)))
        fs = set()
        for v in ret["verts"]:
            fs.update(v.link_faces)
        for f in fs:
            f.material_index = n % 4
        n += 1; z += 24.0
    me = bpy.data.meshes.new("LED燈珠_" + nm); bm.to_mesh(me); bm.free()
    for m_ in M_LEDS:
        me.materials.append(m_)
    shade(me, 80)
    new_obj("LED燈珠_" + nm, me, c)

# ================================================================ 13 銘牌（背面）
c = C["13_銘牌"]
NX, NZ = HW - 161, Z_MID0 - 113
box("銘牌", NX - 70, NX + 70, D_BODY - 4, D_BODY - 3, NZ - 40, NZ + 40, M_PLATE, c)
YN = D_BODY - 2.8
text("銘牌字1", "FEILOLI 飛絡力電子股份有限公司", 7.5, (NX, YN, NZ + 22), ROT_BACK, M_INK, c, F_TC, extrude=0.1)
text("銘牌字2", "機台名稱　選物販賣機二代", 8.5, (NX, YN, NZ + 2), ROT_BACK, M_INK, c, F_TC, extrude=0.1)
text("銘牌字3", "電壓　AC110V", 8.5, (NX, YN, NZ - 18), ROT_BACK, M_INK, c, F_TC, extrude=0.1)

# ================================================================ 擺飾：獎品（原創的球和禮物盒，可整組隱藏）
rng = random.Random(7 + SEED0)
PCOL = ["#FF7AA8", "#6EC1FF", "#FFE066", "#8BE08B", "#C79BFF", "#FFA45C", "#FFFFFF", "#5CE0D0"]
PM = [mat("獎品色_%d" % i, srgb(h), rough=0.9, sheen=0.8, bump=0.4, bump_scale=700) for i, h in enumerate(PCOL)]
PB = [mat("禮物盒色_%d" % i, srgb(h), rough=0.35) for i, h in enumerate(PCOL)]
M_RIB = mat("禮物盒緞帶", srgb("#E8283C"), rough=0.3)
ZP = Z_FLOOR + PLUSH
N_PRIZE, PS = P["prize"]     # 擺幾個、放大倍率（大台放大一點的獎品）
placed = []


def free_spot(r):
    for _ in range(300):
        x = rng.uniform(-PXW + r + 8, PXW - r - 8); y = rng.uniform(40 + r, YI1 - r - 6)
        if x < HOLE_X1 + r + 10 and y < HOLE_Y1 + r + 10:
            continue
        if all(math.hypot(x - px, y - py) > (r + pr) * 0.98 for px, py, pr in placed):
            placed.append((x, y, r)); return x, y
    return None


for i in range(N_PRIZE):
    if i % 3 == 2:
        s = rng.uniform(88, 120) * PS; r = s * 0.72
        p = free_spot(r)
        if not p:
            continue
        g = [box("禮物盒", -s / 2, s / 2, -s / 2, s / 2, 0, s, PB[i % len(PB)], DECO, bevel=3),
             box("禮物盒緞帶X", -s / 2 - 0.6, s / 2 + 0.6, -7, 7, 0, s + 0.6, M_RIB, DECO),
             box("禮物盒緞帶Y", -7, 7, -s / 2 - 0.6, s / 2 + 0.6, 0, s + 0.6, M_RIB, DECO)]
        xform(g, T(p[0], p[1], ZP) @ Matrix.Rotation(rng.uniform(0, pi), 4, "Z"))
    else:
        r = rng.uniform(46, 62) * PS
        p = free_spot(r)
        if not p:
            continue
        sphere("絨毛球", r, (p[0], p[1], ZP + r * 0.94), PM[i % len(PM)], DECO, scale=(1, 1, 0.95))

# ================================================================ 攝影棚（地板、燈、相機）
fl = quad("地板", [(-20000, -20000, 0), (20000, -20000, 0), (20000, 20000, 0), (-20000, 20000, 0)],
          mat("棚地板", (0.78, 0.79, 0.8), rough=0.55), STUDIO)
world = bpy.data.worlds.new("棚光"); scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
if bg:
    bg.inputs[0].default_value = (0.86, 0.89, 0.93, 1); bg.inputs[1].default_value = 0.45


def light(name, loc, target, power, size, color=(1, 1, 1), camera_visible=True):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = power; ld.size = size * MM; ld.color = color
    o = bpy.data.objects.new(name, ld); STUDIO.objects.link(o)
    o.location = Vector(loc) * MM
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = camera_visible
    return o


KL = W / 802.0               # 燈跟著機台放大（距離拉遠，瓦數補回來）
KC = P["cam"]                # 鏡頭後退倍率
TY, TZ = D_BODY / 690.0, H / 1910.0     # 鏡頭目標點跟著機身深、機高移動


def kl(p):
    return (p[0] * KL, p[1] * KL, p[2] * KL)


def kc(p):
    return (p[0] * KC, p[1] * KC, p[2] * KC)


light("主燈", kl((2600, -3200, 3600)), kl((0, 300, 1000)), 300 * KL ** 2, 3000 * KL, camera_visible=False)
light("補燈", kl((-3900, -700, 2500)), kl((0, 300, 900)), 130 * KL ** 2, 2500 * KL, camera_visible=False).visible_glossy = False
light("背光", kl((-600, 3800, 3000)), kl((0, 300, 1000)), 110 * KL ** 2, 2500 * KL, camera_visible=False)
il = light("機內照明", (0, D_BODY / 2, Z_HEAD - 20), (0, D_BODY / 2, 0), 9 * (W * D_BODY) / (802.0 * 690.0), 520 * KL,
           color=(1.0, 0.95, 0.86), camera_visible=False)
il.data.shape = "RECTANGLE"; il.data.size_y = 0.42 * TY
STUDIO.objects.unlink(il); C["09_內部檯面"].objects.link(il)


def cam(name, loc, target, lens=50):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.02; cd.clip_end = 200
    o = bpy.data.objects.new(name, cd); STUDIO.objects.link(o)
    o.location = Vector(loc) * MM
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


cam("01_正面斜角", kc((1950, -3050, 1500)), (0, 240 * TY, 965 * TZ), 50)
cam("02_正面", kc((0, -4600, 1000)), (0, 0, 975 * TZ), 65)
cam("03_左側面", (-4600 * KC, 255 * TY, 1000 * KC), (0, 255 * TY, 975 * TZ), 65)
cam("04_背面斜角", kc((-2100, 3500, 1550)), (0, 320 * TY, 965 * TZ), 50)
cam("05_控制箱特寫", (BXC + 545, -980, 1090 + BDZ), (BXC + 10, -70, 655 + BDZ), 50)
cam("06_爪子與天車", (XC + 439, YC - 627, Z_HEAD - 475), (XC + 99, YC + 33, Z_HEAD - 55), 26)
cam("07_開門看內部", kc((-1250, -2250, 1900)), (40, 250 * TY, 1280 * TZ), 50)
scene.camera = bpy.data.objects["01_正面斜角"]

# ================================================================ 驗算：模型外框 vs 官方規格
bpy.context.view_layer.update()
lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
skip = {"電源線"}
count = 0
for cc in ROOTC.children_recursive:
    for o in cc.objects:
        if o.type not in {"MESH", "CURVE", "FONT"} or o.name in skip:
            continue
        count += 1
        for corner in o.bound_box:
            p = o.matrix_world @ Vector(corner)
            for i in range(3):
                lo[i] = min(lo[i], p[i]); hi[i] = max(hi[i], p[i])
dims = {k: round((hi[i] - lo[i]) / MM, 1) for i, k in enumerate("WDH")}
report = {
    "機型": "%s（%s %s）" % (P["model"], P["name"], SIZE),
    "官方規格_mm": SPEC, "模型外框_mm": dims,
    "差異_mm": {k: round(dims[k] - SPEC[k], 1) for k in "WDH"},
    "機台零件物件數": count,
    "推定值": {"機身深_mm": D_BODY, "控制箱凸出_mm": BOX_OUT, "腳輪高_mm": CAST_H, "檯面高_mm": Z_FLOOR,
            "中橫樑_mm": [Z_MID0, Z_MID1], "看板箱下緣_mm": Z_HEAD,
            "控制箱中心X_mm": BXC, "出貨口_離左緣_寬_下緣_高_mm": list(GATE), "洞口_寬_深_mm": [HOLE_W, HOLE_D],
            "維修門_離右緣_寬_mm": list(P["svc"]), "爪子放大倍率": CS, "正面": P["front"], "背面": P["back"]},
    "外框範圍_mm": {"min": [round(v / MM, 1) for v in lo], "max": [round(v / MM, 1) for v in hi]},
}
os.makedirs(CHECK_DIR, exist_ok=True)
with open(os.path.join(CHECK_DIR, "尺寸驗算%s.json" % SUF), "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("驗算", json.dumps(report, ensure_ascii=False))

# ================================================================ 存檔
for img in bpy.data.images:
    try:
        if img.filepath_raw:
            img.pack()
    except Exception as e:
        print("pack 失敗", img.name, e)
scene.render.engine = "CYCLES"
scene.view_settings.view_transform = "Standard"
out = os.path.join(BLEND_DIR, "飛絡力_%s%s.blend" % (P["model"], SUF))
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("已存檔", out, "物件數", len(bpy.data.objects))
