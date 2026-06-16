#!/usr/bin/env python3
"""
Generate figure3_offline.html: a SINGLE self-contained file showing all three
Figure 3 panels, openable by double-clicking (file://) with no web server and no
internet.

It inlines the <model-viewer> module (a module <script src> is blocked under
file:// by CORS) and embeds each figure3*.glb as a base64 data: URI (a separate
.glb fetch is also blocked under file://). index.html (separate files + CDN)
stays the lean version for GitHub Pages.

Run `python build_figures.py` first, then `python make_offline.py`.
"""
import base64
import os
import re
import sys
import urllib.request

FOLDER = os.path.dirname(os.path.abspath(__file__))
SRC_HTML = os.path.join(FOLDER, "index.html")
OUT = os.path.join(FOLDER, "figure3_offline.html")
JS_URL = "https://unpkg.com/@google/model-viewer/dist/model-viewer.min.js"
CDN_SCRIPT = ('<script type="module"\n'
              '  src="https://unpkg.com/@google/model-viewer/dist/model-viewer.min.js">'
              '</script>')

if not os.path.exists(SRC_HTML):
    sys.exit(f"ERROR: missing {SRC_HTML}. Run build_figures.py first.")

html = open(SRC_HTML, encoding="utf-8").read()

glbs = sorted(set(re.findall(r'src="([^"]+\.glb)"', html)))
if not glbs:
    sys.exit("ERROR: no figure*.glb references found in index.html.")
for g in glbs:
    if not os.path.exists(os.path.join(FOLDER, g)):
        sys.exit(f"ERROR: {g} referenced but not found. Run build_figures.py first.")

print(f"Downloading model-viewer module from {JS_URL} ...")
js = urllib.request.urlopen(JS_URL, timeout=60).read().decode("utf-8")
if "</script" in js.lower():
    js = js.replace("</script", "<\\/script")
print(f"  model-viewer JS: {len(js)/1024:.0f} KB")

if CDN_SCRIPT not in html:
    sys.exit("ERROR: could not find the CDN <script> block in index.html to inline.")
html = html.replace(CDN_SCRIPT, f'<script type="module">\n{js}\n</script>')

for g in glbs:
    b64 = base64.b64encode(open(os.path.join(FOLDER, g), "rb").read()).decode("ascii")
    html = html.replace(f'src="{g}"', f'src="data:model/gltf-binary;base64,{b64}"')
    print(f"  embedded {g}: {len(b64)/1e6:.2f} MB base64")

html = html.replace("<title>Figure 3 ", "<title>Figure 3 (offline) ")

with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print(f"\nWrote {OUT}  ({os.path.getsize(OUT)/1e6:.2f} MB)")
print("Open it by double-clicking -- no server or internet required.")
