"""生成主页头图 assets/header.svg，并导出 tools/glyphs.json。

文字全部转成路径（GitHub 用 <img> 显示 SVG，加载不了外部字体）；
山景由 SVG 路径和滤镜绘制。
glyphs.json 是贡献日历卡片要用的字形（数字和固定标签），这样 tools/draw_calendar.py
在 GitHub Action 里只用标准库就能画，不用下载几十 MB 的字体。
素材来源和依赖见 AGENTS.md。
"""
import json, math, os, random
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
FONTS = os.path.join(ROOT, "scratch", "fonts")
TAG = "平平淡淡"  # 主页简介：用户原话，和个人刊物 lijunyu.com.cn「关于」里的留言同一句、同一字体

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


def svg(w, h, css, defs, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{title}"><title>{title}</title><style>{css}{REDUCE}</style>'
            f'<defs>{defs}</defs>{body}</svg>')


def write(name, s):
    p = os.path.join(ASSETS, name)
    with open(p, "w") as f:
        f.write(s)
    print(f"{name}  {os.path.getsize(p) / 1024:.0f} KB")


def header():
    """固定随机种子，让三层山峦的墨色边缘可重复生成。"""
    rng = random.Random(7)
    defs = """<filter id="wash" x="-10%" y="-40%" width="120%" height="180%"><feTurbulence type="fractalNoise" baseFrequency=".024 .075" numOctaves="5" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="32" xChannelSelector="R" yChannelSelector="G"/></filter>
    <filter id="grain"><feTurbulence baseFrequency=".45" numOctaves="3" stitchTiles="stitch"/></filter>"""
    paper = '<rect width="100%" height="100%" fill="#f7f6ef"/><rect width="100%" height="100%" filter="url(#grain)" opacity=".105"/>'
    art = paper + '<circle cx="1014" cy="80" r="32" fill="#b6412c"/>'
    for i, (base, peaks) in enumerate(
        [
            (209, [(590, 71, 80), (772, 150, 72), (907, 92, 51), (1160, 157, 87), (1280, 90, 53)]),
            (238, [(535, 48, 73), (670, 112, 70), (868, 95, 95), (1126, 115, 79), (1298, 189, 75)]),
            (283, [(570, 77, 79), (707, 64, 78), (991, 90, 64), (1210, 135, 75), (1340, 148, 64)]),
        ]
    ):
        defs += f'<linearGradient id="g{i}" x2="0" y2="1"><stop stop-color="#172521" stop-opacity="{[0.32, 0.56, 0.94][i]}"/><stop offset="1" stop-color="#a5aca2" stop-opacity="0"/></linearGradient>'

        def height(x):
            return (
                base
                - sum(h * math.exp(-(((x - a) / w) ** 2)) for a, h, w in peaks)
                + sum(11 / j * math.sin(x * j * 0.041 + i * 7 + j * j) for j in [1, 2, 4, 9, 19])
            )

        art += '<g filter="url(#wash)">'
        for k in range(5):
            pts = " ".join(f"{x},{height(x) + rng.uniform(-3, 3) + k * 3:.1f}" for x in range(380, 1341, 3))
            art += f'<path d="M{pts} L1340 312H380Z" fill="url(#g{i})" opacity=".33"/>'
        art += "</g>"
    for x, y, s in [(488, 98, 0.9), (515, 83, 0.6), (534, 89, 0.44)]:
        art += f'<path transform="translate({x} {y}) scale({s})" d="M-14 -5Q-5 -5 0 0Q5 -9 16 -10Q5 -6 0 4Q-6 -3 -14 -5" fill="#343830"/>'
    art += text(TAG, 57, 143, 80, "#222522", "XiaoWei", 600, track=5)
    art += text("ljy", 65, 207, 38, "#313831", "Serif", 600)
    art += text("lijunyu.com.cn", 144, 206, 22, "#555951", "Serif", 600)
    write("header.svg", svg(1300, 260, "", defs, art, f"ljy · {TAG}"))


# ───────── 日历卡片用的字形表 ─────────
# 键是样式名；每个样式记 em 大小、每个字的前进宽度和 em 坐标下的路径（y 向下）
GLYPH_STYLES = {
    "num":   ("Serif", 600, "0123456789"),
    "label": ("Sans", 400, "0123456789.至次贡献提交天活跃最长连续月 "),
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
