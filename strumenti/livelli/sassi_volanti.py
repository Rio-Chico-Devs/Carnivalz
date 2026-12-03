"""I sassi che levitano (il disegno 141 di Bru, sasso_levita.py) in giro per le zone della demo (Bru: "mettine un po' in
giro per la mappa nei punti migliori per dare piu' scena alla mappa").

Dove (POSTI): dove si vedono passando, accanto alla strada che si fa, mai sopra:
  - all'arrivo, due attorno al prato torto dove appare Lei (li' lo spazio si e' avvitato e i sassi si sono staccati da
    terra): uno in alto a sinistra e uno in basso a destra del punto dove appare;
  - al pasto del goblin, a destra della strada di mattoni che sale a nord;
  - all'albero, nel prato fra la strada e la chioma del grande albero;
  - al masso, uno sulla piattaforma accanto al cratere della capsula e uno fra la strada e la parete della piattaforma.
La radura della Guida resta vuota (e' fatta per esserlo); il ruscello ha gia' l'acqua, lo stagno e il ponte.

Ogni sasso e' un pezzo in piedi della zona (<zona>_pezzi.json) che si muove sempre (<zona>.json, 'animati'): i 48
fotogrammi del masso che sale e scende coi sassolini attorno, come nella GIF. Il piede del pezzo e' il punto del prato
sotto il masso: da li' l'ordine con Lei (chi ha il piede piu' in basso e' davanti) e l'ombra, che ombre_cose.py fa con
quelle delle altre cose (le impronte del masso e dei sassolini, staccate da loro, a due toni). Lei non ci passa sotto
(il masso e' piu' basso della sua testa): sotto il masso i passi sono chiusi da un ovale. Due fogli con le fasi diverse
('a' e 'b', mezzo giro l'uno dall'altro), cosi' due sassi della stessa zona non vanno su e giu' insieme.

  python3 strumenti/livelli/sassi_volanti.py
      scrive i fogli in art/livelli/pezzi/volante/ (volante_a.png, volante_a_fotogrammi.png, ...), mette i sassi nelle
      zone (pezzi, animati, passi) e rifa' le mappe delle zone con le ombre (ombre_cose.py, dalle mappe del commit
      b1fddd1, come tutte le ombre delle cose). Si puo' rifare: i sassi di prima si tolgono. Se un sasso si sposta,
      l'ovale chiuso dove stava resta: prima si rimettono i passi di prima (git) e poi si rifa'.
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import sasso_levita as sl          # noqa: E402

REPO = os.path.abspath(os.path.join(QUI, '..', '..'))
LIV = os.path.join(REPO, 'art', 'livelli')
CARTELLA = 'pezzi/volante'
FASI = {'a': 0, 'b': sl.N // 2}       # di quanti fotogrammi e' avanti il giro di ogni foglio
# zona -> [(foglio, x, y del punto del prato sotto il masso, di quanti pixel e' alto da terra il fondo del masso)]
POSTI = {
    'comparsa': [('a', 505, 365, 30), ('b', 790, 500, 25)],
    'pasto': [('a', 760, 250, 27)],
    'albero': [('a', 620, 250, 28)],
    'masso': [('a', 1060, 280, 27), ('b', 580, 300, 26)],
}
SOTTO = (18, 8)                       # l'ovale dei passi chiusi sotto il masso: mezza larghezza, mezza altezza
ZONE = ('comparsa', 'guida', 'pasto', 'albero', 'masso')    # quelle a cui ombre_cose.py rifa' le ombre
OMBRE_DA = 'b1fddd1'                  # le mappe senza le ombre delle cose: ombre_cose.py le rifa' da li'


def fogli():
    """i fotogrammi di ogni foglio ({nome: [immagini RGBA]}) e il piede nel foglio: x sotto il mezzo del masso, y della
    riga sotto il suo fondo (il prato e' piu' giu' dell'altezza di ogni posto)"""
    pezzi = sl.moti()
    mx, my = sl.MARGINE
    W = max(p['x'] + p['spr'].shape[1] for p in pezzi) + 2 * mx
    H = max(p['y'] + p['spr'].shape[0] for p in pezzi) + 2 * my
    giro = []
    for f in range(sl.N):
        a = np.zeros((H, W, 4), np.uint8)
        sl.disegna(a, sl.posti(pezzi, f), mx, my)
        giro.append(a)
    m = pezzi[0]
    piede = (mx + m['x'] + m['spr'].shape[1] // 2, my + m['y'] + m['spr'].shape[0])
    return {k: [giro[(f + d) % sl.N] for f in range(sl.N)] for k, d in FASI.items()}, piede


def scrivi_fogli():
    fr, piede = fogli()
    for k, giro in fr.items():
        Image.fromarray(giro[0], 'RGBA').save(os.path.join(LIV, CARTELLA, 'volante_%s.png' % k))
        Image.fromarray(np.concatenate(giro, 1), 'RGBA').save(os.path.join(LIV, CARTELLA, 'volante_%s_fotogrammi.png' % k))
    return piede


def _scrivi(percorso, dati):
    with open(percorso, 'w', encoding='utf-8') as f:
        json.dump(dati, f, indent=1, ensure_ascii=False)
        f.write('\n')


def metti(zona, piede):
    """i sassi della zona: i pezzi (via quelli di prima), gli animati, i passi chiusi sotto"""
    fz = os.path.join(LIV, zona + '.json')
    pianta = json.load(open(fz, encoding='utf-8'))
    posti = POSTI.get(zona, [])
    fp = os.path.join(LIV, pianta['pezzi'])
    pj = json.load(open(fp, encoding='utf-8'))
    pj['pezzi'] = [p for p in pj['pezzi'] if not p[0].startswith(CARTELLA + '/')]
    for (k, x, y, alto) in posti:
        pj['pezzi'].append(['%s/volante_%s.png' % (CARTELLA, k), x, y, piede[0], piede[1] + alto])
    if posti and 'sassi_volanti' not in pj['_nota']:
        pj['_nota'] += ' I sassi che levitano li mette strumenti/livelli/sassi_volanti.py.'
    _scrivi(fp, pj)
    an = {k: v for k, v in pianta.get('animati', {}).items() if not k.startswith(CARTELLA + '/')}
    for k in sorted(set(p[0] for p in posti)):
        an['%s/volante_%s.png' % (CARTELLA, k)] = {'file': '%s/volante_%s_fotogrammi.png' % (CARTELLA, k), 'n': sl.N,
                                                   'ms': sl.MS}
    if an or 'animati' in pianta:
        pianta['animati'] = an
    _scrivi(fz, pianta)
    fpa = os.path.join(LIV, pianta['passi'])
    a = np.asarray(Image.open(fpa).convert('RGBA')).copy()
    Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    chiusi = 0
    for (k, x, y, alto) in posti:
        m = ((X - x) / SOTTO[0]) ** 2 + ((Y - y) / SOTTO[1]) ** 2 <= 1
        chiusi += int((m & (a[..., 3] > 0)).sum())
        a[m] = 0
    Image.fromarray(a, 'RGBA').save(fpa)
    print(zona, 'sassi', len(posti), '- passi chiusi', chiusi)


def ombre():
    """le mappe delle zone rifatte con le ombre delle cose, sassi compresi (dalle mappe senza, come per tutte le ombre)"""
    import ombre_cose as oc
    for z in ZONE:
        r = subprocess.run(['git', '-C', REPO, 'show', '%s:art/livelli/%s.png' % (OMBRE_DA, z)], capture_output=True,
                           check=True)
        with open(os.path.join(LIV, z + '.png'), 'wb') as f:
            f.write(r.stdout)
        oc.rifai(z)


if __name__ == '__main__':
    assert set(POSTI) <= set(ZONE), set(POSTI) - set(ZONE)
    piede = scrivi_fogli()
    for z in ZONE:
        metti(z, piede)
    ombre()
