# Arquitectura del Proyecto: Experiencia de Zoom Infinito (Tipo Zoomquilt)

## Objetivo Principal
Construir una aplicación web interactiva que muestre una única experiencia visual de zoom infinito continuo. El usuario debe poder hacer zoom in y zoom out de forma fluida (rueda del ratón, gestos táctiles o botones) descubriendo nuevas escenas anidadas unas dentro de otras sin cortes visibles ni pérdida de resolución.

## Reglas Técnicas Estrictas (NO DESVIARSE)
1. **Matemática de Escala Exponencial:** El zoom NO debe ser lineal. Usa interpolación exponencial (`scale = baseScale * Math.pow(zoomFactor, depth)`) para que la velocidad visual del zoom se perciba constante en cualquier nivel de profundidad.
2. **Sistema de Capas Anidadas (Nested Tiles / LOD):**
   - Cada nivel de profundidad `N` contiene una imagen/escena de alta resolución.
   - El nivel `N+1` está posicionado y escalado exactamente dentro de una región de anclaje (coordenadas `x, y, scale`) del nivel `N`.
   - **Gestión de Memoria (Crucial):** Renderiza únicamente el nivel actual, el nivel inmediatamente anterior (`N-1`) y el siguiente (`N+1`). Descarga o pausa los demás niveles fuera del rango visible para evitar colapsar la RAM/GPU del navegador.
3. **Transición sin Costuras (Seamless Blending):**
   - Aplica una máscara de desvanecimiento radial o suavizado en los bordes de cada capa hija (`N+1`) para que se funda orgánicamente con la capa padre (`N`).
4. **Precisión de Coordenadas:**
   - Evita el desbordamiento de números flotantes (`floating-point precision loss`) en zooms muy profundos re-centrando el origen de coordenadas (`0,0`) cada vez que el usuario cruza un umbral de nivel completo.

## Flujo de Trabajo para Claude
- Antes de proponer librerías pesadas, prioriza HTML5 Canvas / WebGL puro o React + TypeScript ligero.
- Cuando te pida añadir contenido, pregúntame si será mediante **imágenes pre-generadas (outpainting)** o **generación dinámica por API**, y adapta el cargador de niveles a ese formato.
- Mantén siempre la fluidez a 60 FPS como prioridad máxima.

---

## Cómo está implementado hoy (Eternidad Visual)

- **Contenido:** imágenes pre-generadas por *outpainting* en local (Z-Image Turbo, `ZImageInpaintPipeline`, RTX 5070) con `tools/outpaint.py`. Se genera de DENTRO hacia FUERA: `layer_000` es la más profunda; cada `layer_k+1` contiene `layer_k` reducida a 1/2 en su centro, re-pegada píxel a píxel con una máscara alfa (solape `OV = 0.24` del lado menor, desenfoque `ov/3`).
- **Anti "cuadro dentro del cuadro":** el anillo a rellenar se inicializa con la prolongación en espejo (desenfocada) de los bordes de la imagen interior, `strength = 0.9`, y la perspectiva de cámara se mantiene entre capas; los cambios de perspectiva solo ocurren a través de objetos-marco (televisor, perla, farol, ala de mariposa…).
- **Bucle infinito:** `tools/loop.py` pega la capa más exterior en el centro de la más profunda y repinta solo un anillo intermedio, así que la última capa desemboca en la primera sin corte (`z` módulo N).
- **Render (`index.html`):** Canvas 2D. Para un zoom `z`: `j = floor(z) mod N`, `s = 2^frac(z)`; se dibuja la capa `j-1` (ampliada fuera de pantalla) y después `j, j+1, …` a escala `base·s/2^i`, todas concéntricas. Cada capa lleva en su canal alfa EXACTAMENTE la máscara con la que se pegó al generarse (la crea `build.py`), por lo que la composición es idéntica antes y después de cada cambio de nivel.
- **Memoria:** solo se decodifican las capas en la ventana `[j-2, j+7]` (en anillo); el resto se libera.
- **Interacción sin interfaz:** crucero lento automático; rueda/pellizco para avanzar o retroceder; mantener pulsado acelera; arrastrar/ratón = mirar (paralaje); lente sutil bajo el ratón en reposo; `prefers-reduced-motion` respetado.
- **Compilar:** `python3 build.py <carpeta_capas> layer` → `web/index.html` + `web/assets/zNN.webp` (y una versión de archivo único).
