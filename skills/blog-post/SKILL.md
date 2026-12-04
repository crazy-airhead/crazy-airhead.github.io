---
name: blog-post
description: 新建、撰写、预览与发布本仓库的博客文章。当用户要写新文章、续写草稿、本地预览（pnpm dev）或发布上线（pnpm pub 推送后 CI 自动部署 gh-pages）时使用。
---

# 博客文章创建与发布

本站是 VitePress 博客：文章在 `docs/posts/<分类>/<slug>.md`，配套脚本在 `tools/`，
推送 main 分支后 GitHub Actions 自动构建并部署到 gh-pages（域名 l4qiang.goldsyear.com）。

## 1. 新建文章

```bash
pnpm new <标题> [-c 分类] [-t 标签1,标签2]
# 标题可带子目录：pnpm new course100/072 -c course100
```

- 在 `docs/posts/<分类>/` 创建 `<标题>.md`，模板取自 `scaffolds/post.md`；
  同时创建同名资源文件夹放配图（正文用 `./<标题>/xxx.png` 引用）。
- 分类/标题没明说时按此决策：
  1. 用户给了分类或路径 → 直接用；
  2. 只给了主题 → `ls docs/posts/` 列现有分类按主题匹配；匹配不上就问用户，
     用户不关心则兜底放 `misc`；
  3. 系列文章（如 course100）→ `ls docs/posts/course100/` 取最大编号 +1 做标题
     （071 → 072），分类沿用系列名。
- course100 系列惯例：配图放根目录 `assets/`，正文用 `../../../assets/xxx.png` 引用。
- frontmatter 只有 `title` / `date` / `categories` / `tags` 四个字段，date 由脚本按本地时间生成，
  不要手工添加其他字段（Hexo 专属字段已废弃）。
- 建议先看同分类近期文章（如 `docs/posts/course100/` 最新一两篇）对齐结构和口吻。

## 2. 写作规范

- 通用 Markdown 语法；mermaid 用 ` ```mermaid ` 围栏代码块。
- 不使用 Hexo/NexT 专用标签；不为写文章新增 npm 依赖。
- 草稿骨架不用 HTML 注释（本地预览不显示）。

## 3. 本地预览

```bash
pnpm dev   # VitePress 热更新，检查渲染、图片路径、frontmatter
```

图片路径 404 是最常见问题：确认资源文件夹相对路径正确再发布。

## 4. 发布

```bash
pnpm pub                # 自动生成提交信息
pnpm pub "docs: add 072"  # 指定提交信息
```

自动信息规则：新增文章 → `docs: add <slug>`；仅修改 → `docs: update <slug>`；
其他改动 → `chore: update site`。

**发布前必须检查（`pnpm pub` 会 `git add -A` 提交所有改动）：**

1. 先 `git status` 确认没有与本次文章无关的改动（尤其临时文件、别的草稿）；
   有的话先和用户确认怎么处理，或让用户先单独提交。
2. 推送是对外动作：把将要提交的文件列表和提交信息报给用户，确认后再执行 `pnpm pub`。

发布后 CI 构建约需几分钟：`gh run list --workflow=deploy.yml` 查看进度，
完成后线上地址为 `https://l4qiang.goldsyear.com/posts/<分类>/<slug>`。

## 5. 关联

文章发布到博客后如需同步微信公众号，见 `wechat-publish` skill。
