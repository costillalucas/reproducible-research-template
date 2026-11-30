# 30/11/2026: retomando después de una semana

Notas de la sesión: la rejilla de 1 µm vista a 1:1, la página "Aislar o recortar", las capturas del 24/11 y la limpieza del disco.

## 1. Rejilla de 1 µm: no se veía en la figura por aliasing del visor

- En `docs/resultados_2026-11-19/azul1000_29x29_reconstruccion.png` no se veían las líneas.
- **Causa:** el píxel reconstruido es de 258 nm, así que un período de 1 µm ocupa ~4 px. En la figura, el zoom de 100 µm da ~3,8 px de pantalla por período al 100 %. Si el visor achica la figura, el período baja de 2 px y las líneas desaparecen o se convierten en moiré.
- `zoom1um.py` muestra el centro (26 µm) sin interpolar, junto con un perfil promediado sobre las columnas → `zoom_1um.png`. Las líneas se ven con claridad.
- Uso: `python3 zoom1um.py <objeto_complejo.npy> <salida.png>`, sobre `AleYLu/reconstrucciones/2026-11-19/azul1000/tam200/objeto_complejo.npy`.
- **Abierto:**
  1. El perfil promediado sobre columnas no muestra un período limpio. La hipótesis es que la rejilla está inclinada ~2,5° respecto de las filas, y en 26 µm de ancho eso corre la línea ~1,1 µm, o sea más de un período. Falta verificarlo.
  2. Parte del moiré diagonal de 15 µm en el panel de 258 µm podría ser aliasing del render. No está probado.

## 2. Aislar o recortar (análisis del 20/11, explicado)

- Página: https://claude.ai/artifact/CecvXCS3Hwa9vJzr6RSGSv (la fuente es `aislar_o_recortar.html`; las imágenes son recortes de `fig_grilla_B20/B40.png` del 20/11).
- **Dudas de método sobre ρ_hp,** sin verificar. Se leen en `codigo/comparar2.py` del 20/11:
  1. El control A–A′ se midió solo en una ventana de 20 px, mientras que B40 se compara en 40 px. No hay control a 40 px.
  2. El pasa-altos corta en σ = 3 µm y la esfera mide 5 µm, así que ρ_hp mide bordes y textura.
  3. `gaussian_filter(mode="wrap")` sobre la ventana de A, que no es periódica, crea estructura falsa en los bordes.
- **Prueba propuesta:** autoconsistencia de las mitades de LEDs de B, para distinguir un sesgo de ruido.

## 3. Capturas del 24/11: el eje está corrido, igual que en el flat

- Las tres capturas son en rojo, 29x29, ROI 4064,842, z 143,5 nominal y tope de 2048 ms, con sus oscuros:
  - `red` (15:03): otro campo, distinto de `red.a`;
  - `red-2` (15:50): otro campo más;
  - `red-fondo` (16:47): sin partículas, solo el polvo fijo de la óptica.
- No se hizo prueba de centrado: `captura.json` copia el centro de la prueba `red.b-prueba-1405` del 20/11.
- **Prueba de arcos** (`arcos_24-11.py`, el mismo script del 20/11): cociente LED de borde / LED del eje en los bordes de la ROI.

  | captura | (15,15) arriba | (19,15) abajo |
  |---|---|---|
  | `red.a` del 20/11 (centrada) | 0,01 | 0,10 |
  | `red.a-sinmuestra` del 20/11 (corrida −0,23 pasos) | 0,12 | 0,00 |
  | `red` del 24/11 | 0,11 (centro 0,14) | 0,00 |
  | `red-2` del 24/11 | 0,12 (centro 0,14) | 0,00 |
  | `red-fondo` del 24/11 | 0,10 (centro 0,13) | 0,00 |

- **Lectura:** las tres tomas del 24/11 tienen el eje corrido en la misma dirección que el flat sin muestra del 20/11, quizás un poco más.
  - Como son consistentes entre sí, `-fondo` sirve como flat para `red` y `red-2`.
  - Para reconstruir hay que medir el centro en estas capturas, no usar el del 20/11.
  - Esto contradice la hipótesis de la cuña del 20/11 (que la muestra desvía el eje).
- Vista del LED del eje en las seis tomas: `eje_24_11.png`.
- **Pendiente para Lucas:** dónde se tomó `-fondo`, y qué cambió entre el 20/11 y el 24/11.

## 4. Limpieza del disco (de 4,8 a 53 GB libres)

Los informes y las copias de lo valioso quedaron fuera del repo, en `~/Documents/LucasC/`:

| informe | qué cubre |
|---|---|
| `archivo_test_2023-2025/` | `ptyco-full-simulator/test/` (simulaciones de 2023–2025) |
| `archivo_results_repo/` | `results/` de este repo; lista de borrado en `borrar_archivos.txt` |
| `archivo_datos_simulador/` | `AleYLu_recortada_recortada`, `Muestra_*` y `Reconstruccion/Juan` (este último no es de Lucas y no se tocó) |

- **Borrado** (con la aprobación de Lucas):
  - `test/13x13_simulada*`, `test/results` y lo derivado de `test/data_source`;
  - 1142 binarios de `results/`;
  - las reconstrucciones descomprimidas del elefante de diciembre de 2025 (el `.tar.xz` se conservó);
  - los TIFF de ACEITE;
  - `muestra_2025-07-15`.
- **Pendiente (paso 2), unos 38 GB sin otra copia que hay que respaldar antes de liberar:**
  - `Muestra_0.22_gxL` (la única huella de la captura del 09/04/2026);
  - `Muestra_0.05_gxL`;
  - `Muestra_2026-07-08`;
  - `test/data_source/real_sample_images` (crudos de julio de 2025);
  - el `.tar.xz` del elefante.
- **Las capturas crudas de septiembre y octubre de 2026 ya no están en el disco** (Lucas las borró). Los preprocesados que quedan en `results/` son la única copia y se conservaron.
