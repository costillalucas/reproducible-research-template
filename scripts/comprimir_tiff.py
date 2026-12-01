#!/usr/bin/env python3
"""comprimir_tiff.py -- comprime SIN PÉRDIDA (deflate dentro del TIFF) los TIFF crudos, en el lugar y verificando.

Por qué: la cámara da 12 bits y se guardan en TIFF uint16 sin comprimir. Deflate (zlib nivel 6) los achica ~3x en campo
oscuro y ~1.5x en campo claro. El archivo sigue siendo un .tiff con el mismo nombre: tifffile, PIL (precaptura.py),
Fiji/ImageJ lo leen sin cambiar código, y los symlinks que apuntan a él (p. ej. reconstrucciones/lote_2026-11-13) siguen
andando.

Seguridad, archivo por archivo:
  1. Lee el original (tifffile). Solo procesa TIFF de 1 página, sin compresión, con tags estándar (si tiene metadatos
     raros -- ImageJ, OME, etc. -- lo SALTEA y lo informa). Saltea symlinks y archivos con hardlinks.
  2. Escribe la versión comprimida en un temporal en la MISMA carpeta (prueba con y sin predictor y se queda con la más chica).
  3. Relee el temporal con tifffile (y con PIL si el tipo lo permite) y exige igualdad exacta de dtype, forma y píxeles.
  4. Solo si todo coincide y ahorra >= 5 %: copia las fechas del original y reemplaza de forma atómica (os.replace).
     Si algo falla, borra el temporal y deja el original intacto. Un corte a mitad no deja archivos a medias.
Cada acción queda en un registro CSV (por defecto ~/Documents/AleYLu/compresion_registro.csv). Volver a correrlo es
seguro: lo ya comprimido se saltea.

Uso:
  python3 scripts/comprimir_tiff.py <carpeta> [<carpeta> ...]              # ENSAYO: no toca nada, estima el ahorro
  python3 scripts/comprimir_tiff.py <carpeta> ... --muestra 40              # ensayo sobre 40 archivos al azar
  python3 scripts/comprimir_tiff.py <carpeta> ... --aplicar                 # comprime de verdad
Opciones: --workers 4, --registro <csv>, --min-ahorro 0.05
"""
import argparse
import csv
import os
import random
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import tifffile

NIVEL = 6
# tags que tifffile escribe/reescribe por su cuenta; con otros tags el archivo tiene metadatos que se perderían -> se saltea
TAGS_OK = {'NewSubfileType', 'ImageWidth', 'ImageLength', 'BitsPerSample', 'Compression', 'PhotometricInterpretation',
           'ImageDescription', 'StripOffsets', 'SamplesPerPixel', 'RowsPerStrip', 'StripByteCounts', 'XResolution',
           'YResolution', 'ResolutionUnit', 'Software', 'PlanarConfiguration', 'SampleFormat', 'Orientation',
           'MinSampleValue', 'MaxSampleValue', 'DateTime'}


def candidatos(rutas):
    for r in rutas:
        if os.path.isfile(r):
            yield r
            continue
        for dp, dn, fn in os.walk(r):          # os.walk no sigue symlinks a carpetas
            for f in fn:
                if f.lower().endswith(('.tif', '.tiff')) and '.comprimiendo.' not in f:
                    yield os.path.join(dp, f)


def limpiar_temporales(rutas):
    n = 0
    for r in rutas:
        for dp, dn, fn in os.walk(r):
            for f in fn:
                if '.comprimiendo.' in f:
                    os.remove(os.path.join(dp, f)); n += 1
    return n


def leer_pil(ruta):
    try:
        from PIL import Image
        with Image.open(ruta) as im:
            return np.array(im)
    except Exception:
        return None


def procesar(ruta, aplicar, min_ahorro):
    """Devuelve (ruta, bytes_antes, bytes_despues, predictor, estado)."""
    try:
        st = os.lstat(ruta)
        if os.path.islink(ruta):
            return ruta, 0, 0, '', 'symlink'
        if st.st_nlink > 1:
            return ruta, st.st_size, st.st_size, '', 'hardlink (salteado)'
        with tifffile.TiffFile(ruta) as t:
            if len(t.pages) != 1:
                return ruta, st.st_size, st.st_size, '', 'multipágina (salteado)'
            p = t.pages[0]
            if p.compression != 1:
                return ruta, st.st_size, st.st_size, '', 'ya comprimido'
            raros = sorted(set(tag.name for tag in p.tags.values()) - TAGS_OK)
            if raros:
                return ruta, st.st_size, st.st_size, '', 'metadatos ' + '|'.join(raros)[:80] + ' (salteado)'
            a = p.asarray()
        carpeta = os.path.dirname(ruta)
        mejor = None
        for pred in (None, 2):
            if pred and a.dtype.kind not in 'ui':
                continue
            fd, tmp = tempfile.mkstemp(prefix='.' + os.path.basename(ruta) + '.comprimiendo.', dir=carpeta)
            os.close(fd)
            kw = dict(compression='zlib', compressionargs={'level': NIVEL})
            if pred:
                kw['predictor'] = pred
            tifffile.imwrite(tmp, a, **kw)
            tam = os.path.getsize(tmp)
            if mejor is None or tam < mejor[1]:
                if mejor:
                    os.remove(mejor[0])
                mejor = (tmp, tam, pred)
            else:
                os.remove(tmp)
        tmp, tam, pred = mejor
        b = tifffile.imread(tmp)
        ok = b.dtype == a.dtype and b.shape == a.shape and np.array_equal(a, b)
        if ok and a.dtype in (np.uint8, np.uint16) and a.ndim == 2:
            c = leer_pil(tmp)
            ok = c is not None and c.shape == a.shape and np.array_equal(a, c.astype(a.dtype)) and c.max() == a.max()
        if not ok:
            os.remove(tmp)
            return ruta, st.st_size, st.st_size, str(pred), 'ERROR verificación (original intacto)'
        if tam > (1 - min_ahorro) * st.st_size:
            os.remove(tmp)
            return ruta, st.st_size, tam, str(pred), 'sin ganancia suficiente (intacto)'
        if not aplicar:
            os.remove(tmp)
            return ruta, st.st_size, tam, str(pred), 'ensayo'
        os.utime(tmp, ns=(st.st_atime_ns, st.st_mtime_ns))
        os.chmod(tmp, st.st_mode & 0o7777)
        os.replace(tmp, ruta)
        return ruta, st.st_size, tam, str(pred), 'comprimido'
    except Exception as e:
        return ruta, 0, 0, '', f'ERROR {type(e).__name__}: {str(e)[:80]} (original intacto)'


def main():
    ap = argparse.ArgumentParser(description='Compresión deflate sin pérdida, en el lugar y verificada (ver docstring).')
    ap.add_argument('rutas', nargs='+')
    ap.add_argument('--aplicar', action='store_true', help='reemplazar de verdad (sin esto: ensayo, no toca nada)')
    ap.add_argument('--muestra', type=int, default=0, help='ensayo sobre N archivos al azar')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--min-ahorro', type=float, default=0.05)
    ap.add_argument('--registro', default=os.path.expanduser('~/Documents/AleYLu/compresion_registro.csv'))
    a = ap.parse_args()
    for r in a.rutas:
        if not os.path.exists(r):
            sys.exit(f'No existe: {r}')
    n_tmp = limpiar_temporales([r for r in a.rutas if os.path.isdir(r)])
    if n_tmp:
        print(f'(borrados {n_tmp} temporales de una corrida cortada)')
    fs = sorted(set(candidatos(a.rutas)))
    if a.muestra and a.muestra < len(fs):
        if a.aplicar:
            sys.exit('--muestra es solo para ensayo.')
        random.seed(0); fs = random.sample(fs, a.muestra)
    print(f'{len(fs)} TIFF  ->  {"APLICAR (reemplaza en el lugar)" if a.aplicar else "ENSAYO (no se toca nada)"}', flush=True)
    t0 = time.time(); antes = despues = 0; estados = {}
    nuevo = not os.path.exists(a.registro)
    with open(a.registro, 'a', newline='') as fh, ProcessPoolExecutor(a.workers) as ex:
        w = csv.writer(fh)
        if nuevo:
            w.writerow(['fecha', 'ruta', 'bytes_antes', 'bytes_despues', 'predictor', 'estado'])
        for i, (ruta, b0, b1, pred, est) in enumerate(ex.map(procesar, fs, [a.aplicar] * len(fs),
                                                              [a.min_ahorro] * len(fs), chunksize=8), 1):
            clave = est.split(' (')[0] if not est.startswith('metadatos') else 'metadatos raros'
            estados[clave] = estados.get(clave, 0) + 1
            if est in ('comprimido', 'ensayo'):
                antes += b0; despues += b1
            if a.aplicar or est.startswith('ERROR'):
                w.writerow([time.strftime('%Y-%m-%d %H:%M:%S'), ruta, b0, b1, pred, est])
            if est.startswith('ERROR'):
                print('  ' + est + ': ' + ruta, flush=True)
            if i % 500 == 0:
                print(f'  {i}/{len(fs)}  ahorro hasta ahora {(antes - despues) / 1e9:.2f} GB  ({time.time() - t0:.0f} s)', flush=True)
    print(f'\nEstados: {estados}')
    if antes:
        print(f'{"Ahorrado" if a.aplicar else "Ahorro estimado"}: {antes / 1e9:.2f} GB -> {despues / 1e9:.2f} GB '
              f'({antes / max(despues, 1):.2f}x, libera {(antes - despues) / 1e9:.2f} GB) en {time.time() - t0:.0f} s')
    if a.aplicar:
        print(f'Registro: {a.registro}')


if __name__ == '__main__':
    main()
