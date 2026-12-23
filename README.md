# 夾娃娃機模擬器

**直接玩：<https://weiduck.github.io/claw-machine-simulator/>**（電腦、手機都可以，不用安裝）

用 Blender 的 Python 程式重建三種尺寸的黃色夾娃娃機，再用 three.js 做成可以玩的網頁遊戲。

> 這是照公開照片和尺寸自己重建的非官方作品。
> 參考的實機是飛絡力電子（FEILOLI）的「選物販賣機二代」；本專案和飛絡力沒有關係，不是原廠的模型或產品。

![三種尺寸並排](docs/圖/三台並排.jpg)

![遊戲畫面](docs/圖/遊戲畫面.jpg)

## 怎麼玩
- 開場選一台：標準台、中型、巨無霸；右上角隨時可以換（等這一次夾完）
- `C` 或「投幣」：投 10 元，倒數 30 秒
- 方向鍵／`WASD` 或左下搖桿：移動爪子（↑ 是往裡面）
- 空白鍵或綠色按鈕：下爪
- 拖曳畫面轉視角，滾輪縮放；`1`／`2`／`3` 換視角，`M` 靜音
- 零用錢 300 元，一次 10 元，花完結算
- 網址加 `?size=L`（或 `M`、`XL`）可以直接開在那一台

## 三種尺寸
- 標準台 M（參考型號 F17Q）：寬 802 × 深 870 × 高 1910 mm
- 中型 L（參考型號 F09W）：寬 1000 × 深 1085 × 高 2010 mm
- 巨無霸 XL（參考型號 F03J）：寬 1140 × 深 1150 × 高 2110 mm

模型的外框和上面的數字一致（`驗算/` 有比對結果）。

## 哪些是查到的，哪些是自己定的
查到的（2026-12-23 查）：
- 只有外框的寬、深、高。來源是 ufocatchers.com「飛絡力機台尺寸規格」的尺寸圖，
  和代理商 wa88.com.tw 的規格，兩邊數字一致。

自己推定的：
- 外框以外的所有尺寸（機身深、控制箱、橫樑、出貨口、維修門的位置），都是從照片按比例量的；
  L、XL 只有一張三台並排的小圖可以量，誤差約 ±10 mm
- XL 正面的左右玻璃拉門、玻璃背面：看小圖判斷的，最可能和實機不同
- 天車、爪子、線圈的細部，還有整個背面（含銘牌的內容）：沒有照片可對，照一般夾娃娃機的樣子做

故意和實機不一樣的：
- 機身彩繪、看板底圖是自己畫的泡泡圖案，沒有用原廠的卡通圖
- 獎品是自己做的六種圓球造型（橘貓、垂耳兔、小熊、青蛙、小豬、扭蛋）
- 遊戲裡的紅色瞄準光點、保夾 100 元、成功率、各台的爪子倍率和獎品大小，都是自己設的數字，不是原廠數據

## 資料夾
- `docs/index.html`：公開的遊戲，單一檔案（三台的模型和貼圖都包在裡面）。
  three.js 0.170.0 從 cdn.jsdelivr.net 載入，所以要連得到網路
- `blender/建模_二代.py`：三種尺寸共用的建模程式，每種尺寸的數字寫在檔頭的 `SIZES`
- `blender/出圖_F17Q.py`、`出圖_全系列.py`：出預覽圖
- `網頁遊戲/遊戲.html`：遊戲程式（樣板，改遊戲改這個）
- `網頁遊戲/匯出模型.py`、`烘看板.py`、`打包.py`：把模型變成遊戲資料，再包成一個檔
- `網頁遊戲/測試/`：用無畫面的 Chrome 自動玩整場的測試工具
- `驗算/`：模型外框和規格的比對

沒有放上來的：
- 模型檔（.blend）、預覽圖、貼圖：都可以用建模程式重新產生
- 參考照片：是別人的圖

## 自己重跑
需要 Blender 5.2、Python 3；測試另外要 Node 和 Chrome。
看板的中文字用「jf open 粉圓」字型（`~/Library/Fonts/_dl_huninn/jf-openhuninn-2.1.ttf`），
沒有的話會改用系統的 Arial Unicode。路徑照 macOS 寫的。

```
# 1. 建模型（產生 blender/飛絡力_F17Q.blend 等三個檔和 blender/textures/*.png）
cd blender
blender -b --factory-startup --python 建模_二代.py -- M
blender -b --factory-startup --python 建模_二代.py -- L
blender -b --factory-startup --python 建模_二代.py -- XL
cd ..

# 2. 匯出成遊戲資料
blender -b blender/飛絡力_F17Q.blend    -P 網頁遊戲/匯出模型.py -- 網頁遊戲/build/模型_M.json
blender -b blender/飛絡力_F09W_L.blend  -P 網頁遊戲/匯出模型.py -- 網頁遊戲/build/模型_L.json
blender -b blender/飛絡力_F03J_XL.blend -P 網頁遊戲/匯出模型.py -- 網頁遊戲/build/模型_XL.json
blender -b blender/飛絡力_F17Q.blend    -P 網頁遊戲/烘看板.py -- 網頁遊戲/build/tex
blender -b blender/飛絡力_F09W_L.blend  -P 網頁遊戲/烘看板.py -- 網頁遊戲/build/tex _L
blender -b blender/飛絡力_F03J_XL.blend -P 網頁遊戲/烘看板.py -- 網頁遊戲/build/tex _XL

# 3. 其他彩繪貼圖縮小轉成 jpg（下櫃三張高 560、控制箱面板 420×240、背板 256×256），
#    放進 網頁遊戲/build/tex/，檔名不變；然後打包
python3 -I 網頁遊戲/打包.py docs/index.html
```

## 測試
只用程式自動操作測過，真人的手感沒有系統性地試。
三種尺寸各跑過整場 30 次：都跑得完、會結算、沒有卡住、沒有獎品飛出機台。

```
python3 -m http.server 8817 --bind 127.0.0.1 --directory docs &
cd 網頁遊戲/測試 && node cdp.mjs "http://127.0.0.1:8817/index.html#size=L" t_full.js
```
