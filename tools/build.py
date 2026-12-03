"""Compila ETERNIDAD VISUAL (zoom infinito tipo Zoomquilt).
Capas layer_000 (más profunda) ... layer_NNN (más exterior) → web/assets/zNN.webp de FUERA hacia DENTRO."""
import os, sys, json, glob, shutil, io, base64
from PIL import Image
SRC = sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/uploads/omniverse-zoom/zoom'
PREFIX = sys.argv[2] if len(sys.argv) > 2 else 'layer'
OUT = '/home/claude/ev/web'
WORLDS_IN = [(0,'Bar cósmico'),(3,'Barcelona'),(6,'Mallorca'),(9,'Mar Mediterráneo'),(12,'Arrecife de coral'),(15,'Lago alpino'),(18,'Río de luz'),(21,'Amazonas'),(24,'Islandia · Aurora boreal'),(27,'Espacio profundo')]
files = sorted(glob.glob(f'{SRC}/{PREFIX}_[0-9][0-9][0-9].png'))[::-1]          # de fuera hacia dentro
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(f'{OUT}/assets')
paths, total = [], 0
from PIL import ImageDraw, ImageFilter
def gen_alpha(W, H, F=2.0, OV=.24):
    iw, ih = round(W / F), round(H / F); ov = int(min(iw, ih) * OV)
    a = Image.new('L', (iw, ih), 0); ImageDraw.Draw(a).rectangle([ov, ov, iw - ov, ih - ov], fill=255)
    return a.filter(ImageFilter.GaussianBlur(ov / 3)).resize((W, H), Image.BICUBIC)
for i, f in enumerate(files):
    im = Image.open(f).convert('RGB'); im.putalpha(gen_alpha(*im.size)); b = io.BytesIO(); im.save(b, 'WEBP', quality=88, method=6, exact=True)
    open(f'{OUT}/assets/z{i:02d}.webp', 'wb').write(b.getvalue()); paths.append(f'assets/z{i:02d}.webp'); total += b.tell()
src = open('/home/claude/ev/index.src.html', encoding='utf8').read()
html = src.replace('/*LAYERS*/[]/*END*/', json.dumps(paths)).replace('/*WORLDS*/[]/*END*/', json.dumps([w for w in WORLDS_IN if w[0] < len(files)], ensure_ascii=False))
open(f'{OUT}/index.html', 'w', encoding='utf8').write(html)
# versión de un solo archivo
one = html
for p in paths: one = one.replace(json.dumps(p)[1:-1], 'data:image/webp;base64,' + base64.b64encode(open(f'{OUT}/{p}', 'rb').read()).decode())
open('/home/claude/ev/eternidad-visual.html', 'w', encoding='utf8').write(one)
print(f'capas={len(files)} assets={total/1e6:.1f}MB unico={len(one)/1e6:.1f}MB')
