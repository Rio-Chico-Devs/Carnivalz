#!/bin/sh
# Il ricalco dell'immagine 138 di Bru (nove arbusti e l'albero col tronco a serpente: "ricalcali alla perfezione e
# cambia i colori per matchare il livello"), in fila: i pezzi, la griglia vera di ogni pezzo (celle di 2-4 px), la
# tavolozza vera, i colori del livello (CHIOMA, TRONCO, FIORE_LIANA di piante.py), i bordi tagliati dall'immagine,
# e i pezzi messi nelle zone (art/livelli/pezzi/piante138/).
# uso: ricalca.sh immagine_138 cartella_di_lavoro   (serve un Python con numpy e Pillow: PYTHON=...)
set -e
PY=${PYTHON:-python3}
QUI=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$QUI/../../.." && pwd)
IMG="$1"; W="$2"
mkdir -p "$W/v2" "$W/v3" "$W/v4" "$W/v5"
"$PY" -I "$QUI/pezzi.py" "$IMG" "$W/pezzi.json"
"$PY" -I "$QUI/pezzi2.py" "$IMG" "$W/pezzi.json" "$W/etichette.npy"
"$PY" -I "$QUI/ricalca.py" "$IMG" "$W/pezzi.json" "$W/v2" "$W/etichette.npy"
"$PY" -I "$QUI/pulisci.py" "$W/v2" "$W/v3" 28
"$PY" -I "$QUI/ricolora.py" "$W/v3" "$W/v4" "$REPO"
"$PY" -I "$QUI/completa.py" "$W/v3" "$W/v4" "$W/v5"
"$PY" -I "$QUI/metti.py" "$W/v5" "$REPO"
