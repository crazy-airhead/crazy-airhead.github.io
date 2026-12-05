---
name: wechat-publish
description: 将博客文章发布到微信公众号。本地把 Markdown 转成公众号内联样式 HTML 并整理 payload，经 SSH/rsync 中转到配置的固定 IP 服务器，由服务器调用微信 API（上传图片 → 新建草稿 → 可选提审发布）。当用户要求把某篇文章发到公众号/微信号时使用。
---

# 微信公众号发布

微信 API 只允许白名单 IP 调用，本 skill 的链路是：

```
本地（Markdown → 内联样式 HTML payload）
  → rsync + ssh 中转到固定 IP 服务器（config.json 配置）
    → 服务器上 python3 remote_publish.py 调微信 API
      → 正文图片 uploadimg → 封面 add_material → draft/add 草稿
      → （--publish）freepublish/submit 提审发布
```

## 0. 前置条件（一次性，引导用户完成）

1. **config.json**：从 `skills/wechat-publish/config.example.json` 复制为同目录 `config.json`
   （已 gitignore），填写服务器与公众号信息。字段说明：
   - `server.host/port/user/remoteDir`：SSH 中转服务器；服务器需装 python3。
   - `server.identityFile`：专用私钥路径（如 `~/.ssh/wechat_publish`），留空走 ssh 默认。
   - `wechat.appid`：公众号 AppID（后台 → 设置与开发 → 基本配置）。
   - `wechat.appsecret`：留空则用服务器环境变量 `WX_APPSECRET`（推荐，secret 不落本地仓库）；
     也可直接填在这里（文件已 gitignore）。
   - `wechat.author`：默认作者名。
   - `wechat.collections`：公众号后台已有的合集名列表（新增/改名合集后记得同步这里）。
2. **SSH 免密登录**：脚本非交互执行，必须密钥登录（口令会卡住）。专用密钥：
   `ssh-keygen -t ed25519 -f ~/.ssh/wechat_publish -N ""` →
   `ssh-copy-id -i ~/.ssh/wechat_publish.pub -p <端口> <user>@<host>`，
   再手动连一次确认 host key。密钥接线二选一：填 `server.identityFile`，
   或配 `~/.ssh/config` Host 别名（`host` 填别名）。
3. **IP 白名单**：把服务器出口 IP 加进公众号后台「基本配置 → IP 白名单」，
   否则取 access_token 报 40164。
4. 权限：个人未认证订阅号没有 freepublish 权限（48001），只能发布到草稿箱，
   由用户在后台人工群发——此时不要使用 `--publish`。

## 1. 准备 payload（由 Claude 完成）

目标目录默认 `skills/wechat-publish/payload/`，结构：

```
payload/
├── article.json    # 元信息
├── article.html    # 正文 HTML（全部内联样式）
├── cover.jpg       # 封面图（文件名与 article.json 的 cover 一致，可直接放 payload 下）
└── images/         # 正文图片（HTML 里 src 先写 images/<文件名> 占位）
```

封面（cover）三种来源，按优先级：

1. 文章/系列已有配图（如 course100 的 `assets/`，挑主题相关的，
   `sips --resampleWidth 1080 <图> payload/cover.png` 压宽后放 payload 下）；
2. 没有合适图 → 生成标题卡片：复制 `assets/cover-template.html`，替换
   `{{TAG}}/{{TITLE}}/{{SUBTITLE}}/{{SITE}}` 占位（标题太长适当调小 h1 字号），
   再 `bash scripts/render_cover.sh <cover.html> payload/cover.png` 渲染
   （本机需有 Chrome/Edge/Chromium 任一，输出 2 倍分辨率）；
3. AI 生图：需已授权的生图 MCP，或用户直接提供图片。

`article.json` 字段：

```json
{
  "title": "文章标题",
  "author": "CrazyAirhead",
  "digest": "一句话摘要（40 字内，只留最抓人的一个点，不罗列细节）",
  "cover": "cover.jpg",
  "content_source_url": "<siteBaseUrl>/posts/<分类>/<slug>",  // siteBaseUrl 取 config.json，拼出博客原文地址
  "collections": ["AI"],
  "need_open_comment": 1,
  "only_fans_can_comment": 0
}
```

`collections` = 文章 frontmatter 的 `tags` 与 `config.json` `wechat.collections` 的交集
（如 070 的 tags: course100/AI/WTidy × 合集列表 ["AI"] → ["AI"]）。合集无开放 API，
这个字段只用于发布结果里提醒后台勾选。

`article.html` 转换规则（详细样式配方见 `references/style.md`）：

- 公众号编辑器会剥离 `<style>` 标签和 class，**所有样式必须内联**在 style 属性里。
- 本地/博客图片：复制进 `payload/images/`，`src` 写 `images/<文件名>`；
  远端脚本会自动 uploadimg 并替换成微信域名 URL。**不要用外链图片**（会被屏蔽）。
- mermaid 图表：让用户截图，或本地渲染成 PNG 后放 `images/`。
- 未认证号正文链接不可点击：链接转成脚注文本，引导点「阅读原文」
  （原文地址填 `content_source_url`）。

## 2. 发布

```bash
bash skills/wechat-publish/scripts/publish.sh               # 只建草稿（安全）
bash skills/wechat-publish/scripts/publish.sh --publish     # 草稿 + 提审发布
```

脚本会：读 config.json → rsync payload 与远端脚本到服务器 → ssh 执行 → 回显 JSON 结果。

## 3. 结果处理与边界

- 成功：输出 JSON 含 `media_id`（草稿）/ `publish_id`（发布）。把结果报给用户，
  草稿还需在公众号后台「草稿箱」处理后再群发：预览 → 加入「合集」→ 声明「原创」→
  打开「赞赏」。（合集/原创/赞赏均无开放 API，只能后台勾选；赞赏需先在
  「设置 → 赞赏功能」开通，且只有声明了原创的文章才能开赞赏。）
- 失败：JSON 含 `errcode/errmsg/hint`。常见：40164 = 服务器 IP 未加白名单；
  40001/40125 = appsecret 错误；48001 = 无 freepublish 权限（走草稿 + 后台人工群发）。
- **`--publish` 是对外不可逆动作，执行前必须向用户确认**；默认只发草稿。
- 每次发布都会新建一条草稿（微信无幂等）；重复执行前先和用户确认是否重发。
