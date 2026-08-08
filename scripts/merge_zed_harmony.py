#!/usr/bin/env python3
"""
Zed Harmony Mono — merge Zed Mono (Latin etc.) with HarmonyOS Sans SC (CJK).

Strategy:
  * Base font: Zed Mono (all glyphs kept as-is, unit advance width = UNIT).
  * CJK glyphs copied from HarmonyOS Sans SC, scaled by SCALE around their own
    center, then centered horizontally in HAN_WIDTH (= 2 * UNIT) and vertically
    at CENTER_Y (half of Zed Mono's cap height), so CJK is strictly 2:1
    monospaced against Latin.
  * All CJK codepoints not present in Zed Mono are added with advance HAN_WIDTH
    (strict 2:1 for full-width punctuation too).

Usage:
  python3 merge_zed_harmony.py [--scale 0.80] [--out OUT.ttf]
                               ZED.ttf HARMONY.ttf
"""

import argparse
import copy
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.misc.transform import Transform

# CJK / full-width codepoint ranges that must become strictly 2 units wide.
CJK_RANGES = [
    (0x2E80, 0x2EFF),  # CJK Radicals Supplement
    (0x3000, 0x30FF),  # CJK Symbols & Punctuation, Katakana
    (0x31C0, 0x31EF),  # CJK Strokes
    (0x3200, 0x33FF),  # Enclosed CJK, CJK Compatibility
    (0x3400, 0x4DBF),  # CJK Ext A
    (0x4E00, 0x9FFF),  # CJK Unified Ideographs
    (0xF900, 0xFAFF),  # CJK Compatibility Ideographs
    (0xFE30, 0xFE4F),  # CJK Compatibility Forms
    (0xFF00, 0xFFEF),  # Halfwidth & Fullwidth Forms
    (0x1F200, 0x1F2FF),  # Enclosed Ideographic Supplement
    (0x20000, 0x2FA1F),  # CJK Ext B..I
]


# Full-width opening brackets: inner whitespace is on the right side.
OPEN_BRACKETS = {
    0xFF08, 0x3010, 0x300A, 0x300C, 0x300E, 0xFF3B, 0xFF5B, 0x3008,
    0x3014, 0x3016, 0x3018, 0x301A, 0xFF62, 0x2329, 0x300A, 0xFE59,
}
# Mandarin pinyin tone marks. fontconfig's zh_cn.orth starts with these two
# codepoints (CARON U+02C7, MACRON U+02C9): without both, fontconfig refuses
# to tag the font as zh-cn (it may still tag zh-tw via the compatibility
# ideographs), which ranks the face below any weight that covers them.
PINYIN_TONES = (0x02C7, 0x02C9)


# Full-width closing brackets: inner whitespace is on the left side.
CLOSE_BRACKETS = {
    0xFF09, 0x3011, 0x300B, 0x300D, 0x300F, 0xFF3D, 0xFF5D, 0x3009,
    0x3015, 0x3017, 0x3019, 0x301B, 0xFF63, 0x232A, 0xFE5A,
}

# Gap (in font units) between a bracket and the glyph it encloses.
INNER_GAP = 120.0


def in_cjk(cp: int) -> bool:
    return any(a <= cp <= b for a, b in CJK_RANGES)


def is_han_text(cp: int) -> bool:
    """True for CJK ideograph blocks (characters, not punctuation/symbols)."""
    return (0x3400 <= cp <= 0x4DBF or 0x4E00 <= cp <= 0x9FFF
            or 0xF900 <= cp <= 0xFAFF or 0x20000 <= cp <= 0x2FA1F)


class RenamePen:
    """Wraps a pen, rewriting component glyph names through a mapping."""

    def __init__(self, pen, mapping):
        self._pen = pen
        self._mapping = mapping

    def addComponent(self, glyphName, transformation, identifier=None):
        self._pen.addComponent(
            self._mapping.get(glyphName, glyphName), transformation, identifier
        )

    def __getattr__(self, name):
        return getattr(self._pen, name)


def collect_dependencies(glyf, names):
    """BFS over composite components starting from `names`."""
    seen = set()
    stack = list(names)
    while stack:
        n = stack.pop()
        if n in seen or n not in glyf.glyphs:
            continue
        seen.add(n)
        g = glyf.glyphs[n]
        if hasattr(g, "data"):
            g.expand(glyf)
        if g.isComposite():
            for comp in g.components:
                stack.append(comp.glyphName)
    return seen


def make_rename_map(dst_glyf, src_names):
    """Map source glyph names to target names, appending '.hm' on collision."""
    mapping = {}
    for n in src_names:
        if n not in dst_glyf.glyphs:
            mapping[n] = n
        else:
            base, i = n, 1
            while f"{base}.hm{i}" in dst_glyf.glyphs:
                i += 1
            mapping[n] = f"{base}.hm{i}"
    return mapping


def copy_glyph_tree(src_font, dst_font, src_names, mapping):
    """Deep-copy glyphs + hmtx entries, rewriting component refs via mapping."""
    src_glyf, dst_glyf = src_font["glyf"], dst_font["glyf"]
    src_hmtx, dst_hmtx = src_font["hmtx"], dst_font["hmtx"]
    for src_name in src_names:
        dst_name = mapping[src_name]
        if dst_name in dst_glyf.glyphs:
            continue
        g = copy.deepcopy(src_glyf.glyphs[src_name])
        if hasattr(g, "data"):
            g.expand(src_glyf)
        if g.isComposite():
            for comp in g.components:
                comp.glyphName = mapping.get(comp.glyphName, comp.glyphName)
        dst_glyf.glyphs[dst_name] = g
        dst_hmtx[dst_name] = src_hmtx[src_name]
    return dst_glyf, dst_hmtx


def fill_compat_codepoints(harmony_font, fill_path):
    """Copy CJK codepoints missing from the CJK source (harmony_font) from a
    static weight of the same family.

    VF builds (and their instancer output) often drop the CJK Compatibility
    Ideographs block (U+F900-U+FAFF). fontconfig uses those codepoints when
    deciding whether a font supports Chinese, so a weight missing them is
    ranked below one that has them — a subtle bug where every plain-text
    request matches the Bold face. Filling them from any static weight of
    the same family fixes the ranking without affecting design (the copied
    glyphs go through the same scale/centre transform as all other CJK).
    """
    fill = TTFont(fill_path)
    harm_cmap = harmony_font.getBestCmap()
    fill_cmap = fill.getBestCmap()
    missing = sorted(cp for cp in fill_cmap
                     if cp not in harm_cmap and in_cjk(cp))
    if not missing:
        print(f"--compat-fill: nothing to fill")
        return
    print(f"--compat-fill: filling {len(missing)} codepoints from {fill_path}")
    names = [fill_cmap[cp] for cp in missing]
    deps = collect_dependencies(fill["glyf"], names)
    mapping = make_rename_map(harmony_font["glyf"], deps)
    copy_glyph_tree(fill, harmony_font, deps, mapping)
    # VF instances carry a vmtx table; getGlyphSet() reads vertical metrics
    # from it, so copied glyphs must have entries there too.
    if "vmtx" in harmony_font and "vmtx" in fill:
        for src_name in deps:
            dst_name = mapping[src_name]
            if dst_name not in harmony_font["vmtx"].metrics:
                harmony_font["vmtx"].metrics[dst_name] = fill["vmtx"].metrics[src_name]
    for table in harmony_font["cmap"].tables:
        if table.format in (4, 12):
            for cp in missing:
                table.cmap[cp] = mapping[fill_cmap[cp]]
    print(f"--compat-fill: added {len(missing)} codepoints")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("zed", help="Zed Mono .ttf")
    ap.add_argument("harmony", help="HarmonyOS Sans SC .ttf")
    ap.add_argument("--scale", type=float, default=None,
                    help="scale factor for CJK outlines (default: auto)")
    ap.add_argument("--han-height-ratio", type=float, default=1.20,
                    help="CJK ink height as multiple of cap height "
                         "(default 1.20)")
    ap.add_argument("--han-gap", type=float, default=320,
                    help="target visual gap between CJK glyphs in units "
                         "(default 320 = same ratio as Latin inter-letter gap)")
    ap.add_argument("--ty-adjust", type=float, default=0.0,
                    help="extra vertical offset (font units) applied to all CJK "
                         "glyphs; positive moves them down (default 0)")
    ap.add_argument("--italic", action="store_true",
                    help="synthesize CJK italic (skew matching the Latin "
                         "font's italic angle)")
    ap.add_argument("--skew", type=float, default=None,
                    help="explicit skew factor (x offset per y unit); "
                         "default derived from post.italicAngle of the Latin font")
    ap.add_argument("--out", default="ZedHarmonyMono-Regular.ttf")
    ap.add_argument("--compat-fill", metavar="TTF", default=None,
                    help="static font of the same family to fill CJK "
                         "codepoints missing from the CJK source. VF "
                         "instances often drop the CJK Compatibility "
                         "Ideographs block (U+F900-U+FAFF), which makes "
                         "fontconfig treat the font as not supporting "
                         "Chinese and rank it below any weight that does")
    ap.add_argument("--weight-name", default="Regular",
                    help="subfamily name, e.g. Regular / Bold")
    ap.add_argument("--weight-class", type=int, default=400)
    args = ap.parse_args()

    fz = TTFont(args.zed)
    fh = TTFont(args.harmony)
    if args.compat_fill:
        fill_compat_codepoints(fh, args.compat_fill)
    harm_cmap = fh.getBestCmap()
    # drop vertical metrics if present (horizontal-only merged font)
    for tag in ("vmtx", "vhea"):
        if tag in fz:
            del fz[tag]

    # ---- measure Zed/Lilex metrics --------------------------------------
    upm = fz["head"].unitsPerEm
    assert upm == 1000, f"expected 1000 UPM, got {upm}"
    zed_cmap = fz.getBestCmap()
    zed_set = fz.getGlyphSet()

    def bounds_of(font, gname):
        pen = BoundsPen(font.getGlyphSet())
        font.getGlyphSet()[gname].draw(pen)
        return pen.bounds

    cap = bounds_of(fz, zed_cmap[ord("H")])
    cap_height = cap[3]
    unit = fz["hmtx"][zed_cmap[ord("A")]][0]
    han_width = 2 * unit
    center_y = cap_height / 2.0
    print(f"Latin: unit={unit} cap_height={cap_height} han_width={han_width}")

    # default scale: make CJK ink height ≈ cap_height * han_height_ratio
    han_height_ratio = args.han_height_ratio
    sample = [harm_cmap.get(cp) for cp in (0x4E2D, 0x6587, 0x6C49, 0x5B57, 0x56FD)]
    ink_ws, ink_hs, ink_cys = [], [], []
    for g in sample:
        if g is None:
            continue
        b = bounds_of(fh, g)
        if b:
            ink_ws.append(b[2] - b[0])
            ink_hs.append(b[3] - b[1])
            ink_cys.append((b[1] + b[3]) / 2.0)
    han_ink_w = sum(ink_ws) / len(ink_ws)
    han_ink_h = sum(ink_hs) / len(ink_hs)
    avg_cy0 = sum(ink_cys) / len(ink_cys)
    auto_scale = han_height_ratio * cap_height / han_ink_h
    print(f"CJK sample ink w={han_ink_w:.0f} h={han_ink_h:.0f} avg_cy0={avg_cy0:.0f}"
          f" -> auto scale={auto_scale:.3f}")

    # ---- select codepoints to copy ------------------------------------
    to_add = [cp for cp in harm_cmap if cp not in zed_cmap
              and (in_cjk(cp) or cp in PINYIN_TONES)]
    # Always include U+3000 (ideographic space) even if zed lacks it.
    to_add = sorted(set(to_add))
    print(f"codepoints to add: {len(to_add)}")

    top_names = [harm_cmap[cp] for cp in to_add]
    deps = collect_dependencies(fh["glyf"], top_names)
    all_names = deps  # includes top_names
    print(f"glyphs to copy: {len(all_names)}")

    # ---- rename + copy glyph tree -------------------------------------
    mapping = make_rename_map(fz["glyf"], all_names)
    copy_glyph_tree(fh, fz, all_names, mapping)

    dst_glyf = fz["glyf"]
    dst_hmtx = fz["hmtx"]
    dst_set = fz.getGlyphSet()

    # ---- transform each top-level CJK glyph: scale + center -----------
    if args.scale is not None:
        scale_x = scale_y = args.scale
    else:
        scale_y = auto_scale
        # horizontal scale: fit CJK ink width so inter-character gap
        # matches Latin visual spacing (~han_gap units in a 2-unit cell)
        scale_x = (han_width - args.han_gap) / han_ink_w
    print(f"using scale_x={scale_x:.3f} scale_y={scale_y:.3f}")
    # Italic: skew CJK glyphs with the same angle as the Latin italic.
    if args.italic:
        import math
        if args.skew is not None:
            k = args.skew
        else:
            angle = getattr(fz["post"], "italicAngle", 0.0)
            k = math.tan(math.radians(-angle))
        print(f"italic skew k={k:.4f} (angle {-math.degrees(math.atan(k)):.2f} deg)")
    else:
        k = 0.0
    # Use a single shared anchor (the CJK em-box centre, approximated by the
    # average ink centre) for ALL glyphs, instead of per-glyph AABB centres.
    # This preserves each glyph's design position inside its em box, so
    # vertical alignment matches the source font's design (no per-glyph drift).
    anchor_x = 500.0
    anchor_y = avg_cy0
    tx = han_width / 2.0 - anchor_x * scale_x
    ty = center_y - anchor_y * scale_y + args.ty_adjust
    print(f"anchor=({anchor_x:.0f},{anchor_y:.0f}) tx={tx:.1f} ty={ty:.1f} "
          f"(ty_adjust={args.ty_adjust:+.1f})")
    transformed = 0
    for cp in to_add:
        src_name = harm_cmap[cp]
        dst_name = mapping[src_name]
        b = bounds_of(fh, src_name)
        if b is None:  # blank glyph (e.g. U+3000)
            dst_hmtx[dst_name] = (han_width, 0)
            continue
        xmin, ymin, xmax, ymax = b
        cx0, cy0 = (xmin + xmax) / 2.0, (ymin + ymax) / 2.0
        # Per-glyph defaults; the pinyin branch overrides width/transform.
        scx, scy, dx, dy, w = scale_x, scale_y, 0.0, 0.0, han_width
        if cp in PINYIN_TONES:
            # Pinyin tone marks: copy as-is (no scale/centre), keep the
            # narrow Latin advance so they behave like diacritics.
            scx, scy, dx, dy, w = 1.0, 1.0, 0.0, 0.0, unit
            recentre = False
        elif cp in OPEN_BRACKETS or cp in CLOSE_BRACKETS:
            # Brackets hug their inner side (opening right, closing left).
            if k:
                if cp in OPEN_BRACKETS:
                    dx = (han_width - INNER_GAP - xmax * scale_x
                          - k * (ymax * scale_y + ty))
                else:
                    dx = (INNER_GAP - xmin * scale_x
                          - k * (ymin * scale_y + ty))
            else:
                if cp in OPEN_BRACKETS:
                    dx = han_width - INNER_GAP - xmax * scale_x
                else:
                    dx = INNER_GAP - xmin * scale_x
            recentre = False
        elif k and is_han_text(cp):
            # Italic ideographs: skew around the SAME shared em-box anchor
            # as the non-italic path (dx = tx). We must NOT re-centre by the
            # glyph's ink AABB — the source font's per-glyph design position
            # (and therefore the designer's inter-glyph spacing) is baked
            # into the em-box offsets, and re-centring erases it.
            dx = tx
            recentre = False
        else:
            # Ideographs (non-italic) and CJK punctuation/symbols keep their
            # source design position (em-box anchor), so punctuation stays
            # off-centre in its cell as designed (，。、！？ etc.).
            dx = tx
            recentre = False
        pen = TTGlyphPen(dst_set)
        if k:
            # fontTools Transform.transformPoint computes
            #   x' = xx*x + yx*y + dx ;  y' = xy*x + yy*y + dy
            # So the y-skew (top leans right: x depends on y) goes into the
            # `yx` field; putting it in `xy` would shear along x instead.
            xform = Transform(scx, 0, k * scy, scy,
                              dx + k * dy, dy)
        else:
            xform = Transform(scx, 0, 0, scy, dx, dy)
        dst_set[src_name].draw(TransformPen(RenamePen(pen, mapping), xform))
        new_g = pen.glyph()
        dst_glyf.glyphs[dst_name] = new_g
        # lsb: for re-centred glyphs (italic ideographs) centre the rendered
        # outline in the cell; otherwise lsb = the pen-output outline's true
        # xMin so the rendered position equals the outline position (no
        # drift) — keeping off-centre punctuation, brackets and 卜 put.
        if recentre and not new_g.isComposite() and hasattr(new_g, "coordinates") and len(new_g.coordinates):
            xs = [p[0] for p in new_g.coordinates]
            lo, hi = min(xs), max(xs)
            new_lsb = round(han_width / 2.0 - (hi - lo) / 2.0)
        elif not new_g.isComposite() and hasattr(new_g, "coordinates") and len(new_g.coordinates):
            new_lsb = round(min(p[0] for p in new_g.coordinates))
        else:
            new_lsb = round(xmin * scx + k * (ymin * scy + dy) + dx)
        dst_hmtx[dst_name] = (w, new_lsb)
        transformed += 1
    print(f"transformed glyphs: {transformed}")

    # ---- update cmap ----------------------------------------------------
    for table in fz["cmap"].tables:
        if table.format == 12:
            for cp in to_add:
                table.cmap[cp] = mapping[harm_cmap[cp]]
        elif table.format == 4:
            for cp in to_add:
                if cp <= 0xFFFF:
                    table.cmap[cp] = mapping[harm_cmap[cp]]

    # ---- update name table ----------------------------------------------
    fam = "Zed Harmony Mono"
    sub = args.weight_name
    full = f"{fam} {sub}" if sub != "Regular" else fam
    ps = f"ZedHarmonyMono-{sub.replace(' ', '')}"
    unique = f"{full}; {fz['name'].getDebugName(5)} + HarmonyOS Sans SC"
    name_ids = {
        1: fam, 2: sub, 3: unique, 4: full, 6: ps,
        16: fam, 17: sub, 21: fam, 22: sub,
    }
    name = fz["name"]
    for nid, val in name_ids.items():
        for rec in name.names:
            if rec.nameID == nid:
                rec.string = val.encode("utf-16-be") if rec.isUnicode() else val

    # ---- update hhea / glyph order / maxp --------------------------------
    fz.setGlyphOrder(fz.getGlyphOrder() + sorted(set(mapping.values())))
    fz["maxp"].numGlyphs = len(fz.getGlyphOrder())
    fz["hhea"].numberOfHMetrics = len(dst_hmtx.metrics)

    # ---- update OS/2 -----------------------------------------------------
    os2 = fz["OS/2"]
    os2.usWeightClass = args.weight_class
    os2.usFirstCharIndex = min(zed_cmap.keys() | set(to_add))
    os2.usLastCharIndex = max(zed_cmap.keys() | set(to_add))

    fz.save(args.out)
    print(f"saved: {args.out}")


if __name__ == "__main__":
    main()
