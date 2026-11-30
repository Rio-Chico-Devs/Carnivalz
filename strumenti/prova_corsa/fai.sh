#!/bin/sh
# La pagina della prova corsa: le pianure nello standard nuovo (strumenti/livelli/zone_pianure.py), collegate in fila:
# il prato dove appare Lei, la radura della Guida, il pasto del goblin, il ruscello e l'albero; in cima a ogni zona si
# passa alla successiva, in fondo si torna.
# uso: fai.sh cartella_di_lavoro   ->   cartella_di_lavoro/prova_pianure.html
# (serve un Python con numpy e Pillow: PYTHON=/percorso/python3 fai.sh ... se non e' quello di sistema)
set -e
PY=${PYTHON:-python3}
QUI=$(cd "$(dirname "$0")" && pwd)
W="$1"
mkdir -p "$W"
"$PY" "$QUI/costruisci.py" "$QUI/modello.html" "$W/prova_pianure.html" "$W" comparsa guida pasto ruscello albero
