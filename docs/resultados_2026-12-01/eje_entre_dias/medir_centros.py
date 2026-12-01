#!/usr/bin/env python3
"""medir_centros.py -- re-mide el eje de iluminación en TODAS las pruebas de centrado (y en las capturas completas) con el
mismo código del laboratorio (scripts/precaptura.py centro, versión del repo al 01/12/2026), y escribe una fila por carpeta.

Solo LEE ~/Documents/AleYLu/imagenes_tomadas (no escribe nada ahí). Salida (en esta carpeta):
    centros_crudo.csv     una fila por carpeta medida (o vacía), con lo que imprime precaptura centro
    logs/<carpeta>.txt    salida completa de precaptura centro (trazabilidad)
Las figuras de precaptura van al scratch (--png), no al repo.

Reglas (ver README):
  * oscuro = carpeta hermana '<carpeta>-dark' si existe (si no, nivel fijo de precaptura, marcado en la columna 'oscuro').
  * ROI = captura.json; si no hay (capturas del 20-21/10) se usa el ROI conocido de esa época, marcado 'roi_fuente'.
  * z = captura.json 'z_mm'; si falta: 143.5 para tomas del 14/11 en adelante (la matriz se movió entre el 13 y el 17/11),
    102 (nominal; la calibración de 3538 px/paso es de esa posición física, medida ~99.5 mm) antes.
  * color = el único de captura.json; si hay varios, el primero (no ocurre en estas carpetas).
Uso:  python3 medir_centros.py [--jobs 4]
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AQUI, '..', '..', '..'))
PRE = os.path.join(REPO, 'scripts', 'precaptura.py')
DATOS = os.path.expanduser('~/Documents/AleYLu/imagenes_tomadas')
SCRATCH = '/tmp/claude-1000/eje_entre_dias'

RX_FECHA = re.compile(r'^(\d{4})-(\d{2})-(\d{2})')
RX_HORA = re.compile(r'prueba-(\d{4})$')


def carpetas():
    """Pruebas de centrado (*-prueba-*) y capturas completas desde el 20/10/2026 (sin '-dark')."""
    out = []
    for d in sorted(os.listdir(DATOS)):
        p = os.path.join(DATOS, d)
        if not os.path.isdir(p) or '-dark' in d or 'sinluz' in d:
            continue
        m = RX_FECHA.match(d)
        if not m or (m.group(1), m.group(2), m.group(3)) < ('2026', '10', '20'):
            continue
        if d.startswith('2026-20-21'):        # visionpoint (PNG, otro formato)
            continue
        out.append(d)
    return out


def meta(d):
    p = os.path.join(DATOS, d)
    try:
        j = json.load(open(os.path.join(p, 'captura.json')))
    except (OSError, ValueError):
        j = None
    tipo = 'prueba' if 'prueba' in d else 'captura'
    muestra = 'sinmuestra' if ('sinmuestra' in d or 'fondo' in d) else 'muestra'
    nfila = sum(1 for e in os.listdir(p) if e.startswith('fila'))
    fecha_dir = '-'.join(RX_FECHA.match(d).groups())
    if j:
        roi = (j['roi']['offset_x'], j['roi']['offset_y']); roi_f = 'captura.json'
        fecha = j.get('fecha', fecha_dir)
        col = (j.get('colores') or ['r'])[0]
        z = j.get('z_mm'); z_f = 'captura.json' if z is not None else None
    else:
        fecha = fecha_dir; col = None
        roi = (4032, 3040) if d.startswith('2026-10-20') else (4000, 1942)
        roi_f = 'inferido (sin captura.json)'
        z = None; z_f = None
        if nfila:
            cs = {e.rsplit('color', 1)[-1] for e in os.listdir(p) if e.startswith('fila')}
            col = sorted(cs)[0]
    if z is None:
        z = 143.5 if fecha_dir >= '2026-11-14' else 102.0
        z_f = 'regla (>=14/11: 143.5; antes 102 nominal)'
    mh = RX_HORA.search(d)
    if mh and len(fecha) <= 10:
        fecha = f'{fecha} {mh.group(1)[:2]}:{mh.group(1)[2:]}'
    dark = os.path.join(DATOS, d + '-dark')
    return dict(carpeta=d, tipo=tipo, muestra=muestra, fecha=fecha, color=col, z_mm=z, z_fuente=z_f,
                roi_x=roi[0], roi_y=roi[1], roi_fuente=roi_f, n_leds=nfila,
                dark=dark if os.path.isdir(dark) else None)


def num(s):
    return float(s.replace('+', ''))


def parsear(txt):
    r = {}
    m = re.search(r'\(a\) modelo de borde.*?= \(([-+\d.]+), ([-+\d.]+)\) pasos; R = (\d+) px = ([\d.]+) pasos.*?ancho w = (\d+) px'
                  r'(?:, s = (\d+) px/paso)?', txt)
    if m:
        r.update(a_fila=num(m.group(1)), a_col=num(m.group(2)), R_pasos=float(m.group(4)), w_px=int(m.group(5)),
                 s_ajustado=int(m.group(6)) if m.group(6) else None)
    m = re.search(r'\(b\) simetría de pares de la cruz: (.*)', txt)
    if m:
        for lado, v, u in re.findall(r'(fila|col) ([-+\d.]+) \(\+-([\d.na]+) mitades\)', m.group(1)):
            r[f'b_{lado}'] = num(v); r[f'b_{lado}_mitades'] = float(u)
    m = re.search(r'desvío \(([-+\d.]+), ([-+\d.]+)\) pasos = .*?\[fuente: fila (\(.\)), col (\(.\))\]', txt)
    if m:
        r.update(desvio_fila=num(m.group(1)), desvio_col=num(m.group(2)), fuente=f'fila{m.group(3)} col{m.group(4)}')
    if 'uniformidad (mín/máx' in txt:
        r['fuente'] = 'uniformidad (sin arcos)'
        m = re.search(r'peor \((\d+), (\d+)\): ([\d.]+)', txt)
        if m:
            r['uniformidad_peor'] = float(m.group(3))
    m = re.search(r'faltan LEDs de borde en cruz (\[.*?\])', txt)
    if m:
        r['faltan'] = m.group(1)
    return r


def medir(md):
    d = md['carpeta']
    log = os.path.join(AQUI, 'logs', d + '.txt')
    if md['n_leds'] == 0:
        md.update(estado='VACIA (sin imágenes)')
        open(log, 'w').write('carpeta sin imágenes (solo captura.json o nada)\n')
        return md
    cmd = [sys.executable, PRE, 'centro', os.path.join(DATOS, d), '--offset', f"{md['roi_x']},{md['roi_y']}",
           '--z-mm', str(md['z_mm']), '--png', os.path.join(SCRATCH, d + '.png')]
    if md['color']:
        cmd += ['--color', md['color']]
    if md['dark']:
        cmd += ['--dark', md['dark']]
    pr = subprocess.run(cmd, capture_output=True, text=True, cwd=SCRATCH)
    txt = pr.stdout + ('\n[stderr]\n' + '\n'.join(l for l in pr.stderr.splitlines() if 'Axes3D' not in l and 'warnings.warn' not in l)
                       if pr.returncode not in (0, 1) else '')
    open(log, 'w').write(' '.join(cmd) + '\n\n' + txt)
    md.update(parsear(txt)); md['estado'] = {0: 'OK', 1: 'CORREGIR', 2: 'NO MEDIBLE'}.get(pr.returncode, f'error {pr.returncode}')
    return md


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--jobs', type=int, default=4); a = ap.parse_args()
    os.makedirs(SCRATCH, exist_ok=True); os.makedirs(os.path.join(AQUI, 'logs'), exist_ok=True)
    mds = [meta(d) for d in carpetas()]
    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(medir, mds))
    campos = ['carpeta', 'tipo', 'muestra', 'fecha', 'color', 'z_mm', 'z_fuente', 'roi_x', 'roi_y', 'roi_fuente', 'n_leds', 'dark',
              'estado', 'fuente', 'desvio_fila', 'desvio_col', 'b_fila', 'b_fila_mitades', 'b_col', 'b_col_mitades',
              'a_fila', 'a_col', 'R_pasos', 'w_px', 's_ajustado', 'uniformidad_peor', 'faltan']
    with open(os.path.join(AQUI, 'centros_crudo.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, campos, extrasaction='ignore'); w.writeheader()
        for r in res:
            r = dict(r); r['dark'] = 'si' if r['dark'] else 'no (nivel fijo)'
            w.writerow(r)
    print(f'{len(res)} carpetas -> centros_crudo.csv')


if __name__ == '__main__':
    main()
