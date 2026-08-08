#!/usr/bin/env python3
"""
Zed Harmony Mono — binary-search weight tuner for CJK glyphs.

Renders a Latin/CJK mixed line: Latin always uses Lilex Regular (the fixed
reference), CJK uses a HarmonyOS Sans SC VF instance at the current candidate
wght. You answer "too thin / too thick" and the tool bisects the range until
the CJK weight matches the Latin visually. When satisfied, press "确定" and
the tool prints the wght to instance and feed to merge_zed_harmony.py.

Usage:
    python3 scripts/weight_tuner.py [--vf fonts/HarmonyOS_Sans_SC_VF.ttf]
"""

import argparse
import io
import os
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QWidget,
)
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import Qt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LATIN_FONT = os.path.join(ROOT, "fonts", "Lilex-Regular.ttf")

SAMPLE_LINES = [
    "Hello 你好世界 中英混排 0123456789",
    "可交互项 中国汉字 字重对比测试",
    "const 数据 = new Map(); // 注释",
]

# render the same sample lines at several sizes simultaneously, so the
# weight match can be judged across sizes
PREVIEW_SIZES = [32, 48, 64, 96]

# characters needed for the preview (used to subset the VF once at startup)
SUBSET_TEXT = "".join(SAMPLE_LINES) + "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+-*/=()[]{};:'\",.<>?!@#$%^&_~\\/|"

# initial bisection range (HarmonyOS VF wght axis is 40..900)
LO = 300
HI = 460
MIN_STEP = 5

CAP_HEIGHT = 698


class WeightTuner(QMainWindow):
    def __init__(self, vf_path, size=64):
        super().__init__()
        self.vf_path = vf_path
        self.size = size
        self.lo, self.hi = LO, HI
        self.cache = {}          # wght -> bytes of instanced subset font
        self.small_vf_bytes = self._subset_vf()
        self.setWindowTitle("Zed Harmony Mono — 中文字重二分查找")
        self._build_ui()
        self._update()

    def _subset_vf(self):
        """Once at startup: subset the VF to the preview characters,
        keeping the wght axis, so instancing later is near-instant."""
        from fontTools.subset import Options, Subsetter
        font = TTFont(self.vf_path)
        opts = Options()
        opts.ignore_missing_glyphs = True
        sub = Subsetter(opts)
        sub.populate(text=SUBSET_TEXT)
        sub.subset(font)
        buf = io.BytesIO()
        font.save(buf)
        return buf.getvalue()

    # ---- UI -----------------------------------------------------------
    def _build_ui(self):
        central = QWidget()
        root = QVBoxLayout(central)

        top = QHBoxLayout()
        top.addWidget(QLabel("字号:"))
        self.size_label = QLabel()
        top.addWidget(self.size_label)
        top.addStretch(1)
        root.addLayout(top)

        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(1200, 380)
        root.addWidget(self.preview)

        info = QLabel()
        info.setStyleSheet("font-family: monospace; font-size: 14px;")
        info.setAlignment(Qt.AlignCenter)
        self.info = info
        root.addWidget(info)

        btns = QHBoxLayout()
        b_thin = QPushButton("← 太细了(需要更粗)")
        b_thin.setStyleSheet("font-size: 16px; padding: 10px;")
        b_thin.clicked.connect(lambda: self._bisect("thin"))
        btns.addWidget(b_thin)

        b_ok = QPushButton("确定此字重")
        b_ok.setStyleSheet("font-size: 16px; padding: 10px; background: #22c55e;")
        b_ok.clicked.connect(self._confirm)
        btns.addWidget(b_ok)

        b_thick = QPushButton("太粗了(需要更细) →")
        b_thick.setStyleSheet("font-size: 16px; padding: 10px;")
        b_thick.clicked.connect(lambda: self._bisect("thick"))
        btns.addWidget(b_thick)
        root.addLayout(btns)

        note = QLabel(
            "操作: 观察预览中 中文 vs 英文 的字重 —— 点对应按钮, 工具自动二分收敛。"
            "参考: 竖笔宽度接近英文(l 竖笔)即字重匹配。"
        )
        note.setStyleSheet("color: #666;")
        root.addWidget(note)
        self.setCentralWidget(central)

    # ---- bisection ------------------------------------------------------
    @property
    def current(self):
        return (self.lo + self.hi) // 2

    def _bisect(self, direction):
        cur = self.current
        if direction == "thin":
            self.lo = cur          # too thin -> need heavier -> raise lo
        else:
            self.hi = cur          # too thick -> need lighter -> lower hi
        self._update()

    def _confirm(self):
        cur = self.current
        print(f"[weight_tuner] 确认中文 wght = {cur}")
        print(f"[weight_tuner] 重新生成命令:")
        print(f"    python3 -m fontTools.varLib.instancer fonts/HarmonyOS_Sans_SC_VF.ttf "
              f"wght={cur} --output fonts/HarmonyOS_Sans_SC_w{cur}.ttf")
        print(
            f"    python3 scripts/merge_zed_harmony.py fonts/Lilex-Regular.ttf "
            f"fonts/HarmonyOS_Sans_SC_w{cur}.ttf "
            f"--compat-fill fonts/HarmonyOS_Sans_SC_Regular.ttf "
            f"--out ZedHarmonyMono-Regular.ttf --scale 1.10 --ty-adjust 70"
        )

    # ---- rendering ------------------------------------------------------
    def _get_cjk_font(self, wght):
        if wght not in self.cache:
            font = TTFont(io.BytesIO(self.small_vf_bytes))
            font = instantiateVariableFont(font, {"wght": wght})
            buf = io.BytesIO()
            font.save(buf)
            self.cache[wght] = buf.getvalue()
        return self.cache[wght]

    def _update(self):
        cur = self.current
        lat_tt = TTFont(LATIN_FONT)
        lat_cmap = lat_tt.getBestCmap()
        lat_hmtx = lat_tt["hmtx"]

        # layout: for each preview size, render all sample lines
        blocks = []
        cjk_bytes = self._get_cjk_font(cur)
        for size in PREVIEW_SIZES:
            line_h = int(size * 1.55)
            lat_font = ImageFont.truetype(LATIN_FONT, size)
            cjk_font = ImageFont.truetype(io.BytesIO(cjk_bytes), size)
            blocks.append((size, line_h, lat_font, cjk_font))

        W = 1250
        H = sum(bh * len(SAMPLE_LINES) for _, bh, _, _ in blocks) + 20
        img = Image.new("RGB", (W, H), "white")
        d = ImageDraw.Draw(img)

        y = 10
        for size, line_h, lat_font, cjk_font in blocks:
            scale = size / 1000.0
            label_font = ImageFont.truetype(LATIN_FONT, 22)
            for li, text in enumerate(SAMPLE_LINES):
                yy = y + li * line_h
                if li == 0:
                    d.text((8, yy), f"{size}px", font=label_font, fill=(100, 116, 139))
                x = 90
                for ch in text:
                    cp = ord(ch)
                    lg = lat_cmap.get(cp)
                    if lg is not None and lat_hmtx[lg][0] == 600:
                        d.text((x, yy), ch, font=lat_font, fill="black")
                        x += 600 * scale
                    else:
                        d.text((x, yy), ch, font=cjk_font, fill="black")
                        x += 1200 * scale
            y += line_h * len(SAMPLE_LINES)

        data = img.tobytes("raw", "RGB")
        qimg = QImage(data, img.width, img.height, img.width * 3, QImage.Format_RGB888)
        self.preview.setPixmap(QPixmap.fromImage(qimg).scaled(
            self.preview.width(), self.preview.height(),
            Qt.KeepAspectRatio, Qt.SmoothTransformation))

        self.info.setText(
            f"候选 wght = {cur}   区间 [{self.lo}, {self.hi}]   "
            f"跨度 {self.hi - self.lo}   (字号 {PREVIEW_SIZES})"
        )
        self.size_label.setText("")

    def _is_cjk_cp(self, cp):
        return (0x3000 <= cp <= 0x303F or 0x4E00 <= cp <= 0x9FFF
                or 0xFF00 <= cp <= 0xFFEF)

    def _cjk_cmap(self):
        return set()


def main():
    ap = argparse.ArgumentParser(description="Zed Harmony Mono 中文字重二分查找")
    ap.add_argument("--vf", default=os.path.join(ROOT, "fonts", "HarmonyOS_Sans_SC_VF.ttf"))
    ap.add_argument("--size", type=int, default=64)
    args = ap.parse_args()
    app = QApplication(sys.argv)
    win = WeightTuner(args.vf, size=args.size)
    win.resize(1260, 560)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
