#!/usr/bin/env python3
"""medir_b_extendido.py -- control: el método fino (b) de precaptura centro (simetría de pares) forzado hasta |desvío| 0.40,
en las carpetas donde precaptura usó solo el ajuste grueso (a) porque |a| > 0.12.

No modifica scripts/precaptura.py: lo carga en memoria, cambia el umbral 0.12 -> 0.40 y lo ejecuta.
Entrada: centros_crudo.csv (medir_centros.py). Salida: centros_b_extendido.csv y logs_b_extendido/<carpeta>.txt.
OJO: (b) solo es válido cerca del centro (la búsqueda del espejo es de +-500 px); lejos da valores sin sentido
(p. ej. 30/10 red-b: (a) -0.31, confirmado por los arcos, y (b) forzado +0.05). Por eso esto es un CONTROL, y la decisión
por carpeta está en analizar.py (DECISION), apoyada en los perfiles de borde de perfiles_borde.py.
"""
import contextlib
import csv
import io
import os
import re
import sys
import types
from concurrent.futures import ProcessPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AQUI, '..', '..', '..'))
DATOS = os.path.expanduser('~/Documents/AleYLu/imagenes_tomadas')
SCRATCH = '/tmp/claude-1000/eje_entre_dias/b'


def modulo():
    sys.path.insert(0, os.path.join(REPO, 'scripts'))
    src = open(os.path.join(REPO, 'scripts', 'precaptura.py')).read()
    assert src.count('abs(p[comp]) < 0.12') == 1
    m = types.ModuleType('precaptura_b40'); m.__file__ = 'precaptura_b40'
    exec(compile(src.replace('abs(p[comp]) < 0.12', 'abs(p[comp]) < 0.40'), 'precaptura_b40', 'exec'), m.__dict__)
    return m


def correr(r):
    import matplotlib
    matplotlib.use('Agg')
    pc = modulo(); d = r['carpeta']
    argv = ['centro', os.path.join(DATOS, d), '--offset', f"{r['roi_x']},{r['roi_y']}", '--z-mm', r['z_mm'],
            '--png', os.path.join(SCRATCH, d + '.png')]
    if r['color']:
        argv += ['--color', r['color']]
    if r['dark'].startswith('si'):
        argv += ['--dark', os.path.join(DATOS, d + '-dark')]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        pc.main(argv)
    txt = buf.getvalue()
    open(os.path.join(AQUI, 'logs_b_extendido', d + '.txt'), 'w').write(txt)
    out = dict(carpeta=d)
    m = re.search(r'\(b\) simetría de pares de la cruz: (.*)', txt)
    if m:
        for lado, v, u in re.findall(r'(fila|col) ([-+\d.]+) \(\+-([\d.na]+) mitades\)', m.group(1)):
            out[f'bx_{lado}'] = v; out[f'bx_{lado}_mitades'] = u
    return out


def main():
    os.makedirs(SCRATCH, exist_ok=True); os.makedirs(os.path.join(AQUI, 'logs_b_extendido'), exist_ok=True)
    rows = [r for r in csv.DictReader(open(os.path.join(AQUI, 'centros_crudo.csv'))) if r['fuente'] and '(a)' in r['fuente']]
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(correr, rows))
    with open(os.path.join(AQUI, 'centros_b_extendido.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, ['carpeta', 'bx_fila', 'bx_fila_mitades', 'bx_col', 'bx_col_mitades'], extrasaction='ignore')
        w.writeheader(); w.writerows(res)
    print(f'{len(res)} carpetas -> centros_b_extendido.csv')


if __name__ == '__main__':
    main()
