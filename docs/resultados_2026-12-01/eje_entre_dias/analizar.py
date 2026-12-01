#!/usr/bin/env python3
"""analizar.py -- de centros_crudo.csv (medir_centros.py) a la tabla final, la figura y los números del README.

1) Une lo medido hoy con lo registrado en su momento (~/Documents/AleYLu/chequeos/<carpeta>/centro.json, el último
   chequeo de cada carpeta) y agrega filas solo-registro para pruebas cuyo crudo ya no existe.
2) Incertidumbre por fila: método (b) -> max(semidiferencia de mitades, 0.005); método (a) -> sigma_a, estimada como la
   dispersión robusta de (a)-(b) en las filas que tienen ambos con |desvío| < 0.12 (allí (a) es lo menos fiable,
   así que es una cota pesimista para (a) cerca del centro; lejos del centro (a) es el único método).
3) Eje "absoluto" = desvío referido a un ROI fijo (4000,1942, el bueno del 21/10):
       A = desvío + (O_ref - O) / s_eff        (filas <-> OffsetY, columnas <-> OffsetX)
   con s_eff = px de ROI por paso de eje. z 102: 3538 (calibración visionpoint 21/10). z ~143.5: se estima acá con los
   cambios de ROI dentro de una misma secuencia de pruebas (minutos, misma muestra), que es lo único que cambió.
Uso:  python3 analizar.py
"""
import csv
import glob
import json
import os
from collections import defaultdict

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
CHEQ = os.path.expanduser('~/Documents/AleYLu/chequeos')
OREF = (4000, 1942)
S_Z102 = 3538.0
S_ALT = 2640.0     # z~143.5: px/paso del ajuste de arcos (a), mediana; alternativa a s_eff para la incertidumbre
COL = {'r': '#ec4647', 'g': '#008a17', 'b': '#257de0'}
MRK = {'r': 'o', 'g': 's', 'b': '^'}
LAM = {'r': 'rojo', 'g': 'verde', 'b': 'azul'}


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def leer_crudo():
    rows = list(csv.DictReader(open(os.path.join(AQUI, 'centros_crudo.csv'))))
    for r in rows:
        for k in ('desvio_fila', 'desvio_col', 'a_fila', 'a_col', 'b_fila', 'b_col', 'b_fila_mitades', 'b_col_mitades',
                  'z_mm', 'R_pasos', 's_ajustado', 'uniformidad_peor'):
            r[k] = f(r.get(k))
        r['roi_x'] = int(r['roi_x']); r['roi_y'] = int(r['roi_y'])
        r['metodo'] = 'precaptura centro (re-medido 01/12)'
        if r['tipo'] == 'captura':
            r['metodo'] = 'precaptura centro sobre la CAPTURA COMPLETA (re-medido 01/12)'
        # validez: el ajuste (a) sin arcos en el ROI da cualquier cosa (17/11 16:28 y 16:59: solo 3x3 a z 143.5 -> w 10 px, s 9500)
        w = f(r.get('w_px'))
        if r['fuente'] and 'fila(a)' in r['fuente'] and ((w is not None and w < 30) or
                                                          (r['s_ajustado'] and not 1500 < r['s_ajustado'] < 4000)):
            r['estado'] = f"NO MEDIBLE (ajuste sin arcos: w {w:.0f} px, s {r['s_ajustado']:.0f} px/paso)"
            r['desvio_fila'] = r['desvio_col'] = None
    # control (b) extendido y decisión por carpeta cuando (a) y (b) discrepan (ver README, sección Método)
    bx = {x['carpeta']: x for x in csv.DictReader(open(os.path.join(AQUI, 'centros_b_extendido.csv')))}
    for r in rows:
        x = bx.get(r['carpeta'], {})
        r['bx_fila'] = f(x.get('bx_fila')); r['bx_col'] = f(x.get('bx_col'))
        dec = DECISION.get(r['carpeta'])
        if dec and r['desvio_fila'] is not None:
            regla, razon = dec
            if regla == 'bx':
                r['desvio_fila'] = r['bx_fila']; r['fuente'] = 'fila(b ext) col(b)'; r['u_fix'] = max(f(x.get('bx_fila_mitades')) or 0, 0.01)
            elif regla == 'media':
                r['desvio_fila'] = (r['a_fila'] + r['bx_fila']) / 2; r['fuente'] = 'fila(media a, b ext) col(b)'
                r['u_fix'] = abs(r['a_fila'] - r['bx_fila']) / 2
            elif regla == 'a':
                r['fuente'] = 'fila(a) col(b)'
            r['decision'] = razon
    return rows


def registro():
    """{carpeta: (fecha, desvio, ok, metodo, offset)} del último centro.json de cada carpeta de chequeos."""
    out = {}
    for j in glob.glob(os.path.join(CHEQ, '*', 'centro.json')):
        d = json.load(open(j)); c = os.path.basename(os.path.dirname(j))
        out[c] = d
    return out


def sigma_a(rows):
    dif = []
    for r in rows:
        for lado in ('fila', 'col'):
            if r[f'b_{lado}'] is not None and r[f'a_{lado}'] is not None:
                dif.append(r[f'a_{lado}'] - r[f'b_{lado}'])
    dif = np.array(dif)
    return float(1.4826 * np.median(np.abs(dif - np.median(dif)))), float(np.median(dif)), len(dif)


def incertidumbre(r, sa):
    out = []
    for lado in ('fila', 'col'):
        if r['desvio_' + lado] is None:
            out.append(None); continue
        if lado == 'fila' and r.get('u_fix') is not None:
            out.append(max(r['u_fix'], 0.01)); continue
        if r[f'b_{lado}'] is not None and abs(r[f'b_{lado}'] - r['desvio_' + lado]) < 1e-6:
            u = r[f'b_{lado}_mitades']
            out.append(max(u if u is not None and np.isfinite(u) else sa, 0.005))
        else:
            out.append(sa)
    return out


PERFIL = 'perfiles_borde.txt: '
DECISION = {   # carpeta: (regla para la componente fila, razón). Solo filas con |a| > 0.12 donde (b) forzado discrepa.
    '2026-10-23-sinmuestra': ('bx', PERFIL + 'sin arco en el ROI, igual a 2026-10-23 centrada -> (a) sesgado'),
    '2026-10-30-red-c-sinmuestra': ('bx', PERFIL + 'igual a red-c centrada -> (a) sesgado'),
    '2026-10-30-red-c-sinmuestra-prueba-1322': ('bx', PERFIL + 'igual a red-c centrada -> (a) sesgado'),
    '2026-10-30-red-c-sinmuestra-prueba-1324': ('bx', 'misma situación que 1322 (desvíos idénticos) -> (a) sesgado'),
    '2026-11-03-red-sinmuestra': ('bx', PERFIL + 'sin arco en el ROI, igual a 11-03-red centrada -> (a) sesgado'),
    '2026-10-29-blue-prueba-1228': ('bx', PERFIL + 'perfil idéntico a 2026-10-29-blue (b +0.028) -> (a) sesgado'),
    '2026-11-17.1025ms.a': ('bx', '(a) +0.121 y (b ext) +0.100 casi coinciden; perfil como prueba-1724 (+0.087)'),
    '2026-10-23-green-prueba-1844': ('media', PERFIL + 'arco de (16,15) dentro del ROI (eje corrido) pero (a) .14 y (b ext) .06 discrepan'),
    '2026-11-13.zonaverde': ('media', PERFIL + 'arco de (16,15) dentro del ROI pero (a) .19 y (b ext) .07 discrepan'),
    '2026-11-19.2048ms-grilla.a-prueba-1306': ('a', PERFIL + 'arco de (19,15) hasta el centro del ROI -> eje lejos, (b ext) no vale'),
    '2026-11-13.zonaazul': ('a', PERFIL + 'arco de (16,15) cruza todo el ROI -> (a)'),
}

# Secuencias de pruebas consecutivas (misma muestra, minutos de diferencia) en las que se movió el ROI.
SECUENCIAS = [
    ['2026-11-17.1025ms-prueba-1628', '2026-11-17.1025ms-prueba-1632'],
    ['2026-11-17.1025ms-prueba-1724', '2026-11-17.1025ms-prueba-1730', '2026-11-17.1025ms-prueba-1732'],
    ['2026-11-19.2048ms-grilla.a-prueba-1306', '2026-11-19.2048ms-grilla.a-prueba-1311'],
    ['2026-11-19.2048ms-grilla.a-prueba-1318', '2026-11-19.2048ms-grilla.a-prueba-1322'],
    ['2026-11-20.2048ms-red.a-prueba-1204', '2026-11-20.2048ms-red.a-prueba-1209'],
]


def estimar_s(by):
    """Δdesvío = ΔO / s_eff para cada par consecutivo; devuelve lista de (par, eje, ΔO, Δd) y 1/s por mínimos cuadrados."""
    pares = []
    for seq in SECUENCIAS:
        for a, b in zip(seq, seq[1:]):
            ra, rb = by.get(a), by.get(b)
            if not ra or not rb or ra['desvio_fila'] is None or rb['desvio_fila'] is None:
                continue
            for lado, k in (('fila', 'roi_y'), ('col', 'roi_x')):
                dO = rb[k] - ra[k]
                if abs(dO) >= 60:
                    pares.append((a.split('prueba-')[-1] + '->' + b.split('prueba-')[-1] + ' ' + a[:10], lado, dO,
                                  rb['desvio_' + lado] - ra['desvio_' + lado]))
    dO = np.array([p[2] for p in pares], float); dd = np.array([p[3] for p in pares], float)
    inv = float((dO @ dd) / (dO @ dO))
    res = dd - dO * inv
    sinv = float(np.sqrt(res @ res / max(len(dd) - 1, 1) / (dO @ dO)))
    return pares, inv, sinv


def main():
    rows = leer_crudo()
    reg = registro()
    sa, sesgo_ab, nab = sigma_a(rows)
    by = {r['carpeta']: r for r in rows}
    pares, inv, sinv = estimar_s(by)
    s143 = 1 / inv
    s143_lo, s143_hi = 1 / (inv + sinv), 1 / (inv - sinv)
    s_ajust = [r['s_ajustado'] for r in rows if r['s_ajustado'] and r['z_mm'] > 120]

    # filas solo-registro (crudo borrado)
    for c, d in reg.items():
        if (c in by and not by[c]['estado'].startswith('VACIA')) or d.get('desvio_pasos') is None:
            continue
        fecha = d.get('fecha', '')
        by.pop(c, None); rows[:] = [x for x in rows if x['carpeta'] != c]
        viejo = d.get('z_mm') is None and fecha >= '2026-11-17'   # 17/11 antes del arreglo: calibración de z 102 a z 143.5
        rows.append(dict(carpeta=c, tipo='prueba' if 'prueba' in c else 'captura',
                         muestra='sinmuestra' if 'sinmuestra' in c else 'muestra', fecha=fecha + ' (fecha del chequeo)',
                         color='b' if 'blue' in c else ('g' if 'green' in c else 'r'), z_mm=143.5 if fecha >= '2026-11-14' else 102.0,
                         roi_x=d['offset_roi'][0], roi_y=d['offset_roi'][1], estado='CRUDO BORRADO' + (' (registro con código viejo a z 143.5: NO fiable, no se grafica)' if viejo else ''), n_leds='',
                         desvio_fila=d['desvio_pasos'][0], desvio_col=d['desvio_pasos'][1], fuente='registro',
                         metodo='solo registro (chequeos/<carpeta>/centro.json; crudo ya no está)', b_fila=None, a_fila=None,
                         b_col=None, a_col=None))
    # radio BF anómalo respecto de las demás tomas del mismo color y z: otra configuración óptica (13/11 1206 = sin objetivo)
    grupos = defaultdict(list)
    for r in rows:
        if r.get('R_pasos'):
            grupos[(r['color'], r['z_mm'] > 120)].append(r['R_pasos'])
    for r in rows:
        r['anomalo'] = False
        if r.get('R_pasos') and r['color'] == 'r':   # solo rojo: hay muchas tomas; en azul/verde el R de tomas centradas es poco fiable
            med = float(np.median(grupos[(r['color'], r['z_mm'] > 120)]))
            if abs(r['R_pasos'] - med) > 0.10:
                r['anomalo'] = True
                r['estado'] = r['estado'] + f" / R ANÓMALO ({r['R_pasos']:.2f} vs {med:.2f} pasos): ¿otra configuración óptica?"
    # absoluto, incertidumbre, registro
    for r in rows:
        z = r['z_mm'] or 102.0
        s = S_Z102 if z < 120 else s143
        r['s_eff'] = s
        u = incertidumbre(r, sa) if r['fuente'] != 'registro' else [sa, sa]
        r['u_fila'], r['u_col'] = u
        if r['desvio_fila'] is not None and 'NO fiable' not in r['estado']:
            s_alt = S_Z102 if z < 120 else S_ALT
            r['A_fila_alt'] = 17 + r['desvio_fila'] + (OREF[1] - r['roi_y']) / s_alt
            r['A_col_alt'] = 15 + r['desvio_col'] + (OREF[0] - r['roi_x']) / s_alt
            r['A_fila'] = 17 + r['desvio_fila'] + (OREF[1] - r['roi_y']) / s
            r['A_col'] = 15 + r['desvio_col'] + (OREF[0] - r['roi_x']) / s
            # incertidumbre extra por s_eff (solo z 143.5): |ΔO|·σ(1/s)
            ex_f = abs(OREF[1] - r['roi_y']) * (abs(1 / S_ALT - 1 / s143) if z > 120 else 0.08 / S_Z102)
            ex_c = abs(OREF[0] - r['roi_x']) * (abs(1 / S_ALT - 1 / s143) if z > 120 else 0.08 / S_Z102)
            r['uA_fila'] = float(np.hypot(r['u_fila'] or 0, ex_f)); r['uA_col'] = float(np.hypot(r['u_col'] or 0, ex_c))
        else:
            r['A_fila'] = r['A_col'] = r['uA_fila'] = r['uA_col'] = None
        rg = reg.get(r['carpeta'])
        if rg and rg.get('desvio_pasos') and r['fuente'] != 'registro':
            r['reg_fila'], r['reg_col'] = rg['desvio_pasos']; r['reg_fecha'] = rg.get('fecha')
        elif rg and r['fuente'] != 'registro':
            r['reg_fila'] = r['reg_col'] = None; r['reg_fecha'] = (rg.get('fecha') or '') + ' ' + (rg.get('metodo') or '')
        else:
            r['reg_fila'] = r['reg_col'] = r['reg_fecha'] = None

    # caso especial: método distinto (arcos en bordes de ROI, cualitativo) para 24/11 -- ver README 30/11
    rows.sort(key=lambda r: (r['fecha'][:16], r['carpeta']))

    campos = ['carpeta', 'tipo', 'fecha', 'color', 'z_mm', 'muestra', 'roi_x', 'roi_y', 'estado', 'metodo', 'fuente',
              'desvio_fila', 'u_fila', 'desvio_col', 'u_col', 'A_fila', 'uA_fila', 'A_col', 'uA_col', 's_eff', 'A_fila_alt', 'A_col_alt', 'decision', 'bx_fila', 'bx_col', 'anomalo',
              'a_fila', 'a_col', 'b_fila', 'b_col', 'R_pasos', 'uniformidad_peor', 'reg_fila', 'reg_col', 'reg_fecha', 'n_leds']
    with open(os.path.join(AQUI, 'centros.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, campos, extrasaction='ignore'); w.writeheader()
        for r in rows:
            w.writerow({k: (f'{v:.4f}' if isinstance(v, float) else v) for k, v in r.items()})

    # ---------------- resumen numérico
    L = []
    L.append(f'sigma_a (dispersión robusta de (a)-(b), n={nab} componentes): {sa:.3f} pasos; mediana (a)-(b) {sesgo_ab:+.3f}')
    L.append(f's_eff z~143.5 desde {len(pares)} cambios de ROI: {s143:.0f} px/paso (1 sigma: {s143_lo:.0f}-{s143_hi:.0f}); '
             f's ajustado por (a) (espaciado de arcos), mediana {np.median(s_ajust):.0f} (n={len(s_ajust)}); '
             f'modelo pupila de entrada a 324 mm: {S_Z102 * (1 + 102 / 324) / (1 + 143.5 / 324):.0f}; 1/z: {S_Z102 * 102 / 143.5:.0f}')
    for p in pares:
        L.append(f'   par {p[0]} {p[1]}: ΔO {p[2]:+d} px, Δdesvío {p[3]:+.3f} -> s {p[2] / p[3] if p[3] else float("inf"):.0f}')
    # registro vs re-medido
    dif = [(r['carpeta'], r['desvio_fila'] - r['reg_fila'], r['desvio_col'] - r['reg_col']) for r in rows
           if r.get('reg_fila') is not None and r['desvio_fila'] is not None]
    mx = max(dif, key=lambda t: max(abs(t[1]), abs(t[2])))
    L.append(f'registro vs re-medido: n={len(dif)}, |Δ| máx {max(abs(mx[1]), abs(mx[2])):.3f} ({mx[0]}); '
             f'n con |Δ|>0.005: {sum(1 for t in dif if max(abs(t[1]), abs(t[2])) > 0.005)}')
    for t in dif:
        if max(abs(t[1]), abs(t[2])) > 0.005:
            L.append(f'   {t[0]}: Δ fila {t[1]:+.3f}, col {t[2]:+.3f}')
    open(os.path.join(AQUI, 'resumen_numeros.txt'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L))

    # ---------------- figura
    ok = [r for r in rows if r['A_fila'] is not None]
    xs = {r['carpeta']: i for i, r in enumerate(ok)}
    fig, axs = plt.subplots(3, 1, figsize=(15, 11), sharex=True, gridspec_kw=dict(height_ratios=[3, 3, 1.3]))
    for ax, comp, tit in ((axs[0], 'fila', 'eje en filas (y), referido al ROI 4000,1942'),
                          (axs[1], 'col', 'eje en columnas (x), referido al ROI 4000,1942')):
        for r in ok:
            x = xs[r['carpeta']]; c = r['color'] or 'r'
            hollow = r['muestra'] == 'sinmuestra'
            ms = 8 if r['tipo'] == 'prueba' else 5
            if r['anomalo']:
                ax.plot(x, r['A_' + comp], 'x', color='0.45', ms=8, mew=1.5)
                continue
            ax.errorbar(x, r['A_' + comp], yerr=r['uA_' + comp], fmt=MRK[c], ms=ms, color=COL[c],
                        mfc='white' if hollow else COL[c], mec=COL[c], lw=1, elinewidth=1, capsize=0,
                        alpha=0.45 if r['fuente'] == 'registro' else 1)
        ax.set_ylabel(f'LED {comp} [pasos]'); ax.set_title(tit, fontsize=10, loc='left')
        ax.grid(axis='y', color='0.9'); ax.set_axisbelow(True)
        for s in ('top', 'right'):
            ax.spines[s].set_visible(False)
    # z y días
    z143 = [xs[r['carpeta']] for r in ok if r['z_mm'] > 120]
    dias = defaultdict(list)
    for r in ok:
        dias[r['fecha'][:10]].append(xs[r['carpeta']])
    for ax in axs:
        if z143:
            ax.axvspan(min(z143) - 0.5, len(ok) - 0.5, color='0.95', zorder=-1)
        for d, ii in dias.items():
            ax.axvline(min(ii) - 0.5, color='0.85', lw=0.6)
    for d, ii in dias.items():
        axs[2].text(np.mean(ii), 0.5, d[5:].replace('-', '/'), ha='center', va='center', fontsize=8, rotation=90)
    axs[2].set_yticks([]); axs[2].set_ylim(0, 1)
    axs[2].plot([r and xs[r['carpeta']] for r in ok], [0.08] * len(ok), '|', color='0.4')
    axs[2].set_xlabel('tomas en orden cronológico (cada día entre líneas grises; fondo gris = z ≈ 143.5 mm, blanco = z ≈ 99.5–102 mm)')
    for s in ('top', 'right', 'left'):
        axs[2].spines[s].set_visible(False)
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker=MRK[c], color=COL[c], ls='', ms=8, label=LAM[c]) for c in 'rgb']
    h += [Line2D([], [], marker='o', color='0.3', mfc='white', ls='', ms=8, label='sin muestra (hueco)'),
          Line2D([], [], marker='o', color='0.3', ls='', ms=8, label='prueba de centrado (grande)'),
          Line2D([], [], marker='o', color='0.3', ls='', ms=5, label='captura completa (chico)'),
          Line2D([], [], marker='o', color='0.3', ls='', ms=8, alpha=0.45, label='solo registro (crudo borrado)'),
          Line2D([], [], marker='x', color='0.45', ls='', ms=8, mew=1.5, label='radio BF anómalo (¿otra óptica?)')]
    axs[0].legend(handles=h, ncol=4, fontsize=8, loc='upper left', frameon=False)
    fig.suptitle('Eje de iluminación entre días: LED bajo el eje óptico (precaptura centro), referido a un ROI fijo', fontsize=12)
    fig.tight_layout(); fig.savefig(os.path.join(AQUI, 'eje_entre_dias.png'), dpi=110); plt.close(fig)


if __name__ == '__main__':
    main()
