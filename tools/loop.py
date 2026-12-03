"""Cierra el bucle infinito: el centro de la capa mÃ¡s profunda pasa a contener la capa mÃ¡s exterior.
Solo se repinta un anillo intermedio; la periferia de la capa 0 no cambia, asÃ­ que todo sigue encajando."""
import os, sys, json, shutil
import torch
from PIL import Image, ImageFilter, ImageDraw
from diffusers import ZImagePipeline, ZImageInpaintPipeline
from diffusers.hooks import apply_group_offloading

OUT = os.path.dirname(os.path.abspath(__file__))
F = 2.0
PREFIX = os.environ.get("PREFIX", "layer")
files = sorted(f for f in os.listdir(OUT) if f.startswith(PREFIX + "_") and f.endswith(".png") and f.count(".") == 1)
inner, outer = os.path.join(OUT, files[0]), os.path.join(OUT, files[-1])
if not os.path.exists(inner + ".orig.png"): shutil.copy(inner, inner + ".orig.png")
L0 = Image.open(inner + ".orig.png").convert("RGB"); Ln = Image.open(outer).convert("RGB")
W, H = L0.size
iw, ih = round(W / F), round(H / F); x0, y0 = (W - iw) // 2, (H - ih) // 2
small = Ln.resize((iw, ih), Image.LANCZOS)
canvas = L0.copy(); canvas.paste(small, (x0, y0))
ov = int(min(iw, ih) * float(os.environ.get("OV", .24)))
R = float(os.environ.get("RING", .72))           # borde exterior del anillo a repintar (fracciÃ³n del lado)
rw, rh = int(W * R), int(H * R); rx, ry = (W - rw) // 2, (H - rh) // 2
mask = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(mask); d.rectangle([rx, ry, rx + rw, ry + rh], fill=255); d.rectangle([x0 + ov, y0 + ov, x0 + iw - ov, y0 + ih - ov], fill=0)
mask = mask.filter(ImageFilter.GaussianBlur(ov / 2))

dev = torch.device("cuda")
base = ZImagePipeline.from_pretrained("Tongyi-MAI/Z-Image-Turbo", torch_dtype=torch.bfloat16, low_cpu_mem_usage=False)
for n in ("transformer", "text_encoder"):
    apply_group_offloading(getattr(base, n), onload_device=dev, offload_device=torch.device("cpu"), offload_type="leaf_level", use_stream=True, low_cpu_mem_usage=True)
base.vae.to(dev)
inp = ZImageInpaintPipeline(**base.components)
prompt = os.environ.get("BRIDGE", "Photograph of a luminous wormhole tunnel in deep space whose glowing center opens like a round window onto a cozy cosmic bar with warm amber lamps and a wooden counter, swirling violet and gold light, seamless, photorealistic, no text.")
img = inp(prompt=prompt, image=canvas, mask_image=mask, strength=1.0, width=W, height=H, num_inference_steps=9, guidance_scale=0.0, generator=torch.Generator("cpu").manual_seed(4242)).images[0]
alpha = Image.new("L", (iw, ih), 0); ImageDraw.Draw(alpha).rectangle([ov, ov, iw - ov, ih - ov], fill=255); alpha = alpha.filter(ImageFilter.GaussianBlur(ov / 3))
img.paste(small, (x0, y0), alpha)
# fuera del anillo, la capa original exacta (para que siga encajando con la capa 1)
keep = Image.new("L", (W, H), 255); ImageDraw.Draw(keep).rectangle([rx + ov, ry + ov, rx + rw - ov, ry + rh - ov], fill=0); keep = keep.filter(ImageFilter.GaussianBlur(ov / 3))
img.paste(L0, (0, 0), keep)
img.save(inner)
print("LOOP OK", files[0], "<-", files[-1], flush=True)

