# -*- coding: utf-8 -*-
"""飛絡力 F17Q（選物販賣機二代・標準台 M）建模：轉呼叫 建模_二代.py 做 M 尺寸。
用法：blender -b --factory-startup --python 建模_F17Q.py          （產出和以前一樣：飛絡力_F17Q.blend）
      blender -b --factory-startup --python 建模_F17Q.py -- 資料夾  （測試用：整份產出改放那個資料夾）
2026-12-23 起三種尺寸共用 建模_二代.py，尺寸表在那支程式檔頭的 SIZES；
改之前 M 專用的舊版備份在 ~/Backups/feiloli-f17q_20261223_二代前/。
"""
import os, sys, runpy

HERE = os.path.dirname(os.path.abspath(__file__))
extra = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
head = sys.argv[:sys.argv.index("--")] if "--" in sys.argv else sys.argv[:]
sys.argv = head + ["--", "M"] + extra[:1]
runpy.run_path(os.path.join(HERE, "建模_二代.py"), run_name="__main__")
