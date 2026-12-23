# -*- coding: utf-8 -*-
# 把機台的 .blend 匯出成網頁遊戲用的精簡資料（build/模型_M.json、模型_L.json、模型_XL.json）
# 用法：blender -b blender/飛絡力_F17Q.blend    -P 網頁遊戲/匯出模型.py -- 網頁遊戲/build/模型_M.json
#       blender -b blender/飛絡力_F09W_L.blend  -P 網頁遊戲/匯出模型.py -- 網頁遊戲/build/模型_L.json
#       blender -b blender/飛絡力_F03J_XL.blend -P 網頁遊戲/匯出模型.py -- 網頁遊戲/build/模型_XL.json
#
# - 另外從零件外框量出遊戲要用的尺寸（檯面高、洞口、擋板、玻璃內面、爪座位置、吊點、爪子倍率…）寫在 g，
#   遊戲不寫死任何一台的數字，換尺寸只換這份資料。
# - 單位 mm、機台座標（X 寬、Y 深、Z 高），位置壓成 16 位元、法線 8 位元，依「可動群組 × 材質」合併。
# - 會動的零件分群：beam（天車橫樑，前後動）、trolley（爪座，左右前後動）、claw（爪子本體）、
#   sleeve（滑套）、prong1–3（爪片）、stick（搖桿）、btn（按鈕）、flap（出貨口蓋板）、door（前門）。
# - 吊繩、彈簧電線、爪片連桿、顯示器數字、LED 燈珠不匯出：遊戲裡即時畫（要伸縮、要換數字、要閃）。
# - 看板字、廠牌字、銘牌字不匯出：用 烘看板.py 烘成貼圖。
# - 擺飾獎品、攝影棚不匯出。不存檔，不會改到 .blend。
import bpy, sys, json, base64, os
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0]
SKIP_COLL = ('擺飾_獎品', '攝影棚')
SKIP_OBJ = ('吊繩', '爪子彈簧電線', '顯示器數字', '爪片連桿1', '爪片連桿2', '爪片連桿3')
# 看板字、廠牌字、銘牌字改用烘好的貼圖（烘看板.py）；LED 燈珠在遊戲裡畫（要跑馬燈）
SKIP_PREFIX = ('看板字', '廠牌字', '銘牌字', 'LED燈珠')
TEXT_RES = {'出貨口字': 3}


def group_of(base):
    if base.startswith(('天車端座', '端座滾輪', '天車橫樑', 'Y軸馬達')): return 'beam'
    if base.startswith(('爪座_', 'X軸馬達', '捲線馬達', '捲線輪')): return 'trolley'
    if base.startswith('爪片'): return 'prong' + base[-1]
    if base == '爪子滑套': return 'sleeve'
    if base.startswith('爪子'): return 'claw'
    if base in ('搖桿軸', '搖桿球頭'): return 'stick'
    if base == '按鈕': return 'btn'
    if base in ('出貨口蓋板', '出貨口字1', '出貨口字2'): return 'flap'
    if base.startswith('前門'): return 'door'
    return 'static'


# 字的曲線解析度調低（只影響這次匯出）
for ob in bpy.data.objects:
    if ob.type == 'FONT':
        for k, r in TEXT_RES.items():
            if ob.name.startswith(k):
                ob.data.resolution_u = r
    if ob.type == 'CURVE':
        ob.data.bevel_resolution = min(ob.data.bevel_resolution, 2)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()

acc = {}      # (群組, 材質) → [位置, 法線, uv]
mats = {}
stat = []


def mat_info(m):
    d = dict(c=[0.8, 0.8, 0.8], r=0.5, m=0.0)
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None) if nt else None
    if b is None:
        d['glass'] = 1
        return d
    d['c'] = [round(float(v), 4) for v in b.inputs['Base Color'].default_value[:3]]
    d['r'] = round(float(b.inputs['Roughness'].default_value), 3)
    d['m'] = round(float(b.inputs['Metallic'].default_value), 3)
    es = float(b.inputs['Emission Strength'].default_value)
    ec = [round(float(v), 4) for v in b.inputs['Emission Color'].default_value[:3]]
    t = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image), None)
    if t is not None:
        d['t'] = os.path.splitext(t.image.name)[0]
        if b.inputs['Emission Color'].is_linked and es > 0:
            d['e'] = round(es, 3); d['et'] = 1
    elif es > 0 and max(ec) > 0:
        d['e'] = round(es, 3); d['ec'] = ec
    return d


for coll in bpy.data.collections:
    if coll.name in SKIP_COLL: continue
    for ob in coll.objects:
        if ob.type not in ('MESH', 'CURVE', 'FONT'): continue
        base = ob.name.split('.')[0]
        if base in SKIP_OBJ or base.startswith(SKIP_PREFIX): continue
        g = group_of(base)
        eo = ob.evaluated_get(dg)
        me = eo.to_mesh() if ob.type != 'MESH' else eo.data
        if me is None or len(me.polygons) == 0: continue
        me.calc_loop_triangles()
        nl = len(me.loops); nt_ = len(me.loop_triangles); nv = len(me.vertices)
        co = np.empty(nv * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        M = np.array(eo.matrix_world); co = (co @ M[:3, :3].T + M[:3, 3]) * 1000.0
        lv = np.empty(nl, 'i4'); me.loops.foreach_get('vertex_index', lv)
        cn = np.empty(nl * 3, 'f4'); me.corner_normals.foreach_get('vector', cn)
        NM = np.linalg.inv(M[:3, :3]).T
        cn = cn.reshape(-1, 3) @ NM.T
        tl = np.empty(nt_ * 3, 'i4'); me.loop_triangles.foreach_get('loops', tl); tl = tl.reshape(-1, 3)
        tm = np.empty(nt_, 'i4'); me.loop_triangles.foreach_get('material_index', tm)
        uv = None
        if me.uv_layers.active is not None:
            uv = np.empty(nl * 2, 'f4'); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        P = co[lv[tl]]; N = cn[tl]
        stat.append((nt_, ob.name, g))
        slots = list(me.materials) or [None]
        for mi, slot in enumerate(slots):
            if slot is None: continue
            sel = tm == mi
            if not sel.any(): continue
            mname = slot.name
            if mname not in mats:
                mats[mname] = mat_info(slot)
            a = acc.setdefault((g, mname), [[], [], []])
            a[0].append(P[sel].reshape(-1, 3)); a[1].append(N[sel].reshape(-1, 3))
            if 't' in mats[mname]:
                a[2].append(uv[tl[sel]].reshape(-1, 2))
        if ob.type != 'MESH':
            eo.to_mesh_clear()

allp = np.concatenate([np.concatenate(a[0]) for a in acc.values()])
qmin = allp.min(axis=0) - 0.5; qmax = allp.max(axis=0) + 0.5
qstep = float((qmax - qmin).max() / 65535.0)

parts = []; tot_v = tot_t = 0
for (g, m), (Pl, Nl, Ul) in sorted(acc.items()):
    P = np.concatenate(Pl); N = np.concatenate(Nl)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    q = np.round((P - qmin) / qstep).astype('i4')
    n8 = np.clip(np.round(N * 127), -127, 127).astype('i4')
    cols = [q, n8]
    if Ul:
        U = np.concatenate(Ul); cols.append(np.round(U * 4096).astype('i4'))
    key = np.concatenate(cols, axis=1)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    i32 = len(uniq) > 65535
    d = dict(g=g, m=m, n=int(len(uniq)), i32=bool(i32),
             pos=base64.b64encode(uniq[:, :3].astype('<u2').tobytes()).decode(),
             nrm=base64.b64encode(uniq[:, 3:6].astype('i1').tobytes()).decode(),
             idx=base64.b64encode(inv.astype('<u4' if i32 else '<u2').tobytes()).decode())
    if Ul:
        d['uv'] = base64.b64encode((uniq[:, 6:8] / 4096.0).astype('<f4').tobytes()).decode()
    parts.append(d)
    tot_v += len(uniq); tot_t += len(inv) // 3



# ── 遊戲用的尺寸（mm，全部從零件外框量，不寫死）─────────────────────────────
def bb(*names, prefix=False):
    lo = np.full(3, 1e9); hi = np.full(3, -1e9); n = 0
    for ob in bpy.data.objects:
        base = ob.name.split('.')[0]
        if not (any(base.startswith(k) for k in names) if prefix else base in names): continue
        if ob.type not in ('MESH', 'CURVE', 'FONT'): continue
        c = np.array([ob.matrix_world @ Vector(v) for v in ob.bound_box]) * 1000.0
        lo = np.minimum(lo, c.min(axis=0)); hi = np.maximum(hi, c.max(axis=0)); n += 1
    assert n, '找不到零件：%s' % (names,)
    return lo, hi


def has(name):
    return any(ob.name.split('.')[0] == name for ob in bpy.data.objects)


r1 = lambda v: round(float(v), 1)
post = bb('角柱'); plush = bb('絨布_主'); hole_b = bb('絨布_洞口後'); fence = bb('洞口擋板_右')
side = bb('側窗玻璃_左'); seat = bb('爪座_本體'); ring = bb('爪子吊環'); coil = bb('爪子線圈外殼')
panel = bb('操作面板彩繪'); box = bb('控制箱體'); gate = bb('出貨口外框'); plate = bb('銘牌')
front = bb('前門玻璃') if has('前門玻璃') else bb('拉門玻璃', prefix=True)
back = bb('後窗玻璃') if has('後窗玻璃') else bb('上背板')
sign_f = bb('看板底圖_正面')
G = dict(
    HW=r1(post[1][0]), DB=r1(post[1][1]), Z0=r1(post[0][2]), H=r1(qmax[2] - 0.5),
    ZFL=r1(plush[1][2]), HOLE_X=r1(plush[0][0]), HOLE_Y=r1(hole_b[0][1]), FTOP=r1(fence[1][2]),
    WX=r1(-side[1][0]), WY0=r1(front[1][1]), WY1=r1(back[0][1] - 1.0),
    XC=r1((seat[0][0] + seat[1][0]) / 2), YC=r1((seat[0][1] + seat[1][1]) / 2), TZ0=r1(seat[0][2]),
    ZH=r1(ring[1][2]), CS=round(float(coil[1][2] - coil[0][2]) / 72.0, 3),
    BXC=r1((panel[0][0] + panel[1][0]) / 2), BDZ=r1(box[0][2] - 464.0),
    GX0=r1(gate[0][0]), GX1=r1(gate[1][0]), GZ0=r1(gate[0][2]), GZ1=r1(gate[1][2]),
    NX=r1((plate[0][0] + plate[1][0]) / 2), NY=r1(plate[1][1]), NZ=r1((plate[0][2] + plate[1][2]) / 2),
    SZ0=r1(sign_f[0][2]), SZ1=r1(sign_f[1][2]),
    front='door' if has('前門框_左') else 'slide',
)
print('遊戲尺寸 g：', json.dumps(G, ensure_ascii=False))

D = dict(mats=mats, parts=parts, qmin=[float(v) for v in qmin], qstep=qstep, g=G)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(D, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('匯出 %d 塊、%d 頂點、%d 三角形、%d 種材質；%.0f KB' % (len(parts), tot_v, tot_t, len(mats), os.path.getsize(OUT) / 1024))
print('群組：', sorted(set(p['g'] for p in parts)))
stat.sort(reverse=True)
print('三角形最多的 15 個：', [(n, nm) for n, nm, g in stat[:15]])
print('外框 mm：', [round(float(v), 1) for v in qmin], [round(float(v), 1) for v in qmax])
