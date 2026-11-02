"""生成主页用的 SVG：assets/header.svg、assets/card-adieu.svg。

文字全部转成路径（GitHub 用 <img> 显示 SVG，加载不了外部字体）；
图片用 base64 内嵌（同理，<img> 里的 SVG 不能引用外部文件）。
素材来源和依赖见 AGENTS.md。
"""
import base64, glob, io, os, shutil, subprocess, tempfile
from PIL import Image
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
FONTS = os.path.join(ROOT, "scratch", "fonts")
ADIEU_SITE = "/Volumes/S690/codes/adieu-site"
FILM = f"{ADIEU_SITE}/promo/out/revoir/revoir.mp4"   # 宣传片《Au revoir / Adieu》成片
SEED = f"{ADIEU_SITE}/website/assets/seed-big.webp"  # 官网的蒲公英种子（RGBA）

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


def film_frames(start, dur, fps, crop, size, q):
    tmp = tempfile.mkdtemp()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(start), "-t", str(dur), "-i", FILM,
                    "-vf", f"fps={fps},crop={crop},scale={size}", "-q:v", "2", f"{tmp}/%03d.png"], check=True)
    out = [uri(Image.open(p), q=q) for p in sorted(glob.glob(f"{tmp}/*.png"))]
    shutil.rmtree(tmp)
    return out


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


# ───────── Adieu 卡片：左字右片，片是宣传片「adieu」段蒲公英被吹散、种子飘走不回来 ─────────
def card_adieu():
    fps, hold = 8, 1.5  # 最后一帧（只剩花托）多停 hold 秒再从头开始
    frames = film_frames(24.2, 5.3, fps, "1080:756:840:80", "600:420", 54)
    n = len(frames)
    dur = n / fps + hold
    slot = 100 / fps / dur          # 每帧占整个周期的百分比
    last = (n - 1) / fps / dur * 100  # 最后一帧开始的位置
    ix, iy, iw, ih = 640, 30, 600, 420
    css = (f"@keyframes fa{{0%,{slot:.3f}%{{opacity:1}}{slot + .001:.3f}%,100%{{opacity:0}}}}"
           f".fa{{opacity:0;animation:fa {dur}s step-end infinite}}"
           f"@keyframes fz{{0%,{last:.3f}%{{opacity:0}}{last + .001:.3f}%,100%{{opacity:1}}}}"
           f".fz{{opacity:0;animation:fz {dur}s step-end infinite}}")
    attr = f'x="{ix}" y="{iy}" width="{iw}" height="{ih}"'
    imgs = f'<image href="{frames[0]}" {attr}/>'  # 不播动画时也有画面
    imgs += "".join(f'<image class="fa" style="animation-delay:{i / fps - dur:.3f}s" href="{d}" {attr}/>'
                    for i, d in enumerate(frames[:-1]))
    imgs += f'<image class="fz" href="{frames[-1]}" {attr}/>'
    lines = ["macOS 原生的卸载与清理工具。", "卸载应用，连同它留下的一切；", "每一项都说明为什么可以删。"]
    body = (f'<rect width="1300" height="480" fill="{PAPER}"/>{imgs}'
            f'<rect x="{ix + .5}" y="{iy + .5}" width="{iw - 1}" height="{ih - 1}" fill="none" stroke="{INK}" stroke-opacity=".25"/>'
            + text("Adieu", 58, 140, 72, INK, "Serif", 500)
            + text("好好告别。", 60, 196, 30, INK, "Serif", 500)
            + "".join(text(l, 60, 262 + i * 36, 21, INK) for i, l in enumerate(lines))
            + f'<rect x="60" y="400" width="520" height="1" fill="{INK}" fill-opacity=".3"/>'
            + text("免费开源 · macOS 26 · Apple 芯片 · SwiftUI · MIT", 60, 434, 16, MUTE))
    write("card-adieu.svg", svg(1300, 480, css, "", body, "Adieu：好好告别。macOS 原生的卸载与清理工具"))


if __name__ == "__main__":
    os.makedirs(ASSETS, exist_ok=True)
    header()
    card_adieu()
