#!/usr/bin/env python3
"""服务器端微信发布脚本（仅依赖 python3 标准库，在本机固定 IP 上运行）。

对 payload 目录执行：
  1. appid + secret 取 access_token（本机 IP 必须在公众号 IP 白名单内）
  2. uploadimg 逐个上传正文图片，并把 HTML 中的 images/<文件名> 占位替换为微信 URL
  3. add_material 上传封面，取 thumb_media_id
  4. draft/add 新建草稿
  5. --publish 时 freepublish/submit 提审发布并查询状态

用法:
  WX_APPID=... WX_APPSECRET=... [WX_AUTHOR=...] \
    python3 remote_publish.py <payload_dir> [--publish]

输出: 一行/多行 JSON 结果（ok / media_id / publish_id 或 errcode / errmsg / hint）
"""
import json
import mimetypes
import os
import sys
import urllib.parse
import urllib.request
import uuid

API = 'https://api.weixin.qq.com'

HINTS = {
    -1: '系统繁忙，稍后重试',
    40001: 'appsecret 不正确或 access_token 已失效',
    40125: 'appsecret 不正确',
    40164: '本机 IP 不在公众号 IP 白名单（后台 → 设置与开发 → 基本配置 → IP 白名单）',
    45009: 'API 调用次数超限，明天再试',
    48001: '账号无该 API 权限（个人未认证订阅号没有 freepublish，请走草稿箱人工群发）',
}


def out(obj, ok=True):
    obj['ok'] = ok
    print(json.dumps(obj, ensure_ascii=False, indent=2))
    sys.exit(0 if ok else 1)


def request_json(url, payload=None):
    data = json.dumps(payload, ensure_ascii=False).encode('utf-8') if payload is not None else None
    headers = {'Content-Type': 'application/json'} if data else {}
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))


def upload_media(url, path):
    """multipart/form-data 上传文件（标准库手工构造）"""
    filename = os.path.basename(path)
    ctype = mimetypes.guess_type(filename)[0] or 'application/octet-stream'
    boundary = '----' + uuid.uuid4().hex
    head = (
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="media"; filename="{filename}"\r\n'
        f'Content-Type: {ctype}\r\n\r\n'
    ).encode('utf-8')
    with open(path, 'rb') as f:
        body = head + f.read() + f'\r\n--{boundary}--\r\n'.encode('utf-8')
    req = urllib.request.Request(
        url, data=body,
        headers={'Content-Type': f'multipart/form-data; boundary={boundary}'})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode('utf-8'))


def main():
    args = sys.argv[1:]
    publish = '--publish' in args
    payload_dir = next((a for a in args if not a.startswith('-')), 'payload')

    appid = os.environ.get('WX_APPID', '')
    secret = os.environ.get('WX_APPSECRET', '')
    if not appid or not secret:
        out({'stage': 'env',
             'errmsg': '缺少 WX_APPID / WX_APPSECRET 环境变量（secret 请放服务器环境变量，或由本地 config.json 经 ssh 传入）'}, ok=False)

    try:
        meta = json.load(open(os.path.join(payload_dir, 'article.json'), encoding='utf-8'))
        html = open(os.path.join(payload_dir, 'article.html'), encoding='utf-8').read()
    except (OSError, json.JSONDecodeError) as e:
        out({'stage': 'payload', 'errmsg': f'读取 payload 失败: {e}'}, ok=False)

    # 1. access_token
    q = urllib.parse.urlencode({'grant_type': 'client_credential', 'appid': appid, 'secret': secret})
    resp = request_json(f'{API}/cgi-bin/token?{q}')
    if 'access_token' not in resp:
        out({'stage': 'access_token', 'errcode': resp.get('errcode'), 'errmsg': resp.get('errmsg'),
             'hint': HINTS.get(resp.get('errcode'), '')}, ok=False)
    token = resp['access_token']

    # 2. 正文图片 uploadimg 并替换占位
    uploaded = {}
    img_dir = os.path.join(payload_dir, 'images')
    if os.path.isdir(img_dir):
        for name in sorted(os.listdir(img_dir)):
            p = os.path.join(img_dir, name)
            if not os.path.isfile(p):
                continue
            r = upload_media(f'{API}/cgi-bin/media/uploadimg?access_token={token}', p)
            if 'url' not in r:
                out({'stage': f'uploadimg:{name}', 'errcode': r.get('errcode'), 'errmsg': r.get('errmsg'),
                     'hint': HINTS.get(r.get('errcode'), '')}, ok=False)
            uploaded[name] = r['url']
    for name, url in uploaded.items():
        html = html.replace(f'images/{name}', url)

    # 3. 封面 → 永久素材
    cover = str(meta.get('cover', ''))
    cover_path = os.path.join(payload_dir, cover)
    if not cover or not os.path.isfile(cover_path):
        out({'stage': 'cover', 'errmsg': f'封面图不存在: payload/{cover}'}, ok=False)
    r = upload_media(f'{API}/cgi-bin/material/add_material?type=image&access_token={token}', cover_path)
    if 'media_id' not in r:
        out({'stage': 'add_material', 'errcode': r.get('errcode'), 'errmsg': r.get('errmsg'),
             'hint': HINTS.get(r.get('errcode'), '')}, ok=False)

    # 4. 新建草稿
    article = {
        'title': meta['title'],
        'author': meta.get('author') or os.environ.get('WX_AUTHOR', ''),
        'digest': meta.get('digest', ''),
        'content': html,
        'thumb_media_id': r['media_id'],
        'need_open_comment': int(meta.get('need_open_comment', 0)),
        'only_fans_can_comment': int(meta.get('only_fans_can_comment', 0)),
    }
    if meta.get('content_source_url'):
        article['content_source_url'] = meta['content_source_url']
    r = request_json(f'{API}/cgi-bin/draft/add?access_token={token}', {'articles': [article]})
    if 'media_id' not in r:
        out({'stage': 'draft/add', 'errcode': r.get('errcode'), 'errmsg': r.get('errmsg'),
             'hint': HINTS.get(r.get('errcode'), '')}, ok=False)

    collections = [str(c) for c in (meta.get('collections') or [])]
    note = ('草稿已创建，请到公众号后台「草稿箱」预览，加入合集：' + '、'.join(collections) + '，'
            if collections else '草稿已创建，请到公众号后台「草稿箱」预览，')
    note += '勾选「原创」「赞赏」（API 不支持，需后台操作）后再群发'
    result = {'stage': 'draft', 'media_id': r['media_id'], 'images': uploaded,
              'collections': collections, 'note': note}

    # 5. 提审发布（可选）
    if publish:
        r = request_json(f'{API}/cgi-bin/freepublish/submit?access_token={token}',
                         {'media_id': r['media_id']})
        if 'publish_id' not in r:
            out({'stage': 'freepublish/submit', 'errcode': r.get('errcode'), 'errmsg': r.get('errmsg'),
                 'hint': HINTS.get(r.get('errcode'), '')}, ok=False)
        status = request_json(f'{API}/cgi-bin/freepublish/get?access_token={token}',
                              {'publish_id': r['publish_id']})
        result.update(stage='publish', publish_id=r['publish_id'], status=status)

    out(result)


if __name__ == '__main__':
    main()
