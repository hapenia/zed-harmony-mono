# Zed Harmony Mono

**[English](README.en.md) | 简体中文**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/hapenia/zed-harmony-mono)](https://github.com/hapenia/zed-harmony-mono/releases)
[![Styles](https://img.shields.io/badge/styles-4%20(Regular%2FBold%2FItalic%2FBold%20Italic)-green)]()
[![CJK](https://img.shields.io/badge/CJK-27885%20glyphs-yellow)]()
[![2:1](https://img.shields.io/badge/monospace-2%3A1%20(CN%2FLatin)-orange)]()

<p align="center">
  <img src="hero.png" alt="Zed Harmony Mono" width="100%">
</p>

英文部分使用 **Zed 编辑器内置默认字体**(Zed 中名为 `.ZedMono`,实际为 Lilex,取自 zed-industries/zed 仓库),中文部分使用 **HarmonyOS Sans SC**,合并为严格 **2:1 等宽**字体:中文 advance = 1200,英文 advance = 600(unitsPerEm = 1000)。

<p align="center">
  <img src="preview.png" alt="字体预览" width="100%">
</p>

## 特性

- **严格 2:1 等宽**:任意中文字符宽度恒为英文字符的两倍,代码对齐、表格排版整齐
- **英文与 Zed 编辑器默认字体逐像素一致**(同字号渲染像素差为 0)
- 中文字形等比缩放 1.10,视觉高度与拉丁协调,间距均匀
- 覆盖全部 HarmonyOS Sans SC 的 CJK 字符:GB2312/GBK 简体常用字、CJK 扩展 A、全角标点、假名、谚文等(27885 个码位)
- 保留英文原字体的全部字符、连字等

## 文件

| 文件 | 说明 |
|---|---|
| `scripts/merge_zed_harmony.py` | 合并脚本(自动测量指标,可复现字体) |
| `scripts/gen_hero.py` / `gen_preview.py` | 宣传图与预览图生成脚本 |
| `hero.png` / `preview.png` | 宣传图 / 渲染预览 |
| `THIRD_PARTY_NOTICES.md` | 两个源字体的许可声明 |
| `licenses/` | Lilex(OFL 1.1)、HarmonyOS Sans 许可证全文 |

**字体文件不在本仓库 git 跟踪**(体积大,经 GitHub Releases 分发),请在 [Releases](https://github.com/hapenia/zed-harmony-mono/releases) 下载 v1.0.1 或更新版本:

- `ZedHarmonyMono-Regular.ttf` — 常规(英文 Lilex Regular + 中文 VF wght 320)
- `ZedHarmonyMono-Bold.ttf` — 粗体(英文 Lilex Bold + 中文 HarmonyOS Bold)
- `ZedHarmonyMono-Italic.ttf` — 斜体(英文 Lilex Italic + 中文 VF wght 320 合成斜体)
- `ZedHarmonyMono-BoldItalic.ttf` — 粗斜体(英文 Lilex BoldItalic + 中文 VF wght 800 合成斜体)

Release 附件同时包含字体许可文件(LICENSE-OFL / THIRD_PARTY_NOTICES / 源字体许可)。

## 使用

安装字体后,在 Zed / 终端 / 编辑器中直接选择 **Zed Harmony Mono** 即可(Bold 为 **Zed Harmony Mono Bold**)。

```bash
mkdir -p ~/.local/share/fonts
# 先从 Release 下载字体文件
cp ZedHarmonyMono-Regular.ttf ZedHarmonyMono-Bold.ttf ~/.local/share/fonts/
fc-cache -f
```

## 重新生成

默认参数为等比缩放 `--scale 1.10`;中文源使用 HarmonyOS Sans SC **VF 2.0** 经 `fontTools.varLib.instancer` 提取的 **wght 320**(竖笔与 Lilex Regular 匹配):

```bash
# 1) 从 VF 提取固定字重(需先安装 fonttools)
python3 -m fontTools.varLib.instancer HarmonyOS_Sans_SC.ttf wght=320 \
    --output HarmonyOS_Sans_SC_w320.ttf

# 2) 合并(—— v1.0.1 起,VF 实例需加 --compat-fill 补齐缺失的 CJK 兼容字)
python3 scripts/merge_zed_harmony.py fonts/Lilex-Regular.ttf \
    HarmonyOS_Sans_SC_w320.ttf --compat-fill fonts/HarmonyOS_Sans_SC_Regular.ttf \
    --out ZedHarmonyMono-Regular.ttf --scale 1.10
python3 scripts/merge_zed_harmony.py fonts/Lilex-Bold.ttf \
    fonts/HarmonyOS_Sans_SC_Bold.ttf --out ZedHarmonyMono-Bold.ttf \
    --weight-name Bold --weight-class 700 --scale 1.10

# 3) 斜体(中文为合成斜体,错切角度自动取自 Lilex Italic 的 post.italicAngle)
python3 scripts/merge_zed_harmony.py fonts/Lilex-Italic.ttf \
    HarmonyOS_Sans_SC_w320.ttf --compat-fill fonts/HarmonyOS_Sans_SC_Regular.ttf \
    --out ZedHarmonyMono-Italic.ttf \
    --scale 1.10 --italic --weight-name Italic --weight-class 400
python3 scripts/merge_zed_harmony.py fonts/Lilex-BoldItalic.ttf \
    HarmonyOS_Sans_SC_w800.ttf --compat-fill fonts/HarmonyOS_Sans_SC_Bold.ttf \
    --out ZedHarmonyMono-BoldItalic.ttf \
    --scale 1.10 --italic --weight-name "Bold Italic" --weight-class 700
```

### 参数

- `--scale <float>`:手动指定中文等比缩放(默认自动,水平/垂直独立)
- `--compat-fill <ttf>`:从同族静态字重补齐 CJK 源(VF 实例)缺失的码位。HarmonyOS Sans SC **VF 裁剪了 CJK 兼容表意文字区(U+F900-U+FAFF)**,不补齐会导致 fontconfig 判定该面“不支持中文”并在排序中被其他字重抢占;脚本同时自动补拼音声调符 U+02C7/U+02C9 以维持 `zh-cn` 判定
- `--han-height-ratio <float>`:汉字 ink 高度相对大写高度的比例,默认 **1.20**
- `--han-gap <float>`:中文相邻字形间的视觉间距(units),默认 **320**(与英文 25% 比例一致;越大中文越疏、越小越密)
- `--ty-adjust <float>`:中文字形整体垂直偏移(font units,正值下移),默认 0
- 脚本自动测量英文单元宽与 cap height,中文宽度 = 2 × 单元宽;水平方向独立缩放以匹配英文视觉间距

### 交互式调节中文垂直位置

中文字面框相对英文偏上/偏下时,用内置工具交互式确定 `--ty-adjust` 值:

```bash
python3 scripts/adjust_ty_tool.py
```

窗口内拖动滑块实时预览(参考线:蓝=英文基线、绿=cap 顶、红=中文字面框顶/底),点"确定此偏移"后按提示把 `--ty-adjust <值>` 加进重新生成命令。

### 二分查找中文字重

中文与英文字重不协调时,用二分工具快速收敛到合适的 HarmonyOS VF wght:

```bash
python3 scripts/weight_tuner.py
```

英文固定为 Lilex Regular 作参考,中文用当前候选 wght 渲染;点"太细了/太粗了",工具自动折半区间,收敛后点"确定",按提示实例化对应 wght 并重跑合并脚本。

## 设计说明

- 英文单元宽 600(cap height 698),中文目标宽 1200(2 × 600)
- 中文以统一字面框锚点**等比缩放 1.10**,保留源字体设计位置,垂直对齐大写字母中线
- 全角开闭括号(`()【】《》` 等)按内侧间距定位:开括号贴右、闭括号贴左,内侧留白固定 120 units
- 斜体:中文为合成斜体,错切系数自动取自 Lilex Italic 的 `post.italicAngle`(-9.48°,k≈0.167),与英文斜体角度一致;斜切围绕**字面框锚点**进行(与非斜体相同),保留源字体逐字设计位置与字距,不做 ink 轮廓重居中
- 半角弯引号 `“”`(U+201C/201D)沿用英文原字形(半角),与 Zed 默认字体行为一致

## 来源说明

Zed 编辑器中 `.ZedMono` 内置字体实际为 **Lilex**(Zed 官方仓库 `zed-industries/zed` 的 `assets/fonts/lilex/`,OFL 1.1 许可)。本字体英文部分即取自该文件,保证与 Zed 编辑器内显示完全一致。

## 许可证

**本仓库(脚本与文档)**:[MIT License](LICENSE)。

**Release 中的字体文件**:以 [SIL Open Font License 1.1](https://github.com/hapenia/zed-harmony-mono/releases) 授权,许可文本随 Release 附件分发。

两个源字体的完整许可声明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md):

- **Lilex**(英文部分):SIL Open Font License 1.1 — 原样使用,未修改
- **HarmonyOS Sans SC**(中文部分):HarmonyOS Sans Fonts License Agreement(华为)。本项目仅对 CJK 字形应用了**仿射变换**(等比缩放 1.10、平移居中、斜体错切),未改动任何字形设计、笔画结构或相对比例——相当于渲染器按目标字号与斜体显示字体时的变换;合并结果作为"使用 HarmonyOS Sans Fonts 创作的作品"分发(见华为许可第 3 节)

衍生字体已重命名,不使用任何原字体保留名称。
