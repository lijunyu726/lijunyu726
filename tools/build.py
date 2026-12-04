"""生成主页头图 assets/header.svg，并导出 tools/glyphs.json。

文字全部转成路径（GitHub 用 <img> 显示 SVG，加载不了外部字体）；
图片用 base64 内嵌（同理，<img> 里的 SVG 不能引用外部文件）。
glyphs.json 是贡献日历卡片要用的字形（数字和固定标签），这样 tools/draw_calendar.py
在 GitHub Action 里只用标准库就能画，不用下载几十 MB 的字体。
素材来源和依赖见 AGENTS.md。
"""
import base64, io, json, os
from PIL import Image
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
FONTS = os.path.join(ROOT, "scratch", "fonts")
SEED = "/Volumes/S690/codes/adieu-site/website/assets/seed-big.webp"  # 官网的蒲公英种子（RGBA）

TAG = "平平淡淡"  # 主页简介：用户原话，和个人刊物 lijunyu.com.cn「关于」里的留言同一句、同一字体

PAPER, INK, MUTE = "#F3EFE7", "#1C1B19", "#77726A"
REDUCE = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


# ───────── 文字 → 路径 ─────────
_fonts = {}


def font(kind, wght):
    key = (kind, wght)
    if key not in _fonts:
        if kind == "XiaoWei":  # 站酷小薇，静态字体
            _fonts[key] = TTFont(os.path.join(FONTS, "ZCOOLXiaoWei-Regular.ttf"))
        else:
            vf = TTFont(os.path.join(FONTS, f"Noto{kind}SC-VF.ttf"))
            _fonts[key] = instantiateVariableFont(vf, {"wght": wght})
    return _fonts[key]


def text(s, x, y, size, fill, kind="Sans", wght=400, anchor="start", track=0):
    f = font(kind, wght)
    cmap, gs, hmtx = f.getBestCmap(), f.getGlyphSet(), f["hmtx"]
    k = size / f["head"].unitsPerEm
    names = [cmap.get(ord(c), ".notdef") for c in s]
    width = sum(hmtx[n][0] * k + track for n in names) - track
    cx = x - (width if anchor == "end" else width / 2 if anchor == "middle" else 0)
    d = []
    for n in names:
        pen = SVGPathPen(gs)
        gs[n].draw(TransformPen(pen, (k, 0, 0, -k, cx, y)))
        if pen.getCommands():
            d.append(pen.getCommands())
        cx += hmtx[n][0] * k + track
    return f'<path fill="{fill}" d="{"".join(d)}"/>'


# ───────── 图片 ─────────
def uri(img, fmt="JPEG", q=70):
    buf = io.BytesIO()
    if fmt == "JPEG":
        img.convert("RGB").save(buf, "JPEG", quality=q, optimize=True, progressive=True)
    else:
        img.save(buf, "PNG", optimize=True)
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(buf.getvalue()).decode()


def svg(w, h, css, defs, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{title}"><title>{title}</title><style>{css}{REDUCE}</style>'
            f'<defs>{defs}</defs>{body}</svg>')


def write(name, s):
    p = os.path.join(ASSETS, name)
    with open(p, "w") as f:
        f.write(s)
    print(f"{name}  {os.path.getsize(p) / 1024:.0f} KB")


# ───────── 头图：名字 + 一句话，右侧几粒蒲公英种子飘过 ─────────
def header():
    im = Image.open(SEED)
    im = im.resize((round(im.width * 200 / im.height), 200), Image.LANCZOS)
    # 白色冠毛在纸色上看不见：保留透明度，颜色压成暖灰
    r, g, b, a = im.split()
    tint = Image.new("RGBA", im.size, (120, 110, 96, 255))
    tint.putalpha(a)
    seed = uri(tint, "PNG")
    w, h = im.size
    css, seeds = "", ""
    # (起点 x, y, 缩放, 周期, 延迟)
    spec = [(760, 50, .55, 14, 0), (880, 80, .75, 17, -6), (1000, 40, .45, 12, -3),
            (1080, 110, .65, 15, -10), (1180, 50, .5, 13, -8)]
    for i, (x, y, s, d, dl) in enumerate(spec):
        css += (f"@keyframes s{i}{{0%{{transform:translate(0,0) rotate(-8deg);opacity:0}}"
                f"10%,85%{{opacity:1}}50%{{transform:translate(120px,-30px) rotate(6deg)}}"
                f"100%{{transform:translate(240px,-90px) rotate(-4deg);opacity:0}}}}"
                f".s{i}{{transform-box:fill-box;transform-origin:center;animation:s{i} {d}s ease-in-out {dl}s infinite}}")
        seeds += (f'<g transform="translate({x} {y}) scale({s})"><image class="s{i}" href="{seed}" '
                  f'width="{w}" height="{h}"/></g>')
    body = (f'<rect width="1300" height="260" fill="{PAPER}"/>{seeds}'
            + text("ljy", 60, 130, 88, INK, "Serif", 500)
            + text(TAG, 64, 184, 30, INK, "XiaoWei", track=9)  # 字距 0.3em，同刊物
            + f'<rect x="62" y="213" width="1176" height="1" fill="{INK}"/>'
            + text("lijunyu.com.cn", 62, 242, 16, MUTE))
    write("header.svg", svg(1300, 260, css, "", body, f"ljy · {TAG}"))


# ───────── 日历卡片用的字形表 ─────────
# 键是样式名；每个样式记 em 大小、每个字的前进宽度和 em 坐标下的路径（y 向下）
GLYPH_STYLES = {
    "num":   ("Serif", 600, "0123456789"),
    "label": ("Sans", 400, "0123456789.—·次贡献提交天有动静最长连续每一个点是月 "),
}


def glyph_table():
    out = {}
    for name, (kind, wght, chars) in GLYPH_STYLES.items():
        f = font(kind, wght)
        cmap, gs, hmtx, em = f.getBestCmap(), f.getGlyphSet(), f["hmtx"], f["head"].unitsPerEm
        table = {}
        for c in dict.fromkeys(chars):
            n = cmap.get(ord(c), ".notdef")
            pen = SVGPathPen(gs)
            gs[n].draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))
            table[c] = [hmtx[n][0], pen.getCommands()]
        out[name] = {"em": em, "glyphs": table}
    p = os.path.join(ROOT, "tools", "glyphs.json")
    with open(p, "w") as fp:
        json.dump(out, fp, ensure_ascii=False, separators=(",", ":"))
    print(f"glyphs.json  {os.path.getsize(p) / 1024:.0f} KB")


if __name__ == "__main__":
    os.makedirs(ASSETS, exist_ok=True)
    header()
    glyph_table()
