# Third-Party Notices

Zed Harmony Mono is a merged monospaced typeface combining two source
typefaces. This document states their licenses, copyright holders, and how
their glyphs are used here.

## 1. Lilex (Latin script)

- **Copyright**: 2019 The Lilex Project Authors (https://github.com/mishamyrt/Lilex)
- **License**: SIL Open Font License, Version 1.1 (OFL-1.1)
- **Full license text**: `licenses/OFL-Lilex.txt`
- **Usage in this project**: Latin/Cyrillic/Greek glyphs are taken verbatim
  from Lilex as shipped in the Zed editor (`zed-industries/zed`,
  `assets/fonts/lilex/`). No modifications.
- **OFL obligation**: derived works must be licensed under OFL-1.1 — hence
  the project `LICENSE` is OFL-1.1. Reserved Font Name: "Lilex" is not used
  in the derived font name.

## 2. HarmonyOS Sans SC (CJK script)

- **Copyright**: 2021 Huawei Device Co., Ltd.
- **License**: HarmonyOS Sans Fonts License Agreement
- **Full license text**: `licenses/HarmonyOS-Sans-LICENSE.txt`
- **Usage in this project**: CJK glyphs are taken from the official
  HarmonyOS Sans SC variable font (VF 2.0) and/or static instances. Only
  **affine transformations** are applied to the outlines — uniform scale
  (1.10), translation (centering), and skew (synthesized italic) — exactly
  the transforms a renderer applies when displaying a font at a chosen size
  and slant. **No glyph design, stroke structure, or relative proportions
  were altered.**
- The resulting CJK glyphs are combined with Lilex into a new typeface
  (`Zed Harmony Mono`), distributed under OFL-1.1 as a work created by using
  HarmonyOS Sans Fonts (per Section 3 of the HarmonyOS Sans Fonts License
  Agreement).

## 3. Project license

- This repository (merge script and documentation): **MIT License** —
  `LICENSE`.
- The font files distributed in the Releases: **SIL Open Font License 1.1** —
  the OFL text is attached to each release alongside this notice and the
  upstream license texts.
