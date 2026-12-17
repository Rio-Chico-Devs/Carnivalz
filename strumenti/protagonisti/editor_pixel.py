"""L'editor di pixel per Bru (Bru: "mi dai uno strumento per metterci mano io ai pixel? con i colori della palette?"):
le tre pose chiave del rialzo (lei_chibi/rialzo_*.png) e Lei in piedi (davanti_ferma, solo per l'anteprima) messe in
editor_pixel.html con la tavolozza di Lei divisa per materiale. La pagina salva ogni posa nel db dell'artifact
(pose/<id>: w, h, px = una lettera della tavolozza per pixel, '.' vuoto).
uso: editor_pixel.py OUT.html                 la pagina
     editor_pixel.py --importa POSE.jsonl     le pose salvate (db_list pose, una riga JSON per documento) nei png"""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
LEI = os.path.join(QUI, 'lei_chibi')
PAL = [('a', (6, 7, 15), 'Nero', 'Guanti e stivali'), ('b', (22, 37, 52), 'Blu notte', 'Guanti e stivali'),
       ('f', (49, 59, 70), 'Grigio scuro', 'Guanti e stivali'), ('i', (69, 79, 85), 'Grigio luce', 'Guanti e stivali'),
       ('j', (87, 66, 125), 'Lilla ombra', 'Capelli e top'), ('n', (114, 91, 145), 'Lilla scuro', 'Capelli e top'),
       ('q', (148, 136, 190), 'Lilla', 'Capelli e top'), ('w', (196, 185, 225), 'Lilla chiaro', 'Capelli e top'),
       ('y', (228, 215, 241), 'Lilla luce', 'Capelli e top'), ('m', (127, 86, 89), 'Pelle bordo', 'Pelle'),
       ('p', (160, 114, 107), 'Pelle ombra', 'Pelle'), ('r', (185, 145, 108), 'Pelle', 'Pelle'),
       ('u', (203, 164, 138), 'Pelle luce', 'Pelle'), ('Q', (150, 70, 80), 'Bocca', 'Guance e bocca'),
       ('R', (205, 120, 118), 'Guance', 'Guance e bocca'), ('c', (74, 26, 52), 'Rosso scuro', 'Fascia'),
       ('e', (98, 34, 62), 'Rosso ombra', 'Fascia'), ('g', (126, 33, 64), 'Rosso', 'Fascia'),
       ('h', (97, 60, 20), 'Oro scuro', 'Anello'), ('l', (130, 85, 80), 'Oro bordo', 'Anello'),
       ('o', (156, 116, 82), 'Oro ombra', 'Anello'), ('s', (202, 153, 78), 'Oro', 'Anello'),
       ('x', (250, 214, 129), 'Oro luce', 'Anello'), ('d', (70, 30, 92), 'Iride scura', 'Occhi'),
       ('k', (124, 58, 128), 'Iride', 'Occhi'), ('v', (196, 166, 177), 'Occhio rosa', 'Occhi'),
       ('z', (251, 217, 213), 'Bianco occhio', 'Occhi'), ('t', (140, 166, 183), 'Goccia', 'Goccia')]
POSE = [('a_terra', 'Posa 1: a terra', 'rialzo_a_terra.png'), ('carponi', 'Posa 2: carponi', 'rialzo_carponi.png'),
        ('in_ginocchio', 'Posa 3: in ginocchio', 'rialzo_in_ginocchio.png')]
LETTERA = {rgb: l for l, rgb, _, _ in PAL}
RGB = {l: rgb for l, rgb, _, _ in PAL}


def lettere(nome):
    a = np.asarray(Image.open(os.path.join(LEI, nome)).convert('RGBA'))
    h, w = a.shape[:2]
    px = ''.join(LETTERA[tuple(int(v) for v in a[y, x, :3])] if a[y, x, 3] else '.' for y in range(h) for x in range(w))
    return {'w': w, 'h': h, 'px': px}


def pagina(out):
    dati = {'pal': [[l, list(rgb), n, g] for l, rgb, n, g in PAL],
            'pose': {i: dict(lettere(f), nome=n) for i, n, f in POSE}, 'ferma': lettere('davanti_ferma.png')}
    t = open(os.path.join(QUI, 'editor_pixel.html')).read()
    assert t.count('/*DATI*/null') == 1
    open(out, 'w').write(t.replace('/*DATI*/null', json.dumps(dati, ensure_ascii=False).replace('<', '\\u003c')))


def importa(src):
    file = {i: f for i, _, f in POSE}
    for riga in open(src):
        if not riga.strip(): continue
        d = json.loads(riga)
        i, v = d['id'].split('/')[-1], d['data']
        if i not in file: continue
        w, h, px = int(v['w']), int(v['h']), v['px']
        assert len(px) == w * h and set(px) <= set(RGB) | {'.'}, i
        a = np.zeros((h, w, 4), np.uint8)
        for k, ch in enumerate(px):
            if ch != '.': a[k // w, k % w, :3] = RGB[ch]; a[k // w, k % w, 3] = 255
        Image.fromarray(a).save(os.path.join(LEI, file[i]))
        print('importata', i, w, h)


if __name__ == '__main__':
    if sys.argv[1] == '--importa': importa(sys.argv[2])
    else: pagina(sys.argv[1])
