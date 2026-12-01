#!/usr/bin/env python3
"""prueba_escala.py -- ¿el medidor de centro (precaptura centro) mide bien el desvío del eje a esta z?

Idea: mover el ROI de la cámara es solo cambiar la ventana de lectura del sensor. Si no se toca nada más (ni matriz,
ni platina, ni foco), el eje físico no se mueve y el desvío medido tiene que cambiar exactamente

    Δdesvío_fila = +ΔOffsetY / s        Δdesvío_col = +ΔOffsetX / s        s = 3538·102/z  [px de ROI por paso]

(de la relación que usa precaptura para sugerir el offset, Offset_nuevo = Offset − desvío·s: mover el ROI
−desvío·s lleva el desvío a 0).
Se ajusta una recta desvío vs Offset en cada eje. Pendiente medida / pendiente esperada = fracción del movimiento del
ROI que el medidor "ve": ~1 → el medidor está bien y los saltos de eje entre días son mecánicos; < 1 → el medidor
sobreestima los desvíos a esta z (estudio docs/resultados_2026-12-01/eje_entre_dias: 0.4–0.8 a z 143.5).

Uso:
    python3 scripts/prueba_escala.py <carpeta_prueba_1> <carpeta_prueba_2> ...    (rutas o nombres en imagenes_tomadas)
    python3 scripts/prueba_escala.py --prefijo 2026-12-02-escala                  (todas las *-prueba-* con ese prefijo)
Cada carpeta: una toma MODO_PRUEBA (sin muestra) con su captura.json (ROI real). Requiere >= 3 tomas con ROI distinto.
Salida: tabla, veredicto por eje y figura ~/Documents/AleYLu/chequeos/prueba_escala_<fecha>.png
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGENES = os.path.expanduser('~/Documents/AleYLu/imagenes_tomadas')
CHEQUEOS = os.path.expanduser('~/Documents/AleYLu/chequeos')
sys.path.insert(0, os.path.join(REPO, 'scripts'))
from precaptura import paso_px  # noqa: E402
from grilla import z_mm as z_captura  # noqa: E402


def offset_de(carpeta):
    r = json.load(open(os.path.join(carpeta, 'captura.json')))['roi']
    return int(r['offset_x']), int(r['offset_y'])


def medir(carpeta, z, salida):
    """Corre precaptura centro (el mismo código del laboratorio) y devuelve (desvío_fila, desvío_col) en pasos."""
    nombre = os.path.basename(carpeta.rstrip('/'))
    png = os.path.join(salida, f'centro_{nombre}.png')
    ox, oy = offset_de(carpeta)
    cmd = [sys.executable, os.path.join(REPO, 'scripts', 'precaptura.py'), 'centro', carpeta,
           '--offset', f'{ox},{oy}', '--z-mm', str(z), '--png', png]
    dark = carpeta.rstrip('/') + '-dark'
    if os.path.isdir(dark):
        cmd += ['--dark', dark]
    log = subprocess.run(cmd, capture_output=True, text=True)
    open(os.path.splitext(png)[0] + '.log', 'w').write(log.stdout + log.stderr)
    try:
        d = json.load(open(os.path.splitext(png)[0] + '.json'))['desvio_pasos']
    except (OSError, KeyError, ValueError):
        d = None
    return (ox, oy), d


def recta(x, y):
    """Pendiente por mínimos cuadrados con su incertidumbre (residuos)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    A = np.vstack([x, np.ones_like(x)]).T
    (m, b), res, *_ = np.linalg.lstsq(A, y, rcond=None)
    n = len(x)
    if n > 2:
        s2 = np.sum((y - (m * x + b)) ** 2) / (n - 2)
        um = np.sqrt(s2 / np.sum((x - x.mean()) ** 2))
    else:
        um = float('nan')
    return m, um, b


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('carpetas', nargs='*')
    ap.add_argument('--prefijo', default=None, help='toma todas las <prefijo>*-prueba-* (sin -dark) de imagenes_tomadas')
    ap.add_argument('--z-mm', type=float, default=None, help='z [mm] (def. z_mm de captura.json)')
    a = ap.parse_args()
    cs = list(a.carpetas)
    if a.prefijo:
        cs += [c for c in sorted(glob.glob(os.path.join(IMAGENES, a.prefijo + '*-prueba-*'))) if not c.endswith('-dark')]
    cs = [c if os.path.isdir(c) else os.path.join(IMAGENES, c) for c in cs]
    if len(cs) < 3:
        sys.exit('Hacen falta al menos 3 tomas de prueba con ROI distinto (ver docstring).')
    z = a.z_mm or z_captura(cs[0])
    s = paso_px(z)
    salida = os.path.join(CHEQUEOS, 'prueba_escala_' + time.strftime('%Y-%m-%d_%H%M'))
    os.makedirs(salida, exist_ok=True)
    print(f'z {z:g} mm  ->  s esperado {s:.0f} px de ROI por paso de LED  (pendiente esperada +1/s = {1 / s:.3e} paso/px)\n')
    print(f'{"carpeta":<48} {"OffsetX":>7} {"OffsetY":>7} {"desv_fila":>9} {"desv_col":>9}')
    filas = []
    for c in cs:
        (ox, oy), d = medir(c, z, salida)
        txt = '   sin medida (ver log)' if d is None else f'{d[0]:+9.4f} {d[1]:+9.4f}'
        print(f'{os.path.basename(c):<48} {ox:7d} {oy:7d} {txt}')
        if d is not None:
            filas.append((ox, oy, d[0], d[1]))
    if len(filas) < 3:
        sys.exit('\nMenos de 3 medidas válidas: no se puede ajustar.')
    F = np.array(filas)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
    print()
    resumen = {'z_mm': z, 's_esperado': s, 'tomas': [list(map(float, f)) for f in filas]}
    for k, (nom, xo, yd) in enumerate((('filas (OffsetY)', F[:, 1], F[:, 2]), ('columnas (OffsetX)', F[:, 0], F[:, 3]))):
        if np.ptp(xo) < 100:
            print(f'{nom}: el ROI no se movió (rango {np.ptp(xo):.0f} px) -> sin prueba en este eje.')
            ax[k].set_title(f'{nom}: ROI sin mover'); continue
        m, um, b = recta(xo, yd)
        frac, ufrac = m * s, um * s
        ok = abs(frac - 1) < max(0.1, 2 * ufrac)
        print(f'{nom}: pendiente {m:.3e} ± {um:.1e} paso/px  ->  el medidor ve {frac:.2f} ± {ufrac:.2f} del movimiento del ROI '
              f'(s efectivo {1 / m:.0f} px/paso)')
        print('   ' + ('OK: el medidor sigue la geometría. Los saltos de eje entre días serían mecánicos.' if ok else
                       'NO: el medidor no sigue el movimiento del ROI a esta z. Sus desvíos no se pueden tomar al pie de la letra.'))
        resumen[nom] = {'pendiente': m, 'u': um, 'fraccion': frac, 'u_fraccion': ufrac, 'ok': bool(ok)}
        xx = np.linspace(xo.min() - 50, xo.max() + 50, 10)
        ax[k].plot(xo, yd, 'ko', label='medido')
        ax[k].plot(xx, m * xx + b, 'k-', lw=1, label=f'ajuste ({frac:.2f} del esperado)')
        x0, y0 = xo.mean(), yd.mean()
        ax[k].plot(xx, y0 + (xx - x0) / s, 'r--', lw=1, label='esperado (+1/s, mismo centro)')
        ax[k].set_xlabel('Offset del ROI [px]'); ax[k].set_ylabel('desvío medido [pasos]')
        ax[k].set_title(nom); ax[k].legend(fontsize=8); ax[k].grid(alpha=.3)
    fig.suptitle(f'Prueba de escala del medidor de centro, z {z:g} mm (s esperado {s:.0f} px/paso)')
    fig.tight_layout(); png = salida + '.png'; fig.savefig(png, dpi=90)
    json.dump(resumen, open(os.path.join(salida, 'resumen.json'), 'w'), indent=1)
    print(f'\nfigura: {png}\nlogs y figuras de cada toma: {salida}/')


if __name__ == '__main__':
    main()
