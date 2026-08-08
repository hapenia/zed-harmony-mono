from PIL import Image, ImageDraw, ImageFont

img = Image.new('RGB', (1600, 460), 'white')
d = ImageDraw.Draw(img)
f_h = ImageFont.truetype('ZedHarmonyMono-Bold.ttf', 58)
f_r = ImageFont.truetype('ZedHarmonyMono-Regular.ttf', 48)
f_b = ImageFont.truetype('ZedHarmonyMono-Bold.ttf', 48)
f_i = ImageFont.truetype('ZedHarmonyMono-Italic.ttf', 48)
f_bi = ImageFont.truetype('ZedHarmonyMono-BoldItalic.ttf', 48)

d.text((20, 12), 'Zed Harmony Mono', font=f_h, fill='#222')
d.text((20, 82), '[Regular]  Hello 你好世界 中英混排 0123456789', font=f_r, fill='black')
d.text((20, 145), '[Bold]     Hello 你好世界 中英混排 0123456789', font=f_b, fill='black')
d.text((20, 208), '[Italic]   Hello 你好世界 中英混排 0123456789', font=f_i, fill='black')
d.text((20, 271), '[Bold Italic] Hello 你好世界 中英混排 0123456789', font=f_bi, fill='black')
d.text((20, 340), 'const 数据 = new Map(); // 注释', font=f_r, fill='black')
d.text((20, 400), '标点:（内容）【内容】《内容》「内容」，。！？——', font=f_r, fill='black')
img.save('preview.png')
print('preview.png regenerated')
