#!/usr/bin/env python3
"""perfiles_borde.py -- control independiente del ajuste: cociente LED de borde / LED del eje a lo largo de las filas del ROI
(mediana en las columnas 400:720), para los dos LEDs de la cruz en la dirección de las filas.

Con el eje centrado, ningún cociente baja de ~0.3 dentro del ROI; si el eje está corrido, el arco de uno de los dos LEDs entra
en el ROI y su cociente cae a ~0. No da un número de centro, pero decide entre (a) y (b) cuando discrepan (ver README).
Uso:  python3 perfiles_borde.py <carpeta>[,<carpeta>...] <color r|g|b> [paso: 1 (z~102, LEDs (16,15),(18,15)) | 2 (z~143.5, (15,15),(19,15))]
"""
import glob
import sys

import numpy as np
from PIL import Image

I = '/home/chanoscopio/Documents/AleYLu/imagenes_tomadas'


def cuentas_ms(root, r, c, col):
    ts = glob.glob(f'{I}/{root}/fila{r}_col{c}_color{col}/*ms')
    t = sorted(ts, key=lambda s: float(s.split('/')[-1][:-2]))[0]
    tn = t.split('/')[-1]; ms = float(tn[:-2])
    im = np.mean([np.array(Image.open(f), float) for f in glob.glob(t + '/*.tif*')], 0)
    dk = glob.glob(f'{I}/{root}-dark/*/{tn}/*.tif*')[:2]
    d = np.mean([np.array(Image.open(f), float) for f in dk], 0) if dk else 188.0
    return (im - d) / ms


def main():
    col = sys.argv[2]; paso = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    for root in sys.argv[1].split(','):
        c0 = cuentas_ms(root, 17, 15, col); out = []
        for (r, c) in [(17 - paso, 15), (17 + paso, 15)]:
            q = cuentas_ms(root, r, c, col) / np.maximum(c0, 1); p = np.median(q[:, 400:720], 1)
            out.append(f'({r},{c}) y0-40 {np.median(p[:40]):.2f}  y200 {np.median(p[180:220]):.2f}  y560 {np.median(p[540:580]):.2f}  '
                       f'y920 {np.median(p[900:940]):.2f}  y1080-1120 {np.median(p[-40:]):.2f}')
        print(root, ' | '.join(out))


if __name__ == '__main__':
    main()
