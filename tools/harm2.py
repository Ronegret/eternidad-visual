import numpy as np
from PIL import Image, ImageFilter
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
if __name__ == "__main__":
    Z='/mnt/user-data/uploads/omniverse-zoom/zoom/'
    iw,ih,x0,y0=640,352,320,176; ov=int(352*.24)
    small=Image.open(Z+'layer_009.png').convert('RGB').resize((iw,ih),Image.LANCZOS)
    img=Image.open(Z+'layer_010.png').convert('RGB')
    out=harmonize(img,small,x0,y0,iw,ih,ov)
    s=Image.new('RGB',(1280,352)); s.paste(img.resize((640,352)),(0,0)); s.paste(out.resize((640,352)),(640,0)); s.save('/home/claude/shots/harm2.jpg',quality=90)
    out.crop((200,80,1080,620)).save('/home/claude/shots/harm2c.jpg',quality=90)
