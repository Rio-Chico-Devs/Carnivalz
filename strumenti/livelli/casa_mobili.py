"""I mobili storti della grande casa (Bru, 2 gennaio 2027, cinque immagini, non nel repo): l'armadio; il pendolo, la poltrona a
righe, lo scrittoio, la libreria; il divano a righe; il pianoforte di marmo nero col suo sgabello; il comodino col vaso. Su fondo
trasparente, circa sette volte piu' grandi di Lei.
    /usr/bin/python3 -I strumenti/livelli/casa_mobili.py ARMADIO QUATTRO DIVANO PIANO COMODINO [cartella_anteprime]
Bru (v243): "i nuovi oggetti non mi piacciono non modificarli e mettili cosi'". Quindi i loro disegni come sono, soltanto
rimpiccioliti alla misura di Lei: niente linee rifatte, tinte nuove o ritocchi a mano (quelli erano della v239). La riduzione e'
Lanczos, un poco nitida; nessun pixel prende un colore piu' chiaro o piu' scuro di quelli che il disegno ha in quel punto.
Scrive pezzi/casa/interni/<nome>.png (stessi nomi e misure di prima: le stanze non cambiano) e li aggiorna in elementi.json."""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_interni as ci         # noqa: E402

ART, CART = ci.ART, ci.CART
# nome: immagine, riquadro, altezza alla scala di Lei
OGGETTI = {'armadio_onda': (0, (171, 83, 847, 942), 118),
           'pendolo_onda': (1, (58, 54, 267, 704), 104),
           'poltrona_righe': (1, (312, 334, 537, 704), 59),
           'scrittoio_onda': (1, (573, 352, 962, 704), 58),
           'libreria_onda': (1, (997, 90, 1293, 704), 98),
           'divano_righe': (2, (60, 149, 1188, 747), 67),
           'pianoforte': (3, (108, 115, 915, 942), 98),
           'comodino_onda': (4, (233, 117, 791, 925), 62)}
NITIDO = 0.6          # quanto si rinforza il contrasto fra un pixel e i vicini
COPERTO = 0.36        # da quanta parte coperta un pixel e' pieno: cosi' restano le parti sottili e il bordo scuro del disegno


def riduci(a, alto):
    """il disegno (RGBA) alto `alto` pixel"""
    H, W = a.shape[:2]; w = int(round(W * alto / H)); al = a[..., 3:].astype(np.float32) / 255; c = a[..., :3].astype(np.float32)
    def R(x, f): return np.stack([np.asarray(Image.fromarray(x[..., k]).resize((w, alto), f)) for k in range(x.shape[2])], -1)
    p = R(al, Image.LANCZOS); o = R(c * al, Image.LANCZOS) / np.maximum(p, 0.05); pieno = R(al, Image.BOX)[..., 0]
    m = (pieno >= COPERTO)[..., None].astype(np.float32)
    def g(x): return ndi.gaussian_filter(x, (0.8, 0.8, 0))
    o = o + NITIDO * (o - g(o * m) / np.maximum(g(m), 1e-3))
    # i limiti: il piu' scuro e il piu' chiaro che il disegno ha sotto quel pixel
    k = (int(np.ceil(H / alto)), int(np.ceil(W / w)), 1); op = al > 0.5
    giu = ndi.minimum_filter(np.where(op, c, 255), k); su = ndi.maximum_filter(np.where(op, c, 0), k)
    y = np.minimum(((np.arange(alto) + 0.5) * H / alto).astype(int), H - 1); x = np.minimum(((np.arange(w) + 0.5) * W / w).astype(int), W - 1)
    giu, su = giu[y][:, x], su[y][:, x]; o = np.where(su >= giu, np.clip(o, giu, su), o)
    fuori = np.zeros((alto, w, 4), np.uint8); fuori[..., :3] = np.round(np.clip(o, 0, 255)); fuori[..., 3] = m[..., 0] * 255
    fuori[fuori[..., 3] == 0] = 0
    return fuori


def main():
    if len(sys.argv) < 6: sys.exit(__doc__)
    fogli = [np.asarray(Image.open(p).convert('RGBA')) for p in sys.argv[1:6]]; prove = sys.argv[6] if len(sys.argv) > 6 else None
    dove = os.path.join(ART, CART, 'elementi.json'); tutto = json.load(open(dove, encoding='utf-8')); fatti = {}
    for nome, (n, (x0, y0, x1, y1), alto) in OGGETTI.items():
        o = riduci(fogli[n][y0:y1, x0:x1], alto); fatti[nome] = o; h, w = o.shape[:2]
        prima = tutto['elementi'].get(nome, {})
        if prima and (prima['w'], prima['h']) != (w, h): print(nome, 'cambia misura', (prima['w'], prima['h']), (w, h))
        Image.fromarray(o).save(os.path.join(ART, CART, nome + '.png'), optimize=True)
        tutto['elementi'][nome] = {'file': CART + nome + '.png', 'w': w, 'h': h, 'piede': [w // 2, h - 1], 'tipo': 'in_piedi'}
    ci.scrivi_elenco(tutto['elementi'])
    if prove:
        os.makedirs(prove, exist_ok=True); k = 4
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA').crop((0, 0, 40, 74))
        v = [lei] + [Image.fromarray(o) for o in fatti.values()]; f = Image.new('RGBA', (sum(p.width + 6 for p in v) * k, 124 * k), (104, 92, 84, 255)); x = 0
        for p in v: f.alpha_composite(p.resize((p.width * k, p.height * k), 0), (x, (122 - p.height) * k)); x += (p.width + 6) * k
        f.convert('RGB').save(os.path.join(prove, 'mobili.png'))


if __name__ == '__main__':
    main()
