"""Le ombre nuove delle cose (ombre_cose.py) sulla mappa del ruscello, poi l'acqua sopra (acque.ruscello).

La mappa del ruscello senza l'acqua nuova (quella del commit acque.BASE_RUSCELLO) e' la catena di ruscello_radenna
(pianta, disegna, decora, luce turchese, ombre, riadatta) piu' i ritocchi fatti dopo (la pozza col contorno fuso,
l'acqua di prima...). Le ombre si rifanno senza perdere i ritocchi: la catena si fa due volte, con le ombre di prima
(il codice e i pezzi del commit PRIMA, estratti in una cartella a parte) e con quelle di adesso; dove la mappa e'
proprio quella della catena di prima prende la catena di adesso, il resto (i ritocchi) resta com'e'.

  python3 strumenti/livelli/ombre_ruscello.py
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
REPO = os.path.abspath(os.path.join(QUI, '..', '..'))
PRIMA = 'e0ecc27'          # le ombre di prima: col codice e i pezzi di questo commit la catena rifa' la mappa base

CATENA = """
import os, sys
import numpy as np
radice, uscita = sys.argv[1:3]
sys.path.insert(0, os.path.join(radice, 'strumenti', 'livelli')); sys.path.insert(1, os.path.join(radice, 'strumenti'))
import ruscello_radenna as R
t, F = R.pianta()
terreno, G = R.disegna(t, F)
terreno = R.riadatta(R.ombre(R.luce_turchese(R.decora(terreno, G), G), G), G)
np.save(uscita, np.rint(np.clip(terreno, 0, 255)).astype(np.uint8))
"""


def catena(radice, uscita):
    subprocess.run([sys.executable, '-c', CATENA, radice, uscita], check=True)
    return np.load(uscita).astype(int)


def base():
    """la mappa base del ruscello con le ombre nuove e i ritocchi di prima"""
    import io
    import acque
    with tempfile.TemporaryDirectory() as tmp:
        vecchio = os.path.join(tmp, 'prima')
        os.makedirs(vecchio)
        arch = subprocess.run(['git', '-C', REPO, 'archive', PRIMA, 'strumenti', 'art/livelli'], capture_output=True,
                              check=True).stdout
        subprocess.run(['tar', '-x', '-C', vecchio], input=arch, check=True)
        O = catena(vecchio, os.path.join(tmp, 'prima.npy'))
        N = catena(REPO, os.path.join(tmp, 'ora.npy'))
    r = subprocess.run(['git', '-C', REPO, 'show', '%s:art/livelli/ruscello.png' % acque.BASE_RUSCELLO],
                       capture_output=True, check=True)
    B = np.asarray(Image.open(io.BytesIO(r.stdout)).convert('RGB')).astype(int)
    uguale = (O == B).all(-1)
    print('ruscello: ombre cambiate', int((O != N).any(-1).sum()), 'px; ritocchi tenuti', int((~uguale).sum()), 'px')
    return np.where(uguale[..., None], N, B)


if __name__ == '__main__':
    import acque
    acque.ruscello(base())
