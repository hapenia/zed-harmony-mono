# Zed Harmony Mono

**English | [简体中文](README.md)**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/hapenia/zed-harmony-mono)](https://github.com/hapenia/zed-harmony-mono/releases)
[![Styles](https://img.shields.io/badge/styles-4%20(Regular%2FBold%2FItalic%2FBold%20Italic)-green)]()
[![CJK](https://img.shields.io/badge/CJK-27885%20glyphs-yellow)]()
[![2:1](https://img.shields.io/badge/monospace-2%3A1%20(CN%2FLatin)-orange)]()

<p align="center">
  <img src="hero.png" alt="Zed Harmony Mono" width="100%">
</p>

A merged monospaced typeface: **Latin from Lilex** (the font Zed editor ships
as its built-in `.ZedMono`) and **CJK from HarmonyOS Sans SC**, with a strict
**2:1 width ratio** — CJK advance = 1200, Latin advance = 600 (unitsPerEm =
1000).

<p align="center">
  <img src="preview.png" alt="Font preview" width="100%">
</p>

## Features

- **Strict 2:1 monospace**: every CJK character is exactly twice the width of
  a Latin character — clean code alignment and tabular layout
- **Latin identical to the Zed editor's default font** (0 pixel difference at
  the same size)
- CJK glyphs uniformly scaled 1.10 — visually balanced height and even spacing
  against Latin
- Covers all HarmonyOS Sans SC CJK characters: GB2312/GBK simplified Chinese,
  CJK Ext A, full-width punctuation, kana, hangul, etc. (27,885 codepoints)
- All original Latin characters, ligatures, etc. preserved

## Files

| File | Description |
|---|---|
| `scripts/merge_zed_harmony.py` | Merge script (auto-measures metrics, reproducible) |
| `scripts/gen_hero.py` / `gen_preview.py` | Banner / preview image generators |
| `hero.png` / `preview.png` | Banner / rendering preview |
| `THIRD_PARTY_NOTICES.md` | License notices for both source typefaces |
| `licenses/` | Full license texts (Lilex OFL 1.1, HarmonyOS Sans) |

**Font files are not tracked in this repository** (too large; distributed via GitHub Releases) — download v1.0.1 or newer from the
[Releases](https://github.com/hapenia/zed-harmony-mono/releases) page:

- `ZedHarmonyMono-Regular.ttf` — Regular (Lilex Regular + CJK VF wght 320)
- `ZedHarmonyMono-Bold.ttf` — Bold (Lilex Bold + HarmonyOS Bold)
- `ZedHarmonyMono-Italic.ttf` — Italic (Lilex Italic + synthesized CJK italic)
- `ZedHarmonyMono-BoldItalic.ttf` — Bold Italic (Lilex BoldItalic + CJK VF wght 800)

Release assets also include the font license files (LICENSE-OFL /
THIRD_PARTY_NOTICES / upstream licenses).

## Usage

After installing, select **Zed Harmony Mono** in Zed / terminal / editor
(Bold is **Zed Harmony Mono Bold**).

```bash
mkdir -p ~/.local/share/fonts
# Download the font files from Releases first
cp ZedHarmonyMono-Regular.ttf ZedHarmonyMono-Bold.ttf ~/.local/share/fonts/
fc-cache -f
```

## Rebuilding

Default parameters: uniform scale `--scale 1.10`; CJK source is HarmonyOS
Sans SC **VF 2.0**, instanced to **wght 320** via
`fontTools.varLib.instancer` (stem width matches Lilex Regular):

```bash
# 1) Instance a fixed weight from the VF (requires fonttools)
python3 -m fontTools.varLib.instancer HarmonyOS_Sans_SC.ttf wght=320 \
    --output HarmonyOS_Sans_SC_w320.ttf

# 2) Merge (since v1.0.1, VF instances need --compat-fill to backfill
#    the CJK compatibility codepoints the VF drops)
python3 scripts/merge_zed_harmony.py fonts/Lilex-Regular.ttf \
    HarmonyOS_Sans_SC_w320.ttf --compat-fill fonts/HarmonyOS_Sans_SC_Regular.ttf \
    --out ZedHarmonyMono-Regular.ttf --scale 1.10
python3 scripts/merge_zed_harmony.py fonts/Lilex-Bold.ttf \
    fonts/HarmonyOS_Sans_SC_Bold.ttf --out ZedHarmonyMono-Bold.ttf \
    --weight-name Bold --weight-class 700 --scale 1.10

# 3) Italic (CJK italic is synthesized; skew auto-derived from Lilex Italic's
#    post.italicAngle)
python3 scripts/merge_zed_harmony.py fonts/Lilex-Italic.ttf \
    HarmonyOS_Sans_SC_w320.ttf --compat-fill fonts/HarmonyOS_Sans_SC_Regular.ttf \
    --out ZedHarmonyMono-Italic.ttf \
    --scale 1.10 --italic --weight-name Italic --weight-class 400
python3 scripts/merge_zed_harmony.py fonts/Lilex-BoldItalic.ttf \
    HarmonyOS_Sans_SC_w800.ttf --compat-fill fonts/HarmonyOS_Sans_SC_Bold.ttf \
    --out ZedHarmonyMono-BoldItalic.ttf \
    --scale 1.10 --italic --weight-name "Bold Italic" --weight-class 700
```

### Parameters

- `--scale <float>`: explicit uniform CJK scale (default: auto, independent x/y)
- `--compat-fill <ttf>`: backfill CJK codepoints missing from the CJK source
  (a VF instance) from a static weight of the same family. HarmonyOS Sans SC
  **VF drops the CJK Compatibility Ideographs block (U+F900-U+FAFF)**; without
  it fontconfig tags the face as “not supporting Chinese” and ranks it below
  any weight that does. The script also backfills pinyin tone marks
  U+02C7/U+02C9 to keep the `zh-cn` tag
- `--han-height-ratio <float>`: CJK ink height as multiple of cap height,
  default **1.20**
- `--han-gap <float>`: visual gap between CJK glyphs in units, default **320**
  (matches Latin's ~25% ratio; larger = looser)
- The script auto-measures the Latin unit width and cap height; CJK width is
  always 2 × unit width

## Design notes

- Latin unit width 600 (cap height 698); CJK target width 1200 (2 × 600)
- CJK glyphs are scaled 1.10 about a single em-box anchor (preserving the
  source design positions) and aligned to the cap-height midline
- Full-width brackets (`()【】《》` etc.) hug their inner side: opening
  brackets sit right, closing brackets sit left, with a fixed 120-unit inner gap
- Italic: CJK italic is synthesized with a skew auto-derived from Lilex
  Italic's `post.italicAngle` (-9.48°, k≈0.167), matching the Latin slant;
  the skew is applied about the **shared em-box anchor** (same as the
  non-italic path), preserving each glyph's source design position and the
  designer's inter-glyph spacing — no ink-AABB re-centring
- Half-width curly quotes `“”` (U+201C/201D) keep the Latin glyphs, matching
  Zed's default font behavior

## Upstream

Zed's built-in `.ZedMono` is **Lilex** (`zed-industries/zed`,
`assets/fonts/lilex/`, OFL 1.1). The Latin portion is taken verbatim from
that file, so it renders identically to Zed's default font.

## License

**This repository (script & docs)**: [MIT License](LICENSE).

**Font files in Releases**: licensed under the
[SIL Open Font License 1.1](https://github.com/hapenia/zed-harmony-mono/releases);
license texts ship with the release assets.

Full license statements for both source typefaces:
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

- **Lilex** (Latin): SIL Open Font License 1.1 — used verbatim, unmodified
- **HarmonyOS Sans SC** (CJK): HarmonyOS Sans Fonts License Agreement
  (Huawei). This project applies only **affine transformations** to the CJK
  glyphs (uniform scale 1.10, translation/centering, italic skew) — no glyph
  design, stroke structure, or proportions are altered, i.e. the same
  transforms a renderer applies when displaying a font at a chosen size and
  slant; the merged result is distributed as a work created by using
  HarmonyOS Sans Fonts (per Section 3 of the agreement)

The derived font is renamed and uses no reserved font names from the
upstream typefaces.
