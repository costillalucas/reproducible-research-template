# Eje de iluminación entre días (22/10 – 24/11/2026)

Objetivo: medir cómo se movió el eje de iluminación (qué LED queda bajo el eje óptico, con precisión de fracción de paso)
entre días y entre tomas. Se usan todas las pruebas de centrado (`*-prueba-*`) y, como control, todas las capturas
completas desde el 20/10. La idea es poder borrar después las carpetas crudas de las pruebas (4,9 GB con sus oscuros)
sabiendo qué se pierde.

Todo se midió con el código del laboratorio: `scripts/precaptura.py centro`, versión del repo al 01/12, sin cambios.
No se escribió nada en `~/Documents/AleYLu/imagenes_tomadas` (solo lectura).

## Archivos

| archivo | qué es |
|---|---|
| `centros.csv` | **tabla final**: una fila por carpeta (48 pruebas, 66 capturas completas, 6 filas que solo están en el registro) |
| `eje_entre_dias.png` | figura: eje en filas y en columnas, en orden cronológico, referido a un ROI fijo |
| `medir_centros.py` | corre `precaptura centro` sobre cada carpeta (4 procesos, ~10 min) → `centros_crudo.csv` + `logs/` |
| `medir_b_extendido.py` | control: el método fino (b) forzado hasta 0,40 paso donde precaptura usó solo (a) → `centros_b_extendido.csv` + `logs_b_extendido/` |
| `perfiles_borde.py`, `perfiles_borde.txt` | control sin ajuste: cociente LED de borde / LED del eje a lo largo del ROI (dice si un arco entra en el ROI) |
| `analizar.py` | une todo, decide en los casos de conflicto, calcula el eje referido al ROI fijo, compara con el registro → `centros.csv`, figura, `resumen_numeros.txt` |
| `logs/*.txt` | salida completa de precaptura para cada carpeta (comando incluido) |

Para regenerar: `python3 medir_centros.py && python3 medir_b_extendido.py && python3 analizar.py`.

### Columnas de `centros.csv`

- `desvio_fila`, `desvio_col` (± `u_fila`, `u_col`): posición del eje respecto del LED (17,15), en pasos de LED, **en el ROI de esa toma**.
  Es el número que da precaptura (filas ↔ OffsetY, columnas ↔ OffsetX).
- `A_fila`, `A_col` (± `uA_*`): el mismo eje **referido al ROI 4000,1942** (el bueno del 21/10):
  A = 17 (o 15) + desvío + (Offset_ref − Offset) / s, con s = px de ROI por paso (ver Método 3).
  Sirve para comparar tomas hechas con ROIs distintos. `A_*_alt` usa el otro valor posible de s a z ≈ 143,5.
- `fuente`: `(b)` simetría de pares (fino), `(a)` ajuste de arcos (grueso), `(b ext)` / `media`: decisión de `analizar.py` (columna `decision`).
- `metodo`: si es prueba, captura completa o solo registro. `reg_fila`, `reg_col`: lo que quedó guardado en su momento
  (`~/Documents/AleYLu/chequeos/<carpeta>/centro.json`).
- `estado`: OK / CORREGIR (veredicto de precaptura), VACIA, NO MEDIBLE, CRUDO BORRADO, R ANÓMALO.

## Método y sus límites

1. **Dos métodos dentro de precaptura.**
   - (a) ajusta el borde de campo claro/oscuro de los LEDs de borde. Es fiable cuando los arcos entran en el ROI (eje corrido).
   - (b) usa la simetría de los pares opuestos. Es fiable cerca del centro; precaptura lo usa solo si |a| < 0,12.
   - Donde hay ambos, (a) − (b) tiene mediana −0,001 y dispersión robusta 0,031 pasos (195 componentes). Esa es la
     incertidumbre que se asigna a (a).
   - Hay colas: en 7 tomas centradas (4 flats sin muestra del 23/10, 30/10 y 03/11, y el azul del 30/10 12:28),
     (a) da +0,12 a −0,13 y precaptura las marcó CORREGIR.
   - El control sin ajuste (`perfiles_borde.txt`) muestra que esas tomas tienen el mismo perfil de borde que la captura
     centrada del mismo día. Entonces (a) estaba sesgado, y se usa (b) forzado (+0,022 a +0,028).
   - Al revés, lejos del centro (b) forzado da cualquier cosa: en 30/10 red-b, (a) −0,31 está confirmado por los arcos
     y (b) da +0,05. Por eso la regla no es automática: cada caso de conflicto está en `DECISION` en `analizar.py`, con su razón.
2. **Verde: no resuelto.** En las dos tomas verdes, el arco de (16,15) entra en el ROI, así que el eje está corrido, pero
   (a) y (b) forzado discrepan (0,14 contra 0,06, y 0,19 contra 0,07). Se informa la media ± la semidiferencia.
3. **Conversión entre ROIs (s, px de ROI por paso):**
   - **z ≈ 102** (nominal; físico ~99,5): s = 3538, la calibración del 21/10. Los dos cambios de ROI grandes con arcos
     dentro del ROI la confirman. El 20→21/10, al mover el ROI −1098 px, el eje medido se movió −995 px (91 %).
     El 30/10, con +1092 px, se movió +1186 px (109 %), aunque ahí también cambió el campo. Se asigna ±8 %.
   - **z ≈ 143,5: no está resuelto.** En las 5 secuencias de pruebas con ROI movido (17/11, 19/11, 20/11), el eje medido
     se corrió solo el **40–80 % del movimiento del ROI** (`resumen_numeros.txt`). Esto da un s efectivo de 4559 px/paso
     (1σ 4133–5083), contra 2639 del ajuste de arcos y 3224 del modelo de pupila de entrada a 324 mm.
   - Mover el ROI es solo cambiar la ventana de lectura del sensor, así que el desvío debería cambiar el 100 %. Que
     cambie menos sugiere que **precaptura sobreestima el desvío a esta z** (en un factor ~1,3–2,5). Eso explicaría por
     qué el centrado del 17/11, el 19/11 y el 20/11 necesitó 2–3 iteraciones cada vez. No está verificado.
   - En la tabla, `A_*` usa 4559 y `A_*_alt` usa 2640; la incertidumbre `uA` incluye esa diferencia.
   - **Consecuencia:** a z ≈ 143,5 solo son sólidas las comparaciones hechas con el mismo ROI. Las comparaciones entre
     ROIs distintos tienen un error de escala de hasta ~±50 %.
4. **No comparar A entre z ≈ 102 y z ≈ 143,5.** La referencia geométrica cambia con z.
5. Las pruebas del 17/11 a las 16:28 y 16:59 tenían solo el 3×3 central. A z 143,5 esos LEDs quedan todos en campo claro,
   así que no hay arco que medir: son **NO MEDIBLES** (el ajuste da w 10 px y s 9500 px/paso, valores sin sentido).
   La de 16:32 tiene la mitad de los LEDs de borde: sale solo con (a), con la cruz incompleta. Es poco fiable.

## Resultados (hechos medidos)

### 0. Inventario

- **48 carpetas de prueba** (96 contando sus `-dark`).
  - Vacías (8 KB, solo `captura.json`): `2026-10-22-prueba-1703` y `2026-10-22-prueba-1750`.
  - No medibles: `2026-11-17.1025ms-prueba-1628` y `-1659`.
  - Con radio de campo claro anómalo para el rojo (¿otra óptica?): `2026-11-13-prueba-1153` (R 1,04 contra 1,21 pasos),
    `-1206` (1,10; según las notas del 13/11 es la prueba **sin objetivo**), `-1214` (1,53) y
    `2026-11-18.2048ms-grilla.c-prueba-1458` (1,58 contra 1,77). Su centro igual se informa, pero no se usa en las conclusiones.
- **Capturas completas sin imágenes:** `2026-11-17.1025ms` (el registro tiene un centro calculado con el código viejo,
  no fiable) y `2026-10-27-zeiss-referencia` (es otro formato). Los flats azules del 19/11 (`sinmuestra.azul.500/.1000`)
  no son medibles: el ajuste de arcos no converge.
- **Solo en el registro** (el crudo ya no está): `2026-10-23-prueba-1301`, `2026-10-23-blue-prueba-1847` (tomada el 23/10
  a las 18:47 y chequeada el 27/10), `2026-10-27-blue-prueba-1536`, `2026-10-27-blue-b-prueba-1716` y `-1727`.

### 1. Registro contra re-medición

- En 35 de 36 carpetas con `centro.json`, el valor re-medido hoy coincide con el registrado (|Δ| ≤ 0,0005 paso).
- La excepción es `2026-11-17.1025ms-prueba-1632`, registrada con la calibración de z 102 antes del arreglo del 17/11
  (Δ 0,4 paso). El registro de 1628 tiene el mismo problema.
- **El número guardado es reproducible:** lo que se guardó en su momento es lo mismo que da hoy el crudo con el mismo código.

### 2. Prueba de centrado contra la captura que le sigue (mismo ROI y color)

- Hay 34 pares de prueba seguida de una captura con muestra. En 26 la diferencia es ≤ 0,004 paso en filas y en
  columnas, y en 28 es ≤ 0,006 (las pruebas sin muestra 1322/1324 del 30/10 contra `red-c`).
- Excepciones:
  - las 3 pruebas de radio anómalo del 13/11 (0,06–0,14) y la 1458 del 18/11 (0,013, también con R anómalo): no eran
    de la misma configuración;
  - `2026-11-13-prueba-1224`: 0,021, solo en columnas. Es la bimodalidad de columnas del 13/11 (sección 3);
  - fuera de estos pares, `2026-10-27-blue-prueba-1536` (solo registro) da +0,12 respecto de las pruebas y el flat
    posteriores de ese día. En su chequeo, (a) y (b) discrepaban;
  - **`2026-11-20.2048ms-red.b-prueba-1405` (+0,040) contra la captura `red.b` de 17:43 (−0,046).**
    `red.b` se tomó con el eje 0,086 paso más abajo que lo que dice su `captura.json`. Coincide con la prueba sin muestra
    de 16:36 (−0,044). **Para reconstruir `red.b` hay que usar −0,046, no el centro copiado de la prueba de 14:06.**
- Las capturas del 24/11 (`red`, `red-2`, `red-fondo`) no tienen prueba y su `captura.json` copia el centro de 1405 (+0,040).
  Medidas sobre la captura completa (método distinto: precaptura sobre la captura, columna `metodo`), dan
  **−0,351, −0,359 y −0,312 (a)**. Coincide con la prueba de arcos de `docs/resultados_2026-11-30/arcos_24-11.py`:
  el cociente de (15,15) arriba es 0,10–0,12, igual que el flat del 20/11, y `perfiles_borde.txt` muestra lo mismo.

### 3. Deriva a z ≈ 102 (21/10 – 13/11), rojo

- Referido al ROI fijo, **A_fila = 16,99–17,02 y A_col = 14,98–15,02 en todas las tomas rojas válidas** (unas 70).
  Eso incluye dos cambios de ROI (4000,1942 → 4000,874 → 3968,1966).
- Dentro de un mismo día, el rango en filas es ≤ 0,015 paso.
- En columnas, el 13/11 (18 tomas en 8 h) alterna entre −0,010 y +0,011…+0,014. Es un rango de 0,025 paso, bimodal,
  y no sé si es real o una ambigüedad del método.
- Entre días: 0,006–0,027 paso. Escala: 1 paso = 6 mm en la matriz, así que 0,01 paso = 0,06 mm.
- El −0,31 del 30/10 (`red`, `red-b` en ROI 4000,874) **no es una deriva**: ese ROI era el centrado para el azul.
  Referido al ROI fijo da A_fila 16,99, igual que los demás días.

### 4. Color (z ≈ 102, mismo ROI)

- Pares del mismo día:
  - 23/10, 18:42–18:47, ROI 4000,1942: rojo +0,019; verde +0,10 ± 0,04; azul +0,302 (solo registro, (a)).
  - 13/11, `zonarojo`/`zonaverde`/`zonaazul`, ROI 3968,1966: rojo +0,015; verde +0,13 ± 0,06; azul +0,316 (a).
  - Del 27 al 30/10, el azul centrado en ROI 4000,874 da A_fila 17,33. El rojo en ese mismo ROI da −0,31 (A 16,99).
- **Corrimiento medido: azul − rojo = +0,29 a +0,34 paso (1,7–2,0 mm); verde − rojo = +0,08 a +0,11 (±0,05).**
  Todo es en filas: en columnas, ≤ 0,01.
- Comparación con los offsets de dado medidos el 01/10 en el flat de 28/09 (R +1,06, G +0,63, B +0,15 mm en filas):
  - el signo coincide (el eje sube en filas donde el dado está más bajo);
  - la magnitud no: el dado predice B − R ≈ 0,15 paso (0,9 mm) y G − R ≈ 0,07 paso, y se mide aproximadamente el doble
    en azul.
  - **Abierto.**

### 5. z ≈ 143,5 (17/11 – 24/11)

Estas comparaciones usan el mismo ROI, sin depender de s:

| comparación | ROI | resultado |
|---|---|---|
| 18/11 todo el día (9:46–15:29), rojo, 8 tomas | 4160,1626 | +0,013 a +0,019 en filas (estable; 1458 da +0,030, R anómalo) |
| rojo 18/11 → azul 19/11 13:06 | 4160,1626 | +0,017 → +0,156 (a); el perfil de borde confirma el arco dentro del ROI |
| azul 19/11 13:22–15:13 → rojo 20/11 12:04 | 4160,1008 | +0,040…+0,045 → +0,073 |
| rojo 20/11: 12:10 → 14:06 → 16:36 → 17:43 | 4064,842 | +0,030 / +0,033 → +0,040 → **−0,044 → −0,046** |
| rojo 20/11 → rojo 24/11 | 4064,842 | +0,03 / −0,05 → **−0,35** |

- Con s efectivo, el rojo del 17–18/11 da A_fila 17,08–17,10 y el del 20/11 a la mañana 17,27–17,28, un salto de +0,19.
  Con s = 2640 serían +0,29.
- El color y el día cambian juntos entre el 18 y el 20/11. Por eso **no se puede separar un corrimiento físico de un
  efecto de color**: a z 143,5 no hay ningún par rojo/azul del mismo día con el mismo ROI.

### 6. Con muestra contra sin muestra (11 pares del mismo día y ROI)

| día | con muestra | sin muestra | diferencia |
|---|---|---|---|
| 21/10, 22/10, 23/10, 03/11, 06/11, 12/11, 13/11 (z 102, rojo) | +0,006…+0,024 | +0,015…+0,024 (corregidos los de (a)) | ≤ 0,015 |
| 30/10 red-b (ROI 874) | −0,309 | −0,313 | 0,00 |
| 30/10 red-c | +0,027 | +0,025 / +0,027 | 0,00 |
| 18/11 (z 143,5) | +0,013 | +0,014 | 0,00 |
| **20/11 red.a / red.b, flats de 13:02 y 14:31** | **+0,033 / +0,040** | **−0,228 / −0,223 (a)** | **−0,26** |
| 20/11 16:36 (prueba sin muestra) → `red.b` 17:43 | −0,046 | −0,044 | 0,00 |
| 24/11 | −0,351 / −0,359 | −0,312 (`fondo`) | +0,04 |

- **Solo los dos flats del 20/11 a la mañana se apartan.** En los otros 10 pares, sacar la muestra no movió el eje
  más que ~0,015 paso (z 102) o ~0,04 (24/11).
- **Corrección de este estudio a resultados anteriores:** los flats del 23/10, 30/10 (red-c) y 03/11 que precaptura
  marcó corridos (+0,12…+0,13) estaban centrados. Era el sesgo de (a); ver Método 1.

## Interpretación (separada de lo medido)

1. **Deriva día a día.**
   - A z ≈ 102, durante tres semanas, el eje rojo se mantuvo dentro de ±0,015 paso (±0,09 mm de matriz). Eso es el
     doble de fino que la tolerancia de centrado de 0,05.
   - A z ≈ 143,5 hubo saltos reales grandes:
     - entre el 18 y el 20/11: +0,2 a +0,3 paso en filas, confundido con el color;
     - el 20/11 entre las 14:06 y las 16:36: −0,086;
     - entre el 20 y el 24/11: −0,39.
   - Todos son en filas; en columnas, ≤ 0,05.
   - El sistema era estable hasta que se movió la matriz (13–17/11). Desde entonces, algo en filas se mueve.
   - Candidatos: la matriz recién recolocada (apoyos, inclinación de ~0,3°), o la muestra/el portamuestras.
   - Los datos no distinguen entre ellos. Lo que sí descartan es que pase "siempre al sacar la muestra".
2. **Dentro de un día.** Con la configuración quieta, la prueba y la captura que le sigue coinciden en ≤ 0,004 paso,
   incluso a lo largo de 8 h el 13/11. La excepción del 20/11 por la tarde muestra que el eje puede saltar a mitad de
   jornada. Por eso **una prueba al principio del día no alcanza**: conviene medir el centro sobre cada captura
   completa, que siempre contiene los LEDs de borde, así que no hace falta una toma extra.
3. **Hipótesis de la cuña** (que la muestra desvía la luz):
   - Con estos datos, no se sostiene como explicación general: solo 1 de 11 pares la muestra.
   - El 24/11, la toma sin muestra (`fondo`) está tan corrida como las de muestra.
   - El 20/11, la prueba sin muestra de 16:36 coincide con la captura con muestra de 17:43.
   - Lo que pasó con los flats del 20/11 a la mañana sigue sin explicación. Pregunta para Lucas: dónde estaba la platina
     en esos flats y en la prueba de 16:36, y qué se tocó entre las 14:06 y las 16:36.
4. **Color.** El corrimiento azul/verde respecto del rojo es estable y reproducible a z 102. Va en la dirección de los
   offsets de dado, pero es ~2 veces más grande. Antes de usarlo en la reconstrucción conviene explicar ese factor.
   Una posibilidad, no verificada, es un efecto cromático de la óptica que se suma al dado.
5. **Método a z 143,5.** La desproporción de 40–80 % entre el movimiento del ROI y el cambio del desvío es lo más
   importante que dejan las pruebas. Si se confirma que precaptura sobreestima el desvío a esta z, los números de esa
   época (incluido el −0,35 del 24/11) serían ~1,3–2,5 veces más chicos en pasos reales.
   Prueba propuesta: en una sesión, sin tocar nada más, medir el centro en 3–4 ROIs separados ±300 px y ajustar la pendiente.

## ¿Alcanza con el número guardado? Qué se pierde al borrar

- Para cada prueba medible, `centros.csv` guarda el centro, su incertidumbre, los dos métodos, el radio de campo claro y
  el ROI. Con eso, el uso normal (saber dónde estaba el eje en esa toma) **queda cubierto**.
- Las capturas completas siguen en disco y contienen la misma información. Además, prueba y captura coinciden a ≤ 0,004.
- Lo que se pierde es la posibilidad de **volver a medir con un método mejor**. Hoy hay dos razones concretas para eso:
  el factor de escala a z 143,5 (Método 3) y el sesgo de (a) con el eje centrado (Método 1).

**Conviene CONSERVAR** (crudo y su `-dark`; ~1,7 GB de los 4,9 GB):

| carpeta(s) | por qué |
|---|---|
| `2026-11-17.1025ms-prueba-1724`, `-1730`, `-1732` | secuencia con ROI movido a z 143,5 y nada más tocado: son los datos para resolver el factor de escala |
| `2026-11-19.2048ms-grilla.a-prueba-1306`, `-1311`, `-1318`, `-1322` | ídem (azul; entre 1311 y 1318 cambió la z anotada de 143,5 a 145,6 y el desvío quedó igual) |
| `2026-11-20.2048ms-red.a-prueba-1204`, `-1209` | ídem (rojo, en las dos direcciones del ROI) |
| `2026-10-23-green-prueba-1844` | único par rojo/verde del mismo día en una prueba (con 1842); los métodos discrepan en el verde y hace falta otro método. Los pares del 13/11 (`zona*`) son capturas completas y siguen en disco |
| `2026-11-20.2048ms-red.b-sinmuestra-prueba-1636` | es la medición que fecha el salto del 20/11 por la tarde, entre 1405 y `red.b` (aunque `red.b` misma lo confirma) |
| `2026-11-13-prueba-1153`, `-1206`, `-1214` | configuración desconocida (radio de campo claro anómalo; 1206 = sin objetivo según las notas). Se pueden borrar si Lucas confirma qué eran y que no interesan |

**Se pueden borrar** sin perder información (todo queda en `centros.csv` y `logs/`): el resto de las pruebas.
Entre ellas, las vacías `2026-10-22-prueba-1703` y `-1750`, y las no medibles `2026-11-17.1025ms-prueba-1628` y `-1659`.
Recomendación previa: guardar `~/Documents/AleYLu/chequeos/` (es el registro de la época y pesa poco), que hoy no está
en el repo.

## Advertencias

- La z de las tomas sin `z_mm` en `captura.json` se asignó por regla: 102 antes del 14/11 y 143,5 después.
  Las pruebas del 17/11 de 16:28 y 16:32 no tenían z anotada.
- Las capturas del 20–21/10 no tienen `captura.json`: el ROI se infirió (4032,3040 el 20/10; 4000,1942 el 21/10).
- La fecha de las filas que solo están en el registro es la del chequeo, no la de la toma (1847 se tomó el 23/10).
- El rango bimodal de columnas del 13/11 (±0,012) no está explicado.
- Los flats del 20/11 y las tomas del 24/11 salen solo con (a). Su magnitud tiene la incertidumbre de (a) (~0,03) más la
  duda de escala del Método 3. El signo y el orden de magnitud están confirmados por los perfiles de borde.

## Borrado de pre-tests (01/12, aprobado por Lucas)

- Borradas 37 pruebas de centrado con su `-dark` (74 carpetas, ~3.55 GB) de `AleYLu/imagenes_tomadas/`: las 34 marcadas "borrar" arriba + 13/11 1153, 1206 y 1214 (Lucas aprobó borrarlas sin identificar su configuración). Su centro queda en `centros.csv` y `logs/`.
- Conservadas 11 pruebas (22 carpetas): 17/11 1724/1730/1732, 19/11 grilla.a 1306/1311/1318/1322, 20/11 red.a 1204/1209 (problema de escala a z 143.5), 23/10 green 1844, 20/11 red.b-sinmuestra 1636.
- `chequeos/` (registro de época, 17 MB) copiado a `chequeos_respaldo/`.
- Lucas: entre z 102 y z 143.5 "solo cambió la altura" de la matriz; no recuerda qué se tocó el 20/11 14:06–16:36 ni entre 20 y 24/11.

## Prueba de escala del medidor (preparada 01/12, a tomar en el laboratorio)

Herramienta: `scripts/prueba_escala.py` (corre `precaptura centro` sin cambios sobre cada toma y ajusta desvío vs Offset;
esperado Δdesvío = +ΔOffset/s, s = 3538·102/z).

Ensayo en seco con las pruebas conservadas (z 143.5): 17/11 1724/1730/1732 → filas 0.55 ± 0.09, columnas 0.80 ± 0.02;
19/11 1306/1311 + 20/11 1204 → filas 0.37 ± 0.15 (mezcla dos días: NO válido como prueba, solo como ensayo del script).
Las 1318/1322 del 19/11 tienen z_mm 145.6 en captura.json (las anteriores 143.5): se cambió z en medio de la secuencia.
Ninguna secuencia vieja cumple "sin tocar nada más", por eso hace falta la toma limpia.

Procedimiento (una sola sesión, ~15 min, SIN muestra, sin tocar matriz/platina/foco/z entre tomas):
1. ROI de partida centrado (p. ej. 4160,1626). En el script de captura: MODO_PRUEBA = True, ROOT = .../<fecha>-escala.
2. Tomar la prueba en OffsetY = Y0, Y0−600, Y0−300, Y0+300, Y0+600 (OffsetX fijo); después OffsetX = X0−320, X0+320
   (OffsetY = Y0). Múltiplos de 32 en X, de 2 en Y. Cada toma crea <fecha>-escala-prueba-HHMM (esperar 1 min entre tomas
   para que el HHMM no se repita). Volver a Y0 al final (repetibilidad).
3. `python3 scripts/prueba_escala.py --prefijo <fecha>-escala`
Lectura: fracción ≈ 1 → el medidor sigue la geometría y los saltos de eje entre días son mecánicos; claramente < 1 →
el factor de escala s (o el método) está mal a esta z, y los desvíos/correcciones de offset hay que reescalarlos.
