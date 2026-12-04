# 公众号正文 HTML 样式配方

公众号编辑器只认内联 style，这里给一套可直接用的基础样式（十六进制色值按文章主题微调）。
正文根节点用 `<section>`，不要依赖 class / `<style>` 标签。

## 基础元素

段落（字号 15px、行高 1.75 是公众号最常用排版）：

```html
<section style="font-size:15px; line-height:1.75; color:#3f3f3f; margin:0 0 20px; letter-spacing:0.5px;">正文段落…</section>
```

二级/三级标题：

```html
<section style="font-size:17px; font-weight:600; color:#1f1f1f; margin:28px 0 14px; padding-left:10px; border-left:4px solid #1e80ff;">小标题</section>
<section style="font-size:15px; font-weight:600; color:#3f3f3f; margin:20px 0 10px;">三级标题</section>
```

引用块：

```html
<section style="background:#f7f7f7; border-left:4px solid #dcdcdc; padding:10px 14px; margin:0 0 20px; font-size:14px; color:#7f7f7f; line-height:1.7;">引用内容…</section>
```

行内代码与代码块：

```html
<code style="background:#f2f2f2; padding:2px 5px; border-radius:3px; font-size:14px; font-family:Menlo,Consolas,monospace; color:#c7254e;">inline_code</code>

<section style="background:#282c34; padding:14px 16px; border-radius:6px; margin:0 0 20px; overflow-x:auto;">
  <pre style="margin:0; font-size:13px; line-height:1.6; font-family:Menlo,Consolas,monospace; color:#abb2bf; white-space:pre-wrap; word-break:break-all;">代码内容（HTML 转义）</pre>
</section>
```

列表（公众号对 ul/li 支持不稳，逐条用 section 模拟）：

```html
<section style="font-size:15px; line-height:1.75; color:#3f3f3f; margin:0 0 10px; padding-left:1.2em;">• 列表项…</section>
```

图片（src 用 images/<文件名> 占位，远端脚本会替换成微信 URL）：

```html
<section style="text-align:center; margin:0 0 20px;">
  <img src="images/xxx.png" style="max-width:100%; border-radius:4px;" alt="说明文字">
</section>
```

强调与链接：

```html
<strong style="color:#1f1f1f;">强调</strong>
<!-- 未认证号链接不可点，转脚注 -->
<span style="color:#888;">[1] https://example.com/foo</span>
```

## 转换清单（Markdown → 公众号 HTML）

1. `#` 一级标题不进正文（文章已有 title），从 `##` 开始映射。
2. 代码块里的 `<` `>` `&` 必须 HTML 转义。
3. mermaid / 图表 → 渲染成 PNG 放 `payload/images/`（可让用户提供截图）。
4. 表格：简单表可转内联样式 table；复杂表建议截图成图。
5. 博客本地图片（`./<slug>/x.png`、`../../../assets/x.png`）→ 解析出源文件复制进 `payload/images/`，src 改为 `images/x.png`。
6. 外链图片 → 下载进 `payload/images/`（微信屏蔽外域图床）。
7. 文末加统一的原文引导：

```html
<section style="font-size:13px; color:#888; margin:28px 0 0; padding-top:14px; border-top:1px solid #eee;">原文：我的博客（点击公众号左下角「阅读原文」查看）</section>
```
