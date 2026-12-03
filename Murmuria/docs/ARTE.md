# Dirección de arte — estilo «Paper Mario» (hojas recortadas)

> Recordatorio fijo del proyecto. No afecta al motor (Fases 0-2); condiciona la UI desde la Fase 3.

**Idea:** todo el mundo está hecho de **papel recortado**: figuras planas con grosor cero, pegadas
sobre un escenario de cartón, que se doblan, giran y se deslizan como hojas.

## Reglas visuales
- **Sprites planos 2D** (PNG con transparencia), sin sombreado interno. Contorno blanco fino (borde de recorte)
  y **sombra proyectada** suave y desplazada, generada al cargar (no dibujada a mano).
- **Habitantes del minimapa** = figuritas recortadas (un sprite H y uno M, como pide el diseño), con un
  círculo/disco de color debajo para el nivel 🟡🟠🔴. Se mueven con un ligero **balanceo** (rotación ±3°).
- **Casas y puestos** = cartulinas verticales "pegadas" al escenario en dos filas, con **pestañas dobladas**
  (parte inferior plegada) para dar profundidad.
- **Cartas** = hojas de papel: aparecen **deslizándose/girando** (efecto de voltear con `scale_x = cos(θ)`),
  al elegir una las otras se "arrugan" o caen; la de apuesta/especial con papel de otro color/textura.
- **Transiciones entre rondas** = **pasar de página** (la hoja se pliega y revela la siguiente), no fundidos.
- **Colores de creencia** (🟡🟠🔴) = tinta/lápices sobre papel: legibles incluso con el fondo de cartón.
- **Escenario** en 2-3 capas con **parallax** mínimo (cielo de papel, casas, suelo con textura de cartulina).
- **Tipografía**: manuscrita/rotulada, como etiquetas pegadas.
- **Paleta**: papel crema, cartón marrón, tintas saturadas para señales (rojo rumor, verde confianza).

## Cómo lo soporta la arquitectura
- El motor emite una lista de **eventos con tiempo** (`contacto`, `cierre`, `sube`, `ignorado`; ver `propagar`)
  → la UI solo los reproduce: cada `contacto` = una **tira de papel** (línea animada) del emisor al receptor.
- `estado_visual(negocio)` ya devuelve excelente/bueno/regular/malo/crítico/cerrado → cambia el sprite del puesto
  (puesto lleno de mercancía de papel → puesto vacío → cerrado con cartel).
- La UI nunca decide reglas: solo dibuja. Cambiar el estilo no toca el motor.

## Plan de arte por fase
- **Fase 3:** rectángulos de papel con sombra y contorno (placeholders) + animación de giro de carta y pasar de página.
- **Fase 6:** sprites definitivos (Krita/LibreSprite): 2 habitantes, 4 NPC con rol, 6 puestos × 6 estados, retratos, viñetas.
