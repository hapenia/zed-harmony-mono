#!/usr/bin/env python3
"""
Zed Harmony Mono — interactive vertical offset tuner for CJK glyphs.

Shows Latin/CJK mixed lines rendered with the merged font; a slider moves the
CJK block vertically (in font units) in real time, with guide lines for the
Latin baseline / cap height. When you settle on a value, the tool prints the
corresponding `--ty-adjust` argument for scripts/merge_zed_harmony.py.

Usage:
    python3 scripts/adjust_ty_tool.py [--size 64]
"""

import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QLabel, QSlider, QPushButton, QVBoxLayout,
    QHBoxLayout, QWidget, QSpinBox, QComboBox,
)
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import Qt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

WEIGHTS = {
    "Regular": "ZedHarmonyMono-Regular.ttf",
    "Bold": "ZedHarmonyMono-Bold.ttf",
    "Italic": "ZedHarmonyMono-Italic.ttf",
    "Bold Italic": "ZedHarmonyMono-BoldItalic.ttf",
}

SAMPLE_LINES = [
    "Hello 你好世界 中英混排 0123456789",
    "const 数据 = new Map(); // 注释",
    "函数 计算(参数) { return 结果 }",
    "可交互项 你好世界 中国汉字测试",
]

UPEM = 1000
CAP_HEIGHT = 698          # Lilex cap height (units)
BASELINE = 0


class TunerWindow(QMainWindow):
    def __init__(self, size=64):
        super().__init__()
        self.size = size
        self.font_path = os.path.join(ROOT, WEIGHTS["Regular"])
        self.tt = TTFont(self.font_path)
        self.cmap = self.tt.getBestCmap()
        self.hmtx = self.tt["hmtx"]
        self.adjust = 0
        self.setWindowTitle("Zed Harmony Mono — 中文垂直偏移调节")
        self._build_ui()
        self.refresh()

    # ---- UI -----------------------------------------------------------
    def _build_ui(self):
        central = QWidget()
        root = QVBoxLayout(central)

        top = QHBoxLayout()
        top.addWidget(QLabel("字重:"))
        self.weight = QComboBox()
        self.weight.addItems(list(WEIGHTS))
        self.weight.currentTextChanged.connect(self._on_weight)
        top.addWidget(self.weight)
        top.addWidget(QLabel("  字号:"))
        self.size_box = QSpinBox()
        self.size_box.setRange(32, 120)
        self.size_box.setValue(self.size)
        self.size_box.valueChanged.connect(self._on_size)
        top.addWidget(self.size_box)
        top.addStretch(1)
        root.addLayout(top)

        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(1200, 420)
        root.addWidget(self.preview)

        mid = QHBoxLayout()
        mid.addWidget(QLabel("中文垂直偏移 (units):"))
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(-400, 400)
        self.slider.setSingleStep(5)
        self.slider.setValue(0)
        self.slider.valueChanged.connect(self._on_slider)
        mid.addWidget(self.slider)
        self.value_label = QLabel("0")
        self.value_label.setMinimumWidth(48)
        mid.addWidget(self.value_label)
        root.addLayout(mid)

        hint = QHBoxLayout()
        self.hint = QLabel("")
        self.hint.setStyleSheet("font-family: monospace;")
        hint.addWidget(self.hint)
        hint.addStretch(1)
        btn_reset = QPushButton("重置")
        btn_reset.clicked.connect(lambda: self.slider.setValue(0))
        hint.addWidget(btn_reset)
        btn_ok = QPushButton("确定此偏移")
        btn_ok.clicked.connect(self._on_confirm)
        hint.addWidget(btn_ok)
        root.addLayout(hint)

        note = QLabel(
            "参考线: 蓝=英文基线  绿=英文 cap 顶  红=中文字面框顶/底(随偏移移动)"
        )
        note.setStyleSheet("color: #666;")
        root.addWidget(note)
        self.setCentralWidget(central)

    # ---- handlers -------------------------------------------------------
    def _on_weight(self, name):
        self.font_path = os.path.join(ROOT, WEIGHTS[name])
        self.tt = TTFont(self.font_path)
        self.cmap = self.tt.getBestCmap()
        self.hmtx = self.tt["hmtx"]
        self.refresh()

    def _on_size(self, value):
        self.size = value
        self.refresh()

    def _on_slider(self, value):
        self.adjust = value
        self.value_label.setText(f"{value:+d}")
        self.refresh()

    def _on_confirm(self):
        v = self.adjust
        print(f"[adjust_ty_tool] 确认垂直偏移: {v:+d} units")
        print(f"[adjust_ty_tool] 重新生成命令示例:")
        print(
            f"    python3 scripts/merge_zed_harmony.py <latin.ttf> <cjk.ttf> "
            f"--scale 1.10 --ty-adjust {v}"
        )

    # ---- rendering ------------------------------------------------------
    def _is_cjk(self, ch):
        cp = ord(ch)
        g = self.cmap.get(cp)
        return g is not None and self.hmtx[g][0] > 600

    def refresh(self):
        size = self.size
        scale = size / UPEM
        # measure the CJK ink frame of a representative glyph (中) in units
        from fontTools.pens.boundsPen import BoundsPen
        cjk_g = self.cmap.get(0x4E2D)
        pen = BoundsPen(self.tt.getGlyphSet())
        self.tt.getGlyphSet()[cjk_g].draw(pen)
        cjk_top_u, cjk_bot_u = pen.bounds[3], pen.bounds[1]

        line_h = int(size * 1.45)
        W = 1200
        H = line_h * len(SAMPLE_LINES) + 30
        img = Image.new("RGB", (W, H), "white")
        d = ImageDraw.Draw(img)
        font = ImageFont.truetype(self.font_path, size)
        ascent, _ = font.getmetrics()

        for li, text in enumerate(SAMPLE_LINES):
            y = 10 + li * line_h
            x = 20
            for ch in text:
                g = self.cmap.get(ord(ch))
                adv = self.hmtx[g][0] * scale if g else 0
                if self._is_cjk(ch):
                    d.text((x, y + self.adjust * scale), ch, font=font, fill="black")
                else:
                    d.text((x, y), ch, font=font, fill="black")
                x += adv
            # guide lines for this line
            base = y + ascent
            cap_top = base - CAP_HEIGHT * scale
            cjk_top = base - cjk_top_u * scale - self.adjust * scale
            cjk_bot = base - cjk_bot_u * scale - self.adjust * scale
            d.line([(20, base), (W - 20, base)], fill=(59, 130, 246), width=2)
            d.line([(20, cap_top), (W - 20, cap_top)], fill=(34, 197, 94), width=1)
            d.line([(20, cjk_top), (W - 20, cjk_top)], fill=(220, 38, 38), width=1)
            d.line([(20, cjk_bot), (W - 20, cjk_bot)], fill=(220, 38, 38), width=1)

        # PIL -> QPixmap
        data = img.tobytes("raw", "RGB")
        qimg = QImage(data, img.width, img.height, img.width * 3, QImage.Format_RGB888)
        self.preview.setPixmap(QPixmap.fromImage(qimg).scaled(
            self.preview.width(), self.preview.height(),
            Qt.KeepAspectRatio, Qt.SmoothTransformation))

        self.hint.setText(
            f"ty_adjust = {self.adjust:+d}  (positive = 中文下移)   "
            f"≈ {self.adjust / 1000 * 100:+.1f}% em"
        )


def main():
    ap = argparse.ArgumentParser(description="Zed Harmony Mono CJK 垂直偏移调节器")
    ap.add_argument("--size", type=int, default=64, help="preview font size (px)")
    args = ap.parse_args()
    app = QApplication(sys.argv)
    win = TunerWindow(size=args.size)
    win.resize(1260, 620)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
