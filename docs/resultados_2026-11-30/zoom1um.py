import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, sys
o=np.load(sys.argv[1]); a=np.abs(o); px=258/o.shape[0]  # µm per HR px
c=o.shape[0]//2; h=50  # 100 px = 25.8 µm
z=a[c-h:c+h, c-h:c+h]; z=(z-z.mean())/z.std()
fig,ax=plt.subplots(1,2,figsize=(13,6))
ax[0].imshow(z,cmap='gray',interpolation='nearest',extent=[0,2*h*px,2*h*px,0],vmin=-2.5,vmax=2.5)
ax[0].set_title(f'amplitud, zoom {2*h*px:.1f} µm (1 px = {px*1000:.0f} nm, sin interpolar)'); ax[0].set_xlabel('µm'); ax[0].set_ylabel('µm')
p=z[:, :].mean(1); y=np.arange(2*h)*px
ax[1].plot(y,p,'.-'); ax[1].set_xlabel('y (µm)'); ax[1].set_ylabel('amplitud normalizada, promedio sobre columnas')
for t in np.arange(0,y[-1],1.0): ax[1].axvline(t,color='0.85',lw=.6)
ax[1].set_title('perfil perpendicular a las líneas (grilla gris = 1 µm)')
plt.tight_layout(); plt.savefig(sys.argv[2],dpi=110)
