# Limpieza de disco 01/12/2026 — qué datos derivados ya no están (para reproducibilidad)

Disco 53 → 146 GB libres. **Ningún crudo de captura se borró** salvo 37 pruebas de centrado (su centro quedó en
`eje_entre_dias/centros.csv`). Informe completo y listas de rutas (fuera del repo, porque nombra datos de otras personas):
`~/Documents/LucasC/archivo_limpieza_2026-12-01/` (`INFORME.md`, `borrados_*.txt`).

## Lo que un script de este repo puede no encontrar

| Qué | Dónde | Cómo regenerarlo |
|---|---|---|
| `organizado/` de las capturas 20/10–24/11 (incluido el lote 13/11) y dic 2025/abr 2026 (se conserva en `2025-12-12` elefante y `2026-09-28.b`) | `AleYLu/imagenes_tomadas/<toma>/organizado` | `ptyco-full-simulator/imagenes_organiza.py` desde `imagen_frame_*`. **Ojo con el redondeo**: el lote 13/11 era `np.round(np.mean(frames,0)).astype(uint16)` (verificado 7116/7116 archivos, píxel a píxel); el script actual hace `.astype(uint16)` sobre la media = TRUNCA (difiere hasta 1 cuenta). Octubre era truncado. En tomas de 1 frame, idéntico al crudo. Los `*_recortada_400` los hace `imagenes_procesa.py`. |
| `datos/prep.npz` de todas las reconstrucciones salvo `2026-11-03-red_1311` | `AleYLu/reconstrucciones/*/datos/` | `./reconstruir.sh <toma>` (código actual; los de octubre no saldrán bit-idénticos: el código cambió en noviembre) |
| `snapshots/` por época, salvo `2026-11-19/azul1000_lado*` y `plan_2026-11-04/epocas_*` (los lee `epocas.py`) | idem | re-reconstruir |
| Todos los `.npy/.npz` (incluido el objeto final) de 15 reconstrucciones de octubre no citadas: `2026-10-21_1632`, `2026-10-21.500_1604/1617`, `2026-10-23_1520`, `2026-10-23_geo_*` (7), `2026-10-23_tam200*`, `2026-10-23_tam400`, `2026-10-23_tam400_na074` | idem; quedan `resumen.txt` y `reconstruccion.png` | resúmenes también copiados en `docs/resultados_2026-10-23/resumenes_reconstrucciones/` |
| Arrays de simulaciones `ptyco-full-simulator/pruebas_2026-05…09` y npz de `códigos_by_codex/paper_2018_autocalibracion`, `paper_2014_epry` | quedan CSV, PNG, código e informes `.md` | re-correr las simulaciones |
| Mapas por exposición (Avg/Var y variantes) de la caracterización de cámara 2024 | `LucasC/Imagenes`; ver `LEEME_limpieza_2026-12-01.md` ahí | ACCeNT o `Programas/AccentCopy.py` desde los crudos |

Se conservan los objetos finales (`objeto_*.npy`), métricas, figuras y `resumen.txt` de todas las reconstrucciones citadas.

## Compresión sin pérdida de los crudos (corrida 01/12 17:53 → 20:45)

`scripts/comprimir_tiff.py ~/Documents/AleYLu/imagenes_tomadas --aplicar --workers 4` (nice 19, ionice idle).
Deflate (zlib 6) dentro del mismo `.tiff`; cada archivo se releyó (tifffile + PIL) y se exigió igualdad exacta de píxeles
antes del reemplazo atómico.

- 49 597 TIFF, **49 597 comprimidos, 0 errores**, 0 salteados.
- 133.40 GB → 51.01 GB (2.62x), **libera 82.39 GB**. Disco: 164 → 240 GB libres.
- Registro por archivo: `~/Documents/AleYLu/compresion_registro.csv`; log: `~/Documents/AleYLu/compresion_log_2026-12-01.txt`.
- Lectura sin cambios de código (tifffile, PIL, Fiji). No hace falta descomprimir; si alguna herramienta no leyera
  deflate, `tifffile.imwrite(ruta, tifffile.imread(ruta))` lo devuelve a sin compresión.
