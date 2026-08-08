from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 640
base = Image.new('RGB', (W, H), (15, 23, 42))
d = ImageDraw.Draw(base)
for y in range(H):
    t = y / H
    col = (int(15 + 40 * t), int(23 + 30 * t), int(42 + 60 * t))
    d.line([(0, y), (W, y)], fill=col)
d.rectangle([0, 0, W, 6], fill=(59, 130, 246))

f_title = ImageFont.truetype('ZedHarmonyMono-Bold.ttf', 88)
f_sub = ImageFont.truetype('ZedHarmonyMono-Regular.ttf', 38)
f_r = ImageFont.truetype('ZedHarmonyMono-Regular.ttf', 50)
f_b = ImageFont.truetype('ZedHarmonyMono-Bold.ttf', 50)
f_i = ImageFont.truetype('ZedHarmonyMono-Italic.ttf', 50)
f_bi = ImageFont.truetype('ZedHarmonyMono-BoldItalic.ttf', 50)
f_meta = ImageFont.truetype('ZedHarmonyMono-Regular.ttf', 28)
f_code = ImageFont.truetype('ZedHarmonyMono-Regular.ttf', 34)

d.text((60, 45), 'Zed Harmony Mono', font=f_title, fill=(255, 255, 255))
d.text((60, 165), 'Latin / CJK strict 2:1 monospace', font=f_sub, fill=(148, 163, 184))

code_lines = [
    ('1', 'const 数据 = new Map(); // zh-en 2:1'),
    ('2', 'function 计算(参数) { return 结果 }'),
    ('3', '状态 = 就绪 && ready; // 中英混排'),
]
y = 235
for no, txt in code_lines:
    d.text((60, y), no.ljust(4), font=f_code, fill=(71, 85, 105))
    d.text((110, y), txt, font=f_code, fill=(148, 163, 184))
    y += 52

y = 400
for label, f, color in [
    ('Regular', f_r, (134, 239, 172)),
    ('Bold', f_b, (147, 197, 253)),
    ('Italic', f_i, (253, 186, 116)),
    ('Bold Italic', f_bi, (216, 180, 254)),
]:
    d.text((60, y), label.ljust(12), font=f, fill=color)
    lw = d.textlength(label.ljust(12), font=f)
    d.text((60 + lw, y), 'Hello 你好世界 0123456789', font=f, fill=(226, 232, 240))
    y += 60

d.text((60, H - 55),
       '2:1 (600/1200) · CJK 27,885 glyphs · 4 styles · MIT script / OFL-1.1 font',
       font=f_meta, fill=(100, 116, 139))
base.save('hero.png')
print('hero.png regenerated')
