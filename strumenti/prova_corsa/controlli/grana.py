"""Quanto sono grossi i tratti di un disegno rispetto ai pixel di Lei (Bru, dicembre 2026: "hanno i pixel troppo grossi forse o
troppo sminchiati ... devi darmi grandezze fisse per i disegni in modo che si vedano puliti e non blurrosi").

Lungo ogni riga e colonna si misurano le macchie sottili, chiuse fra due salti di luce opposti: quante sono larghe 3 px o
piu'. Le scene che per Bru funzionano stanno a 35% o meno (Squarcio 16, base 18, casa 25, il parco di Meridia 27, Meridia
35); il Vuoto v213 e' a 39, la palude a 41, salita e arena a 48, pianura, valle e cima a 52. E' un indizio, non un giudice:
l'ultima parola e' di Bru. La nitidezza e' quanto cambia l'immagine a 1 px rispetto a 4 px (Lei 0.70, base e Squarcio 0.62,
palude 0.47, cima 0.37).

  /usr/bin/python3 -I strumenti/prova_corsa/controlli/grana.py [--doppio] IMMAGINE...     (2 s l'una)
  --doppio: il disegno e' grande il doppio del gioco (2688x1512): si guarda dimezzato, com'e' nel gioco
"""
import sys

import numpy as np
from PIL import Image

LIMITE = 35


def misura(im):
    a = np.asarray(im.convert('RGB')).astype(float)
    L, vis = a @ np.array([.3, .59, .11]), a.max(-1) >= 26
    largo = np.zeros(9)
    for M, V in ((L, vis), (L.T, vis.T)):
        for r, v in zip(M, V):
            d = np.diff(r)
            salti = []                               # i bordi: i salti attaccati dello stesso segno sono uno solo
            for k in np.flatnonzero(np.abs(d) > 11):
                if salti and k - salti[-1][1] <= 1 and (d[k] > 0) == (salti[-1][2] > 0):
                    salti[-1][1] = k
                    salti[-1][2] += d[k]
                else:
                    salti.append([k, k, d[k]])
            for (a0, a1, s), (b0, b1, t) in zip(salti, salti[1:]):
                w = int(round((b0 + b1 - a0 - a1) / 2))
                if abs(s) > 22 and abs(t) > 22 and s * t < 0 and 1 <= w <= 8 and v[a1 + 1]:
                    largo[w] += 1
    cambio = [np.mean([np.minimum(np.abs(M[:, k:] - M[:, :-k]), 60)[V[:, k:] & V[:, :-k]].mean()
                       for M, V in ((L, vis), (L.T, vis.T))]) for k in (1, 4)]
    return 100 * largo[3:].sum() / max(largo.sum(), 1), cambio[0] / cambio[1]


if __name__ == '__main__':
    doppio = '--doppio' in sys.argv
    for f in [q for q in sys.argv[1:] if not q.startswith('--')]:
        im = Image.open(f).convert('RGB')
        g = im.resize((im.width // 2, im.height // 2), Image.BOX) if doppio else im
        grossi, nitidezza = misura(g)
        print('%s %dx%d: tratti da 3 px in su %.0f%% (%s), nitidezza %.2f' % (
            f.split('/')[-1], im.width, im.height, grossi, 'pulito' if grossi <= LIMITE else 'troppo grossi', nitidezza))
