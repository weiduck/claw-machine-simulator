# -*- coding: utf-8 -*-
# 把三種尺寸的機台模型、貼圖和遊戲程式打包成單一 index.html（夾娃娃機網頁遊戲，可在遊戲裡選尺寸）
# 用法：python3 -I 網頁遊戲/打包.py [輸出.html]
# 先要有（指令見 README）：
#   網頁遊戲/build/模型_M.json、模型_L.json、模型_XL.json   ← 匯出模型.py
#   網頁遊戲/build/tex/*.jpg                                 ← 看板、銘牌：烘看板.py；其他彩繪：blender/textures/*.png 用 sips 轉
# 遊戲.html 是樣板：/*__DATA__*/null 換成三台的模型資料，/*__TEX__*/null 換成貼圖（data URL）。
#
# 為了塞進對話頁面的 2 MB 上限：
# - 每台的模型資料拆成「JSON 檔頭＋二進位頂點資料」，用 raw deflate 壓縮後再 base64；遊戲裡用到哪台才解哪台。
# - 三台一模一樣的貼圖（控制箱面板、背板雷射紋、銘牌）只放一份：找不到 名稱_L.jpg／名稱_XL.jpg 就用沒有後綴的那張。
import sys, os, json, base64, shutil, struct, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, "成品", "index.html")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
tpl = open(os.path.join(HERE, "遊戲.html"), encoding="utf-8").read()
TEXDIR = os.path.join(HERE, "build", "tex")
SIZES = [("M", "標準台", "F17Q", ""), ("L", "中型", "F09W", "_L"), ("XL", "巨無霸", "F03J", "_XL")]


def raw_deflate(b):
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return c.compress(b) + c.flush()


tex = {}


def use_tex(name, suf):
    """回傳實際用的貼圖名：先找這台專用的，沒有就退回三台共用的。"""
    base = name[:-len(suf)] if suf and name.endswith(suf) else name
    for cand in ([name] if name == base else [name, base]):
        f = os.path.join(TEXDIR, cand + ".jpg")
        if os.path.exists(f):
            if cand not in tex:
                tex[cand] = "data:image/jpeg;base64," + base64.b64encode(open(f, "rb").read()).decode()
            return cand
    raise SystemExit("缺貼圖：%s" % name)


pack = dict(order=[s[0] for s in SIZES], sizes={})
for key, name, code, suf in SIZES:
    d = json.load(open(os.path.join(HERE, "build", "模型_%s.json" % key), encoding="utf-8"))
    for m in d["mats"].values():
        if "t" in m:
            m["t"] = use_tex(m["t"], suf)
    blob = bytearray()
    for p in d["parts"]:
        for f in ("pos", "nrm", "idx", "uv"):
            if f in p:
                b = base64.b64decode(p[f])
                while len(blob) % 4: blob.append(0)
                p[f] = [len(blob), len(b)]
                blob += b
    g = d.pop("g")
    head = json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    raw = struct.pack("<I", len(head)) + head + b"\0" * (-(4 + len(head)) % 4) + bytes(blob)
    z = raw_deflate(raw)
    assert zlib.decompress(z, -15) == raw
    pack["sizes"][key] = dict(name=name, code=code, W=round(g["HW"] * 2), D=round(g["DB"] + 180), H=round(g["H"]),
                              g=g, n=len(raw), z=base64.b64encode(z).decode())
    print("%-2s %s %s  %d×%d×%d mm  原始 %.0f KB → 壓縮 %.0f KB" % (
        key, name, code, g["HW"] * 2, g["DB"] + 180, g["H"], len(raw) / 1024, len(z) / 1024))
use_tex("銘牌", "")
data = json.dumps(pack, ensure_ascii=False, separators=(",", ":"))
tj = json.dumps(tex, ensure_ascii=False, separators=(",", ":"))
assert "</" not in data and "</" not in tj
assert "/*__DATA__*/null" in tpl and "/*__TEX__*/null" in tpl
html = tpl.replace("/*__DATA__*/null", data).replace("/*__TEX__*/null", tj)
open(OUT, "w", encoding="utf-8").write(html)
# 本機測試用的 three.js（網址加 ?local=1 才會用到）；沒有就略過，平常走 CDN
T = os.environ.get("THREE_MIN_JS", "")   # 例：THREE_MIN_JS=某處/node_modules/three/build/three.module.min.js
if T and os.path.exists(T) and not os.path.exists(os.path.join(os.path.dirname(OUT), "three.module.min.js")):
    shutil.copy(T, os.path.dirname(OUT))
kb = len(html.encode("utf-8")) / 1024
print("寫出", OUT, "%.0f KB" % kb, "；貼圖", len(tex), "張：", "、".join(sorted(tex)))
assert kb < 1950, "太接近 2 MB，對話裡的頁面放不下"
