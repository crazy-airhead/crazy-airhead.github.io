#!/usr/bin/env bash
# 渲染封面卡片 HTML → PNG（本机 Chrome/Edge/Chromium headless 截图，零新增依赖）。
#
# 用法: render_cover.sh <cover.html> <out.png> [宽x高]    # 尺寸默认 1080x460（公众号封面 2.35:1）
set -euo pipefail

HTML="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
OUT="$2"
SIZE="${3:-1080x460}"
[ -f "$HTML" ] || { echo "✗ 模板不存在: $HTML"; exit 1; }

BROWSER=""
for c in \
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge" \
  "/Applications/Chromium.app/Contents/MacOS/Chromium"; do
  [ -x "$c" ] && BROWSER="$c" && break
done
[ -n "$BROWSER" ] || { echo "✗ 未找到 Chrome/Edge/Chromium（渲染封面卡片需要一个 Chromium 系浏览器）"; exit 1; }

# --force-device-scale-factor=2 输出 2 倍分辨率，字号边缘更干净
# 新版只认 --headless=new，老版只认 --headless，各试一次
"$BROWSER" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=2 \
  --window-size="$SIZE" --screenshot="$OUT" "file://$HTML" 2>/dev/null \
|| "$BROWSER" --headless --disable-gpu --hide-scrollbars --force-device-scale-factor=2 \
  --window-size="$SIZE" --screenshot="$OUT" "file://$HTML" 2>/dev/null

echo "已生成: $OUT（$(basename "$BROWSER") 渲染）"
