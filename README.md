# Eternidad Visual

Zoom infinito continuo, al estilo Zoomquilt: una sola imagen fotorrealista que se adentra en sí misma sin fin. Recorre un bar cósmico, Barcelona, la costa y las calas de Mallorca, cuevas marinas, medusas, un arrecife, una perla, un lago alpino, un cañón con su río, la selva amazónica, la aurora de Islandia y el espacio profundo, y vuelve al bar sin ningún corte.

**En vivo:** https://eternidadvisual.rodd.es

## Cómo se usa
- Arranca solo (crucero automático).
- Rueda, pellizco o mantener pulsado para acelerar o retroceder.
- Arrastrar para moverse; el ratón crea un efecto de lente sutil cuando está quieto.
- No tiene UI, ni marcas, ni sonido.

## Cómo está hecho
- **30 capas** de 1280×704 generadas en local con Z-Image Turbo (Pinokio).
  - Se generan de dentro hacia fuera con factor ×2: cada capa contiene la anterior reducida a la mitad en su centro, repegada píxel a píxel.
  - El relleno inicial es espejado y difuminado, con una máscara de solape del 24 % y ajuste de color en la franja de unión. Así no aparece el efecto "cuadro dentro de cuadro".
- **Cierre del bucle** (`tools/loop.py`): la capa exterior se incrusta en la interior y solo se reinpinta un anillo.
- **Renderer:** Canvas 2D puro.
  - Escala exponencial `2^frac(z)`.
  - Dibuja las capas N-1…N+5 concéntricas, con el alfa exacto de la máscara de generación.
  - Las coordenadas se recentran en cada capa y el índice `z` se envuelve módulo 30.
  - Carga por ventana deslizante.
- **QA** (`tools/qa_continuity.py`): recorre el bucle completo en 609 pasos y mide la diferencia entre fotogramas. Resultado: 0 saltos.

Ver `CLAUDE.md` para las reglas de arquitectura.

© Rodrigo Negrete · [rodrigonegrete.es](https://rodrigonegrete.es)
