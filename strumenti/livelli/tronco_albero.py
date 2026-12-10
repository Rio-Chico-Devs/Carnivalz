"""Il tronco del grande albero della scena dell'albero non si attraversa (Bru, 165: "il personaggio non dovrebbe
riuscire a trapassare l'albero nella zona indicata in foto, dovrebbe sbatterci se arriva da dietro").

Chiude i passi della scena di adesso (art/livelli/albero_passi.png) sul tronco a S sotto il ramo: la forma e i numeri
sono in lago_albero.py (tronco_grande), che li usa anche quando rifa' i passi da capo (rifai_passi).

  python3 strumenti/livelli/tronco_albero.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lago_albero  # noqa: E402

if __name__ == '__main__':
    lago_albero.chiudi_tronco()
