"""画主页的贡献日历卡片 assets/card-calendar.svg。

只用 Python 标准库：GitHub Action 每天跑一次（.github/workflows/calendar.yml）。
数据来自 GitHub GraphQL 的贡献日历；令牌取环境变量 GITHUB_TOKEN，本机没有时用 `gh auth token`。
文字用 tools/glyphs.json 里预先转好的字形路径（由 tools/build.py 生成）。
"""
import json, os, subprocess, urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGIN = "lijunyu726"
INK, MUTE = "#232925", "#62665e"
W, H = 1300, 440
X0, Y0, PITCH = 62, 134, 22.2   # 第一列第一个点的圆心、点距
RADIUS = [2.2, 4.2, 5.6, 7.0, 8.4]  # 0 次 + 四档

GLYPHS = json.load(open(os.path.join(ROOT, "tools", "glyphs.json")))

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
  totalCommitContributions
  contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"""


def token():
    t = os.environ.get("GITHUB_TOKEN")
    return t or subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token()}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL 出错：{data['errors']}")
    return data["data"]["user"]["contributionsCollection"]


def text(s, x, y, size, fill, style="label", anchor="start", track=0):
    g = GLYPHS[style]
    k = size / g["em"]
    width = sum(g["glyphs"][c][0] * k + track for c in s) - track
    cx = x - (width if anchor == "end" else width / 2 if anchor == "middle" else 0)
    parts = []
    for c in s:
        adv, d = g["glyphs"][c]
        if d:
            parts.append(f'<path transform="translate({cx:.1f} {y}) scale({k:.5f})" d="{d}"/>')
        cx += adv * k + track
    return f'<g fill="{fill}">{"".join(parts)}</g>'


def level(count, cuts):
    """0 次是第 0 档；其余按有贡献日子的四分位分成 1–4 档（和 GitHub 绿格子同一思路）。"""
    if count == 0:
        return 0
    return 1 + sum(count > c for c in cuts)


def stats(days):
    active = sum(1 for _, c in days if c)
    best = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        best = max(best, run)
    return active, best


def render(col):
    cal = col["contributionCalendar"]
    weeks = cal["weeks"]
    days = [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]
    nz = sorted(c for _, c in days if c)
    cuts = [nz[len(nz) * q // 4] for q in (1, 2, 3)] if nz else [0, 0, 0]
    active, best = stats(days)

    css = (".today{transform-box:fill-box;transform-origin:center;animation:ring 2.4s ease-out infinite}"
           "@keyframes ring{0%{opacity:.7;transform:scale(1)}100%{opacity:0;transform:scale(2.4)}}"
           "@media (prefers-reduced-motion: reduce){*{animation:none!important}}")

    dots = []
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            lv = level(d["contributionCount"], cuts)
            cx, cy = X0 + wi * PITCH, Y0 + d["weekday"] * PITCH
            fill, op = (MUTE, .35) if lv == 0 else (INK, (.0, .45, .65, .85, 1)[lv])
            dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" '
                        f'r="{RADIUS[lv]}" fill="{fill}" fill-opacity="{op}"/>')
    # 今天：一圈慢慢扩散的细环
    last = weeks[-1]["contributionDays"][-1]
    tx, ty = X0 + (len(weeks) - 1) * PITCH, Y0 + last["weekday"] * PITCH
    today = f'<circle class="today" cx="{tx:.1f}" cy="{ty:.1f}" r="9" fill="none" stroke="#b6412c" stroke-width="3"/>'

    # 月份刻度：每月第一次出现的那一列下面写「N月」
    months, seen = [], None
    for wi, w in enumerate(weeks):
        m = int(w["contributionDays"][0]["date"][5:7])
        if m != seen and wi < len(weeks) - 1:
            if seen is not None or w["contributionDays"][0]["date"][8:] <= "07":
                months.append(text(f"{m}月", X0 + wi * PITCH - 4, Y0 + 6 * PITCH + 39, 19, MUTE))
            seen = m

    first, lastd = days[0][0], days[-1][0]
    period = f"{first} 至 {lastd}".replace("-", ".")
    total, commits = cal["totalContributions"], col["totalCommitContributions"]
    heading = (text(str(total), 62, 86, 62, INK, "num")
               + text("次贡献", 78 + sum(GLYPHS["num"]["glyphs"][c][0] for c in str(total))
                      * 62 / GLYPHS["num"]["em"], 84, 28, INK)
               + text(period, W - 62, 83, 24, MUTE, anchor="end"))
    row = (text(f"提交 {commits} 次", 62, 400, 32, INK)
           + text(f"活跃 {active} 天", W / 2, 400, 32, INK, anchor="middle")
           + text(f"最长连续 {best} 天", W - 62, 400, 32, INK, anchor="end"))
    body = ('<defs><filter id="grain"><feTurbulence baseFrequency=".45" numOctaves="3" '
            'stitchTiles="stitch"/></filter></defs>'
            '<rect width="100%" height="100%" fill="#f7f6ef"/>'
            '<rect width="100%" height="100%" filter="url(#grain)" opacity=".105"/>'
            + heading + "".join(dots) + today + "".join(months)
            + f'<path d="M62 341H1238" stroke="{INK}" stroke-opacity=".22"/>'
            + row)
    title = (f"{first} 至 {lastd}，{total} 次贡献，提交 {commits} 次，"
             f"活跃 {active} 天，最长连续 {best} 天")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'role="img" aria-label="{title}"><title>{title}</title><style>{css}</style>{body}</svg>')


if __name__ == "__main__":
    out = os.path.join(ROOT, "assets", "card-calendar.svg")
    with open(out, "w") as f:
        f.write(render(fetch()))
    print(f"card-calendar.svg  {os.path.getsize(out) / 1024:.0f} KB  ({date.today()})")
