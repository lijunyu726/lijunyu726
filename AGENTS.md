# lijunyu726（GitHub 个人主页）

GitHub 会把与用户名同名的公开仓库 `lijunyu726/lijunyu726` 的 `README.md` 显示在个人主页顶部。所以本仓库的 `README.md` 就是主页内容本身，项目说明写在这份 AGENTS.md 里，不往 README 里加。

## 现状

- 主页是头图 + 一张「一年的刻度」卡片：过去一年的 GitHub 贡献日历画成墨点（贡献越多点越大越黑），一周一列从左往右落下，今天那一点有一圈细环慢慢扩散；下面四个数：贡献、提交、有动静的天数、最长连续天数。
- 2026-12-04 起替换了原来的 Adieu 蒲公英卡片（用户不想再用）；Adieu 仍在置顶仓库里。旧卡片在 Git 历史 5340755。
- 风格：暖纸色 `#F3EFE7`、墨色 `#1C1B19`、灰 `#77726A`，衬线大字 + 黑体正文。

## 目录

```
README.md          主页内容
assets/            主页引用的 SVG（生成物提交进 Git）
tools/build.py     生成 assets/header.svg 和 tools/glyphs.json（要字体，本机跑）
tools/draw_calendar.py 生成 assets/card-calendar.svg（只用标准库，Action 每天跑）
tools/glyphs.json  日历卡片用到的字形路径（数字和固定标签）
.github/workflows/calendar.yml  每天北京时间 0:10 重画日历，有变化才由 github-actions[bot] 提交
scratch/           临时文件、字体、虚拟环境、风格样板（不进 Git）
```

## 生成

```bash
python3 -m venv scratch/.venv && scratch/.venv/bin/pip install pillow fonttools
mkdir -p scratch/fonts && cd scratch/fonts
curl -sSLo NotoSerifSC-VF.ttf 'https://github.com/google/fonts/raw/main/ofl/notoserifsc/NotoSerifSC%5Bwght%5D.ttf'
curl -sSLo NotoSansSC-VF.ttf  'https://github.com/google/fonts/raw/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf'
curl -sSLo ZCOOLXiaoWei-Regular.ttf 'https://github.com/google/fonts/raw/main/ofl/zcoolxiaowei/ZCOOLXiaoWei-Regular.ttf'
cd ../.. && scratch/.venv/bin/python tools/build.py   # 约 1–2 分钟
```

头图还要外接盘上的 `/Volumes/S690/codes/adieu-site/website/assets/seed-big.webp`（官网的蒲公英种子，压成暖灰色使用）。

日历卡片本机手动重画：`python3 tools/draw_calendar.py`（令牌用 `gh auth token`）。改卡片上的固定文字时，新出现的字要先加进 build.py 的 `GLYPH_STYLES` 再跑 build.py 重导 glyphs.json，否则 draw_calendar.py 会因缺字报 KeyError。

日历数据：GraphQL `user.contributionsCollection.contributionCalendar`。Action 里用的是仓库自带的 GITHUB_TOKEN，只能看到公开可见的贡献；私有仓库的贡献要在 GitHub 个人设置里打开「Include private contributions on my profile」才会计入，否则 Action 画出来的数会比本机（用本人令牌）少。点的档位按有贡献日子的四分位分四档，和 GitHub 绿格子同一思路。

头图简介是「平平淡淡」：用户原话，和个人刊物 lijunyu.com.cn「关于」里的留言同一句，字体也同刊物——站酷小薇（ZCOOL XiaoWei，OFL），字距 0.3em。改简介要改 build.py 的 `TAG` 和 README 里头图的 alt。

## 约束（GitHub 的限制）

- README 里的 `<style>`、`<script>`、动画会被 GitHub 过滤；动画只能写在 SVG 文件里的 CSS `@keyframes`，再用 `<img>` 引用。
- `<img>` 里的 SVG 加载不了外部字体和外部图片：文字一律转成路径（Noto Serif SC / Noto Sans SC / 站酷小薇，均为 OFL 许可；不用苹果系统字体，因其字形不能公开分发），图片用 base64 内嵌。
- 单个 SVG 控制在 1 MB 以内（目前日历卡片约 190 KB），过大时 GitHub 图片代理加载很慢；超了就降 JPEG 质量或帧数。
- 不播动画也要完整：动画只用 `backwards` 从“没出现”过渡到元素本身的样式，`animation:none` 时直接是终态；所有 SVG 带 `prefers-reduced-motion` 时停掉动画。
- 星标、版本这类会变的数字不写进 SVG，用 shields.io 徽章实时取。

## 验证

`<img>` 里的 CSS 动画在无头截图时不推进。要看某一时刻的画面，用 `tools/at.html`：它把 SVG 内联进页面，再用 `document.getAnimations()` 把动画定格到指定秒数。

```bash
cd /Volumes/S690/codes/lijunyu726 && python3 -m http.server 8731 &
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars \
  --window-size=1300,480 --virtual-time-budget=3000 --screenshot=scratch/shot.png \
  'http://localhost:8731/tools/at.html?f=../assets/card-calendar.svg&t=5'
```

推送后打开 https://github.com/lijunyu726 看实际效果，深浅两种 GitHub 主题都看。

## 回退

主页内容全在本仓库，回退用 `git revert <提交>` 后推送；不要改写已推送的历史。
