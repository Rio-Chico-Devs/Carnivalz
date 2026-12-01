"""Rifa' i pezzi delle piante (piante.py, coi semi di sempre) e aggiorna tutte le zone che li usano, senza rifare le
mappe: gli alberi a serpente e dritti e i cespugli (pezzi/ruscello/ e le copie fuse in pezzi/ruscello/fusi/), il grande
albero (pezzi/pianure/albero_alto_gigante.png). Il posto delle piante nelle zone resta quello; se il disegno di un pezzo
e' cambiato di misura (le punte delle foglie che escono), in ogni art/livelli/<zona>_pezzi.json il suo piede nel
disegno diventa quello nuovo.

  python3 strumenti/livelli/rifai_piante.py
"""
import glob
import json
import os
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ruscello_radenna as rr     # noqa: E402
import scene_pianure as sp        # noqa: E402

rr.prepara_piante()
rr.prepara_fusi()
sp.albero_gigante()
piedi = {}
for (n, che, alto, seme) in rr.PIANTE:
    f, piede, misura = rr.pezzo(n)
    piedi['pezzi/ruscello/fusi/' + os.path.basename(f)] = piede
    piedi[f] = piede
with open(os.path.join(rr.LIV, 'pezzi', 'pianure', 'albero_alto_gigante.json')) as fj:
    piedi['pezzi/pianure/albero_alto_gigante.png'] = tuple(json.load(fj)['piede'])
for zona in sorted(glob.glob(os.path.join(rr.LIV, '*_pezzi.json'))):
    with open(zona, encoding='utf-8') as fj:
        dati = json.load(fj)
    cambiati = 0
    for p in dati.get('pezzi', []):
        if p[0] in piedi and (p[3], p[4]) != tuple(piedi[p[0]]):
            p[3], p[4] = int(piedi[p[0]][0]), int(piedi[p[0]][1])
            cambiati += 1
    if cambiati:
        with open(zona, 'w', encoding='utf-8') as fj:
            json.dump(dati, fj, indent=1, ensure_ascii=False)
            fj.write('\n')
    print(os.path.basename(zona), 'piedi aggiornati:', cambiati)
