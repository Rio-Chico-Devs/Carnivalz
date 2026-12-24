"""Altri elementi della grande casa (Bru, le loro immagini 82-86, non nel repo: "ecco altri elementi per la grande
casa"): la sedia a dondolo, la dormeuse di velluto, il tavolino col lume a petrolio, la pianta secca nel vaso di
pietra, il mappamondo. Ognuno su fondo trasparente, a pixel finti di circa 8 px: staccato dal fondo (alfa), alla scala
di Lei (1 m = 45 px: l'altezza in OGGETTI), ricalcati insieme (casa_interni.ricalca_tutto, una tavolozza), il contorno
nero fatto il tono piu' scuro del colore che tocca (jondoh_pezzi.senza_nero, niente linee nere come in Lei), scritti in
pezzi/casa/interni/ e nel suo elementi.json (casa_interni.scrivi_elenco li tiene ai giri dopo). Poi casa_stanze.py li
mette nelle stanze (al posto dei segnaposto 14, 15 e 19) e notte.py rifa' la notte.

    /usr/bin/python3 -I strumenti/livelli/casa_oggetti.py SEDIA DORMEUSE TAVOLINO PIANTA MAPPAMONDO [cartella_anteprime]
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_interni as ci         # noqa: E402
import jondoh_pezzi as jp         # noqa: E402

ART, CART = ci.ART, ci.CART
# nome, altezza alla scala di Lei (px): la sedia a dondolo ~1,05 m, la dormeuse ~1 m allo schienale (lunga ~1,8 m),
# il tavolino col lume ~1,15 m, la pianta nel vaso ~1,3 m, il mappamondo sul piede ~1,25 m (il segnaposto 15: 56)
OGGETTI = [('sedia_dondolo', 48), ('dormeuse', 45), ('tavolino_lume', 52), ('pianta_secca', 58), ('mappamondo', 56)]


def stacca(p, alto):
    """l'oggetto dal suo fondo trasparente, senza i puntini staccati, alla scala del gioco: (rgb, maschera)"""
    a = np.asarray(Image.open(p).convert('RGBA'))
    m = a[..., 3] > 128
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    if n > 1:
        dim = ndimage.sum(m, lab, np.arange(1, n + 1))
        m = np.isin(lab, 1 + np.nonzero(dim >= 0.005 * dim.max())[0])
    ys, xs = np.nonzero(m)
    sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    return ci.scala(a[sl][..., :3], m[sl], alto / (ys.max() - ys.min() + 1))


def main():
    if len(sys.argv) < 6:
        sys.exit(__doc__)
    percorsi, prove = sys.argv[1:6], (sys.argv[6] if len(sys.argv) > 6 else None)
    parti = {nome: stacca(p, alto) for (nome, alto), p in zip(OGGETTI, percorsi)}
    pezzi, tela, R = ci.ricalca_tutto(parti)
    pe = os.path.join(ART, CART, 'elementi.json')
    elenco = json.load(open(pe))['elementi']
    fatti = {}
    for nome, t in pezzi.items():
        t = jp.senza_nero(t)
        ys, xs = np.nonzero(t[..., 3])
        t = t[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        f = CART + nome + '.png'
        Image.fromarray(t).save(os.path.join(ART, f))
        h, w = t.shape[:2]
        elenco[nome] = {'file': f, 'w': w, 'h': h, 'piede': [w // 2, h - 1], 'tipo': 'in_piedi'}
        fatti[nome] = t
        print(' ', nome, w, 'x', h, 'colori', len(np.unique(t[t[..., 3] > 0][:, :3], axis=0)))
    ci.scrivi_elenco(elenco)
    if prove:
        os.makedirs(prove, exist_ok=True)
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        ci.foglio_prova(fatti, os.path.join(prove, 'oggetti_casa.png'), lei.crop((0, 0, 40, 74)) if lei.width > 40 else lei)


if __name__ == '__main__':
    main()
