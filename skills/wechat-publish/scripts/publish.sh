#!/usr/bin/env bash
# 本地入口：把 payload 同步到固定 IP 服务器并触发远端发布脚本。
#
# 用法:
#   scripts/publish.sh [--publish] [payload目录]   # 默认 payload 目录为 skill 下的 payload/
#
# 环境与配置:
#   - skills/wechat-publish/config.json 提供服务器与公众号信息（见 config.example.json）
#   - appsecret 优先从 config.json 读；为空则要求服务器上有 WX_APPSECRET 环境变量
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG="$SKILL_DIR/config.json"

PAYLOAD_DIR="$SKILL_DIR/payload"
FLAGS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --publish) FLAGS+=(--publish) ;;
    *) PAYLOAD_DIR="$1" ;;
  esac
  shift
done

[ -f "$CONFIG" ] || { echo "✗ 缺少 $CONFIG（从 config.example.json 复制并填写）"; exit 1; }
[ -f "$PAYLOAD_DIR/article.json" ] && [ -f "$PAYLOAD_DIR/article.html" ] \
  || { echo "✗ payload 不完整：需要 article.json + article.html（见 SKILL.md）"; exit 1; }

cfg() { # cfg .server.host —— 读 config.json 嵌套字段，缺失输出空串（filter 去掉前导点产生的空段）
  node -e 'const c=require(process.argv[1]);const v=process.argv[2].split(".").filter(Boolean).reduce((o,k)=>o?.[k],c);process.stdout.write(String(v??""))' \
    "$CONFIG" "$1"
}

HOST="$(cfg .server.host)"
SSH_USER="$(cfg .server.user)"
PORT="$(cfg .server.port)"
REMOTE_DIR="$(cfg .server.remoteDir)"
APPID="$(cfg .wechat.appid)"
APPSECRET="$(cfg .wechat.appsecret)"
AUTHOR="$(cfg .wechat.author)"
[ -n "$HOST" ] && [ -n "$SSH_USER" ] && [ -n "$REMOTE_DIR" ] && [ -n "$APPID" ] \
  || { echo "✗ config.json 缺少 server.host/user/remoteDir 或 wechat.appid"; exit 1; }
PORT="${PORT:-22}"

# 私钥：server.identityFile 有值则显式指定；留空走 ssh 默认（~/.ssh/id_* 或 ~/.ssh/config）
IDENTITY="$(cfg .server.identityFile)"
IDENTITY="${IDENTITY/#\~/$HOME}"   # ~ 展开成 $HOME（rsync -e 不经 shell，不认波浪号）
SSH_OPTS=(-p "$PORT")
[ -n "$IDENTITY" ] && SSH_OPTS+=(-i "$IDENTITY" -o IdentitiesOnly=yes)

# 首次运行时确保远端目录存在（rsync 不会创建缺失的父目录）
ssh "${SSH_OPTS[@]}" "$SSH_USER@$HOST" "mkdir -p '$REMOTE_DIR'"

echo "→ 同步 payload 到 $SSH_USER@$HOST:$REMOTE_DIR"
rsync -az -e "ssh ${SSH_OPTS[*]}" --delete "$PAYLOAD_DIR/" "$SSH_USER@$HOST:$REMOTE_DIR/payload/"
rsync -az -e "ssh ${SSH_OPTS[*]}" "$SKILL_DIR/scripts/remote_publish.py" "$SSH_USER@$HOST:$REMOTE_DIR/"

echo "→ 服务器执行发布脚本（新建草稿${FLAGS:+ + 提审发布}）"
# appid 经 ssh 命令传入；appsecret 本地有就一并传入，否则依赖服务器环境变量 WX_APPSECRET
SECRET_ENV=()
[ -n "$APPSECRET" ] && SECRET_ENV=("WX_APPSECRET=$APPSECRET")
ssh "${SSH_OPTS[@]}" "$SSH_USER@$HOST" \
  "cd '$REMOTE_DIR' && WX_APPID='$APPID' WX_AUTHOR='$AUTHOR' ${SECRET_ENV[@]+"${SECRET_ENV[@]}"} python3 remote_publish.py payload ${FLAGS[*]+"${FLAGS[*]}"}"
