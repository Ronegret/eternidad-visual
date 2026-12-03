"""QA de continuidad: avanza el zoom en pasos pequeños y mide la diferencia entre fotogramas consecutivos.
Un zoom continuo da diferencias suaves; un salto (costura/pop) aparece como pico."""
import asyncio, sys, io
import numpy as np
from PIL import Image
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else 'file:///home/claude/ev/web/index.html'
STEP = float(sys.argv[2]) if len(sys.argv) > 2 else 0.05
VW, VH = (int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else '960x540').split('x'))

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': VW, 'height': VH})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(3500)
        n = await pg.evaluate('__EV.L.length')
        await pg.evaluate("(()=>{const S=__EV.S;S.lastInput=1e9;S.v=0;S.auto=0;S.tx=S.ty=0;S.panX=S.panY=0;S.mouseIn=false;})()")
        prev = None; diffs = []; frames = []
        z = 0.0
        while z < n + 0.5:
            await pg.evaluate(f"(()=>{{const S=__EV.S;S.z={z % n};S.v=0;S.auto=0;S.lastInput=S.t+1e9;S.t=Math.max(S.t,3);S.panX=S.panY=S.tx=S.ty=0;}})()")
            await pg.wait_for_timeout(140)
            buf = await pg.screenshot(type='jpeg', quality=80)
            im = np.asarray(Image.open(io.BytesIO(buf)).convert('L').resize((240, 135)), dtype=np.float32)
            if prev is not None: diffs.append((round(z, 3), float(np.abs(im - prev).mean())))
            if abs((z * 4) - round(z * 4)) < 1e-6: frames.append(Image.open(io.BytesIO(buf)).convert('RGB').resize((240, 135)))
            prev = im; z = round(z + STEP, 4)
        d = np.array([x[1] for x in diffs]); med = float(np.median(d))
        spikes = [x for x in diffs if x[1] > max(3 * med, med + 6)]
        print(f'capas={n} pasos={len(diffs)} diff_mediana={med:.2f} diff_max={d.max():.2f} picos={len(spikes)}')
        for z, v in spikes[:30]: print(f'  PICO z={z} diff={v:.2f}')
        cols = 8; rows = (len(frames) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 240, rows * 135))
        for i, f in enumerate(frames): sheet.paste(f, ((i % cols) * 240, (i // cols) * 135))
        sheet.save('/home/claude/shots/qa_strip.jpg', quality=80)
        print('errores JS:', errs)
        await b.close()
asyncio.run(main())
