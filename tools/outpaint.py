"""ETERNIDAD VISUAL Â· cadena de outpainting para zoom infinito (una sola imagen continua).
Genera de DENTRO hacia FUERA: capa 0 = lo mÃ¡s profundo; cada capa k+1 contiene la capa k
encogida 1/F en su centro (pegada pÃ­xel a pÃ­xel) y la IA CONTINÃšA la escena alrededor.
Clave anti-"cuadro dentro del cuadro": el anillo se inicializa con la prolongaciÃ³n en espejo de
los bordes de la imagen interior (no con un fondo genÃ©rico), fuerza < 1 y fusiÃ³n ancha.
"""
import os, json, time
import numpy as np
import torch
from PIL import Image, ImageFilter, ImageDraw
from diffusers import ZImagePipeline, ZImageInpaintPipeline
from diffusers.hooks import apply_group_offloading

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = int(os.environ.get("W", 1280)), int(os.environ.get("H", 704))
F = float(os.environ.get("F", 2.0))
STEPS = int(os.environ.get("STEPS", 9))
STRENGTH = float(os.environ.get("STRENGTH", .88))
OV = float(os.environ.get("OV", .16))
STYLE = " Seamless continuous wide panorama, one single unified scene without any frame, border or picture inside picture, ultra photorealistic photograph, cinematic light, vivid colors, sharp details, no text."
PREFIX = os.environ.get("PREFIX", "layer")
dev = torch.device("cuda")

base = ZImagePipeline.from_pretrained("Tongyi-MAI/Z-Image-Turbo", torch_dtype=torch.bfloat16, low_cpu_mem_usage=False)
for n in ("transformer", "text_encoder"):
    apply_group_offloading(getattr(base, n), onload_device=dev, offload_device=torch.device("cpu"), offload_type="leaf_level", use_stream=True, low_cpu_mem_usage=True)
base.vae.to(dev)
inp = ZImageInpaintPipeline(**base.components)

def geometry():
    iw, ih = round(W / F), round(H / F)
    return iw, ih, (W - iw) // 2, (H - ih) // 2, int(min(iw, ih) * OV)

def init_canvas(prev):
    iw, ih, x0, y0, ov = geometry()
    small = prev.resize((iw, ih), Image.LANCZOS)
    a = np.asarray(small)
    padded = np.pad(a, ((y0, H - ih - y0), (x0, W - iw - x0), (0, 0)), mode="symmetric")
    pim = Image.fromarray(padded)
    far = pim.filter(ImageFilter.GaussianBlur(26)); near = pim.filter(ImageFilter.GaussianBlur(6))
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([x0 - ov * 2, y0 - ov * 2, x0 + iw + ov * 2, y0 + ih + ov * 2], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(ov * 2))
    canvas = Image.composite(near, far, m)
    canvas.paste(small, (x0, y0))
    return canvas, small

def color_match(img, small, x0, y0, iw, ih, ov):
    """Iguala luz y color del relleno con el borde de la imagen interior; el efecto se desvanece al alejarse."""
    a = np.asarray(img).astype(np.float32); s = np.asarray(small).astype(np.float32)
    Hh, Ww = a.shape[:2]
    m_in = np.ones((ih, iw), bool); m_in[ov:ih - ov, ov:iw - ov] = False
    band = np.zeros((Hh, Ww), bool); band[max(0, y0 - ov):y0 + ih + ov, max(0, x0 - ov):x0 + iw + ov] = True; band[y0:y0 + ih, x0:x0 + iw] = False
    ref, cur = s[m_in], a[band]
    ratio = np.clip((ref.std(0) + 1e-3) / (cur.std(0) + 1e-3), .6, 1.6)
    corrected = (a - cur.mean(0)) * ratio + ref.mean(0)
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    dx = np.maximum(np.maximum(x0 - xx, xx - (x0 + iw)), 0); dy = np.maximum(np.maximum(y0 - yy, yy - (y0 + ih)), 0)
    w = float(__import__('os').environ.get('CM', .5)) * np.exp(-np.sqrt(dx ** 2 + dy ** 2) / (ov * 2.0))[..., None]
    return Image.fromarray(np.clip(a * (1 - w) + corrected * w, 0, 255).astype(np.uint8))

def harmonize(img, small, x0, y0, iw, ih, ov, k=2.5):
    W, H = img.size
    a = np.asarray(img).astype(np.float32)
    s = np.asarray(small)
    pad = np.pad(s, ((y0, H - ih - y0), (x0, W - iw - x0), (0, 0)), mode="symmetric")
    sig = ov * .8
    yy, xx = np.mgrid[0:H, 0:W]
    dx = np.maximum(np.maximum(x0 - xx, xx - (x0 + iw)), 0); dy = np.maximum(np.maximum(y0 - yy, yy - (y0 + ih)), 0)
    d = np.sqrt(dx ** 2 + dy ** 2)
    w = np.exp(-(d / (ov * k)) ** 2)[..., None]
    for sg in (ov * .8,):          # multiescala: tono global, borde medio y borde fino
        Ls = np.asarray(Image.fromarray(pad).filter(ImageFilter.GaussianBlur(sg))).astype(np.float32)
        Lg = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sg))).astype(np.float32)
        ws = w if sg > ov * .5 else np.exp(-(d / (sg * 2.0)) ** 2)[..., None]
        a = a + ws * (Ls - Lg)
    # detalle (estrellas, ruido, textura): igualar su energia local a la del borde interior
    def hp(x): return x - np.asarray(Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5))).astype(np.float32)
    ha = hp(a); hs = hp(pad.astype(np.float32))
    def energy(h): return np.sqrt(np.asarray(Image.fromarray(np.clip(np.abs(h).mean(2) * 4, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sig))).astype(np.float32) / 4 + 1e-3)
    ea, es = energy(ha), energy(hs)
    ratio = np.clip(es / ea, .25, 1.0)[..., None]
    a = a - ha + ha * (1 - w + w * ratio)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def outpaint(prev, prompt, seed):
    iw, ih, x0, y0, ov = geometry()
    canvas, small = init_canvas(prev)
    mask = Image.new("L", (W, H), 255)
    ImageDraw.Draw(mask).rectangle([x0 + ov, y0 + ov, x0 + iw - ov, y0 + ih - ov], fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(ov / 2))
    img = inp(prompt=prompt + STYLE, image=canvas, mask_image=mask, strength=STRENGTH, width=W, height=H,
              num_inference_steps=STEPS, guidance_scale=0.0, generator=torch.Generator("cpu").manual_seed(seed)).images[0]
    img = color_match(img, small, x0, y0, iw, ih, ov)
    if os.environ.get('HARM', '1') == '1': img = harmonize(img, small, x0, y0, iw, ih, ov)
    alpha = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(alpha).rectangle([ov, ov, iw - ov, ih - ov], fill=255)
    alpha = alpha.filter(ImageFilter.GaussianBlur(ov / 3))
    img.paste(small, (x0, y0), alpha)
    return img

if os.environ.get("IN_FILE"):
    prev = Image.open(os.path.join(OUT, os.environ["IN_FILE"])).convert("RGB")
    jobs = json.loads(os.environ["JOBS"])     # [[out_file, strength, ov, prompt, seed], ...]
    for out, st, o, prompt, sd in jobs:
        STRENGTH, OV = float(st), float(o); t = time.time()
        outpaint(prev, prompt, int(sd)).save(os.path.join(OUT, out))
        print("OK test", out, f"{time.time()-t:.1f}s", flush=True)
    print("DONE", flush=True)
    raise SystemExit

PLAN = json.load(open(os.path.join(OUT, os.environ.get("PLAN", "plan.json")), encoding="utf-8"))
layers, seed = PLAN["layers"], int(PLAN.get("seed", 7))
path = lambda k: os.path.join(OUT, f"{PREFIX}_{k:03d}.png")
start = 0
while os.path.exists(path(start)): start += 1
prev = Image.open(path(start - 1)).convert("RGB") if start else None
for k in range(start, len(layers)):
    t = time.time()
    if prev is None:
        img = base(prompt=layers[k] + " Ultra photorealistic photograph, cinematic light, vivid colors, sharp details, no text.", width=W, height=H, num_inference_steps=STEPS,
                   guidance_scale=0.0, generator=torch.Generator("cpu").manual_seed(seed + k)).images[0]
    else:
        img = outpaint(prev, layers[k], seed + k)
    img.save(path(k)); prev = img
    print(f"OK {PREFIX} {k} {time.time()-t:.1f}s", flush=True)
print("DONE", flush=True)

