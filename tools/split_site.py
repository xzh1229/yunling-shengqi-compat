# -*- coding: utf-8 -*-
"""云端版：把单文件 HTML 拆成 index.html + audio/ + img/，资源保持原始字节（不重编码）。"""
import re, json, os, base64, shutil, sys

SRC = sys.argv[1] if len(sys.argv) > 1 else "src/compat.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "site"

if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(os.path.join(OUT, "audio"))
os.makedirs(os.path.join(OUT, "img"))

s = open(SRC, encoding="utf-8").read()

m = re.search(r'(<script id="assets" type="application/json">)(.*?)(</script>)', s, re.S)
assert m, "assets block not found"
assets = json.loads(m.group(2))
print("assets:", len(assets))

EXT = {"audio/mpeg": "mp3", "audio/mp4": "m4a", "image/png": "png",
       "image/jpeg": "jpg", "image/webp": "webp"}
new_assets = {}
written = 0
total_bytes = 0
for k, v in assets.items():
    if not isinstance(v, str) or not v.startswith("data:"):
        new_assets[k] = v
        continue
    head, b64 = v.split(",", 1)
    mime = head[5:].split(";")[0]
    ext = EXT.get(mime, "bin")
    data = base64.b64decode(b64)
    sub = "audio" if mime.startswith("audio/") else "img"
    fname = "%s.%s" % (k, ext)
    with open(os.path.join(OUT, sub, fname), "wb") as f:
        f.write(data)
    total_bytes += len(data)
    written += 1
    new_assets[k] = "%s/%s" % (sub, fname)

print("files:", written, " %.1f MB" % (total_bytes / 1048576))

html = s[:m.start(2)] + json.dumps(new_assets, ensure_ascii=False, separators=(",", ":")) + s[m.end(2):]

# restore relative audio path (drop the blob helper)
helper_start = html.find("/* ---- 通用音频源")
helper_end = html.find("async function play(){")
assert helper_start != -1 and helper_end != -1
html = html[:helper_start] + html[helper_end:]
assert html.count("media.src=soundURL(n)") == 1
html = html.replace("media.src=soundURL(n)", "media.src=assets['sound'+n]", 1)

leftover = re.findall(r"data:(?:image|audio)/[a-zA-Z0-9.+-]+;base64", html)
print("leftover base64:", len(leftover))

with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="") as f:
    f.write(html)

print("index.html bytes:", os.path.getsize(os.path.join(OUT, "index.html")))
print("site bytes:", sum(os.path.getsize(os.path.join(r, f))
      for r, _, fs in os.walk(OUT) for f in fs))
for sub in ("audio", "img"):
    print("%s/: %d" % (sub, len(os.listdir(os.path.join(OUT, sub)))))
