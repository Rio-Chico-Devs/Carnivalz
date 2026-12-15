# la scena intera ferma: la mappa e i suoi pezzi in ordine di piede (senza Lei, animazioni al primo fotogramma)
# uso: python3 scena.py zona out.png [k]   (k: ingrandimento, a pixel netti)
import json, os, sys
from PIL import Image
LIV = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'art', 'livelli')
zona, out = sys.argv[1], sys.argv[2]
k = int(sys.argv[3]) if len(sys.argv) > 3 else 1
im = Image.open(os.path.join(LIV, zona + '.png')).convert('RGBA')
for f, x, y, px, py in sorted(json.load(open(os.path.join(LIV, zona + '_pezzi.json')))['pezzi'], key=lambda p: p[2]):
    s = Image.open(os.path.join(LIV, f)).convert('RGBA')
    im.paste(s, (int(x - px), int(y - py)), s)
im = im.convert('RGB')
im.resize((im.width * k, im.height * k), Image.NEAREST).save(out)
print(out, im.size)
