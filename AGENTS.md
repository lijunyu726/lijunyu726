# lijunyu726（GitHub 个人主页）

GitHub 会把与用户名同名的公开仓库 `lijunyu726/lijunyu726` 的 `README.md` 显示在个人主页顶部。所以本仓库的 `README.md` 就是主页内容本身，项目说明写在这份 AGENTS.md 里，不往 README 里加。

## 现状

- 主页只展示 Adieu（头图 + 一张卡片 + 三个实时徽章）。wow 等其他项目按用户决定不展示。
- 风格：暖纸色 `#F3EFE7`、墨色 `#1C1B19`、灰 `#77726A`，衬线大字 + 黑体正文；卡片里是 Adieu 宣传片原片做的逐帧动图。

## 目录

```
README.md          主页内容
assets/            主页引用的 SVG（由 tools/build.py 生成，生成物提交进 Git）
tools/build.py     生成 assets/*.svg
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

还需要 ffmpeg，以及外接盘上的素材（路径写在 build.py 顶部）：
- `/Volumes/S690/codes/adieu-site/promo/out/revoir/revoir.mp4`：宣传片成片，取「adieu」段 24.2–29.5 秒、8 帧/秒（蒲公英吹散、种子飘走不回来；不要用前面「au revoir」段，那段会倒带回来），末帧多停 1.5 秒。
- `/Volumes/S690/codes/adieu-site/website/assets/seed-big.webp`：官网的蒲公英种子，头图里压成暖灰色使用。

头图简介是「平平淡淡」：用户原话，和个人刊物 lijunyu.com.cn「关于」里的留言同一句，字体也同刊物——站酷小薇（ZCOOL XiaoWei，OFL），字距 0.3em。改简介要改 build.py 的 `TAG` 和 README 里头图的 alt。

## 约束（GitHub 的限制）

- README 里的 `<style>`、`<script>`、动画会被 GitHub 过滤；动画只能写在 SVG 文件里的 CSS `@keyframes`，再用 `<img>` 引用。
- `<img>` 里的 SVG 加载不了外部字体和外部图片：文字一律转成路径（Noto Serif SC / Noto Sans SC / 站酷小薇，均为 OFL 许可；不用苹果系统字体，因其字形不能公开分发），图片用 base64 内嵌。
- 单个 SVG 控制在 1 MB 以内（目前卡片约 960 KB），过大时 GitHub 图片代理加载很慢；超了就降 JPEG 质量或帧数。
- 第一帧要完整：卡片底下垫一张不带动画的第一帧；所有 SVG 带 `prefers-reduced-motion` 时停掉动画。
- 星标、版本这类会变的数字不写进 SVG，用 shields.io 徽章实时取。

## 验证

`<img>` 里的 CSS 动画在无头截图时不推进。要看某一时刻的画面，用 `tools/at.html`：它把 SVG 内联进页面，再用 `document.getAnimations()` 把动画定格到指定秒数。

```bash
cd /Volumes/S690/codes/lijunyu726 && python3 -m http.server 8731 &
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars \
  --window-size=1300,480 --virtual-time-budget=3000 --screenshot=scratch/shot.png \
  'http://localhost:8731/tools/at.html?f=../assets/card-adieu.svg&t=3'
```

推送后打开 https://github.com/lijunyu726 看实际效果，深浅两种 GitHub 主题都看。

## 回退

主页内容全在本仓库，回退用 `git revert <提交>` 后推送；不要改写已推送的历史。
