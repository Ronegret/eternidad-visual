# Eternidad Visual

Zoom infinito continuo, al estilo Zoomquilt: una sola imagen fotorrealista que se adentra en sí misma sin fin. Recorre un bar cósmico, un velero que sale de Barcelona, la costa y las calas de Mallorca, cuevas marinas, medusas, un arrecife, una perla, un lago alpino, un cañón con su río, Koh Samui, Bangkok, Chiang Mai, Santiago de Chile, Valdivia, la Isla de Pascua, la aurora de Islandia y el espacio profundo, y vuelve al bar sin ningún corte.

**En vivo:** https://eternidadvisual.rodd.es

## Cómo se usa
- Arranca solo (crucero automático).
- Scroll (rueda o deslizar en móvil) para entrar o volver; pellizco; mantener pulsado para acelerar.
- Menú translúcido (arriba a la derecha) con la idea, cómo se hizo y el autor.
- Arrastrar para moverse; el ratón crea un efecto de lente sutil cuando está quieto.
- Sin marcas sobre la imagen y sin sonido.

## Cómo está hecho
- **48 capas** de 1280×704 generadas en local con Z-Image Turbo (Pinokio).
  - Se generan de dentro hacia fuera con factor ×2: cada capa contiene la anterior reducida a la mitad en su centro, repegada píxel a píxel.
  - El relleno inicial es espejado y difuminado, con una máscara de solape del 24 %, ajuste de color y armonización de tono y detalle en la franja de unión. Prompts encadenados: luz y cielo cambian de forma gradual entre capas vecinas. Los cambios de mundo pasan por objetos reales (ojo de obsidiana, esfera de cristal, pompa de jabón, ventana de templo, espejo, boya de cristal…).
- **Cierre del bucle** (`tools/loop.py`): la capa exterior se incrusta en la interior y solo se reinpinta un anillo.
- **Renderer:** Canvas 2D puro.
  - Escala exponencial `2^frac(z)`.
  - Dibuja las capas N-1…N+5 concéntricas, con el alfa exacto de la máscara de generación.
  - Las coordenadas se recentran en cada capa y el índice `z` se envuelve módulo 30.
  - Carga por ventana deslizante.
- **QA** (`tools/qa_continuity.py`): recorre el bucle completo paso a paso y mide la diferencia entre fotogramas para detectar saltos.

Ver `CLAUDE.md` para las reglas de arquitectura.

© Rodrigo Negrete · [rodrigonegrete.es](https://rodrigonegrete.es)
