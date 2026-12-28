"""Il velo della palude (dicembre 2026, Bru: "stessa cosa l'entrata della palude, la visuale deve essere fatta in modo che
non si notino i difetti dell'utilizzo delle immagini"): come nella base, dove finisce il disegno c'e' lo stesso colore
di fuori mappa. Il buio del bosco cresce, sfumato, dal fogliame in fuori seguendone la forma e chiude tutto al bordo;
nei passaggi (il canale) si chiude solo in fondo. Un'immagine a un quarto (<zona>_velo.png, alfa) che la pagina stende
sopra le chiome e sopra Lei.   /usr/bin/python3 -I strumenti/livelli/velo.py
"""
import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art', 'livelli')
FONDO = (6, 17, 15)
ZONE = ('palude_ingresso', 'palude_rane', 'palude_tartaruga')


def dolce(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


for z in ZONE:
    a = np.asarray(Image.open(os.path.join(ART, z + '.png')).convert('RGB')).astype(float)
    L = a @ np.array([0.3, 0.59, 0.11]); H, W = L.shape
    s = np.sqrt(np.maximum(0, ndimage.uniform_filter(L * L, 15) - ndimage.uniform_filter(L, 15) ** 2))
    vivo = ndimage.binary_opening((s > 9) | (L > 62), iterations=5)          # il disegno; il resto e' verde piatto
    lab, n = ndimage.label(vivo); vivo = lab == np.bincount(lab.ravel())[1:].argmax() + 1
    vivo = ndimage.binary_fill_holes(vivo)
    d = ndimage.distance_transform_edt(~vivo)
    yy, xx = np.mgrid[0:H, 0:W]
    lato = np.minimum(xx, W - 1 - xx); sopra = np.minimum(yy, H - 1 - yy)
    acqua = np.asarray(Image.open(os.path.join(ART, z + '_guado.png')))[..., 3] > 0
    canale = ndimage.gaussian_filter(ndimage.binary_dilation(acqua, iterations=30).astype(float), 24)
    fuori = dolce((d + 6) / 95.0)
    onda = 26 * ndimage.zoom(np.random.default_rng(4).random((H // 60 + 3, W // 60 + 3)), 60, order=3)[:H, :W]
    bl = dolce((130 + onda - lato) / 120.0)
    bs = dolce((96 * (1 - 0.55 * canale) + onda * (1 - canale) - sopra) / (90 * (1 - 0.5 * canale)))
    alfa = 1 - (1 - fuori) * (1 - bl) * (1 - bs)
    alfa = ndimage.gaussian_filter(alfa, 5, mode='nearest')
    q = np.zeros((H // 4, W // 4, 4), np.uint8); q[..., :3] = FONDO
    q[..., 3] = np.round(255 * np.clip(ndimage.uniform_filter(alfa, 4)[2::4, 2::4] * 1.02, 0, 1))
    q[0, :, 3] = q[-1, :, 3] = q[:, 0, 3] = q[:, -1, 3] = 255
    Image.fromarray(q).save(os.path.join(ART, z + '_velo.png'))
    f = os.path.join(ART, z + '.json')
    m = json.load(open(f)); m['velo'] = z + '_velo.png'; m['fondo'] = list(FONDO)
    m['nuvole'] = False          # niente ombra delle nuvole: sotto il bosco faceva una fascia azzurra tagliata dritta
    with open(f, 'w') as g:
        json.dump(m, g, indent=1, ensure_ascii=False); g.write('\n')
    print(z, 'vivo', round(vivo.mean(), 2))

# ---- le pozze (l'entrata): il bosco fa ombra sul terreno davanti, e a sinistra chiude lui la scena; a destra e in basso
# si va in altre zone: li' niente
z = 'pozze'
W, H = Image.open(os.path.join(ART, z + '.png')).size
yy, xx = np.mgrid[0:H, 0:W].astype(float)
r = np.random.default_rng(8)
onda = ndimage.zoom(r.random((H // 80 + 3, W // 80 + 3)), 80, order=3)[:H, :W] - 0.5
ombra = 0.42 * dolce((452 + 90 * onda - yy) / 200.0) * dolce((yy - 120) / 120.0)
ombra *= 1 - 0.6 * np.exp(-((xx - 650) / 105.0) ** 2)                # sul varco resta la luce che scende dai raggi
lato = dolce((112 + 80 * onda - xx) / 112.0)
fondo = dolce((yy - 575 - 50 * onda) / 75.0) * dolce((372 - xx) / 150.0) * 0.92
alfa = ndimage.gaussian_filter(1 - (1 - ombra) * (1 - lato) * (1 - fondo), 6, mode='nearest')
q = np.zeros((H // 4, W // 4, 4), np.uint8); q[..., :3] = FONDO
q[..., 3] = np.round(255 * np.clip(ndimage.uniform_filter(alfa, 4)[2::4, 2::4], 0, 1))
Image.fromarray(q).save(os.path.join(ART, z + '_velo.png'))
f = os.path.join(ART, z + '.json')
m = json.load(open(f)); m['velo'] = z + '_velo.png'; m['fondo'] = list(FONDO); m['nuvole'] = False
with open(f, 'w') as g:
    json.dump(m, g, indent=1, ensure_ascii=False); g.write('\n')
print(z, 'ombra', round(float(ombra.max()), 2))

# ---- la pianura: la stessa palude continua a sinistra; il bosco fa ombra sull'erba attorno (il resto resta al sole)
from PIL import ImageDraw  # noqa: E402
z = 'pianura'
im = Image.new('L', (W, H), 0)
ImageDraw.Draw(im).polygon([(0, 0), (520, 0), (500, 90), (560, 150), (690, 170), (655, 265), (520, 295), (440, 355), (250, 400), (0, 418)], fill=1)
dentro = np.asarray(im) > 0
d = ndimage.distance_transform_edt(~dentro); di = ndimage.distance_transform_edt(dentro)
alfa = ndimage.gaussian_filter(np.where(dentro, 0.10 + 0.24 * dolce(1 - di / 90.0), 0.34 * dolce(1 - d / (150.0 + 90 * onda))), 9, mode='nearest')
q[..., 3] = np.round(255 * np.clip(ndimage.uniform_filter(alfa, 4)[2::4, 2::4], 0, 1))
Image.fromarray(q).save(os.path.join(ART, z + '_velo.png'))
f = os.path.join(ART, z + '.json')
m = json.load(open(f)); m['velo'] = z + '_velo.png'
with open(f, 'w') as g:
    json.dump(m, g, indent=1, ensure_ascii=False); g.write('\n')
print(z, 'ombra', round(float(alfa.max()), 2))
