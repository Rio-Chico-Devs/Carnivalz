"""L'editor di pixel per Bru (Bru: "mi dai uno strumento per metterci mano io ai pixel? con i colori della palette?",
poi "puoi farmi editare tutti i frame?"): i 25 fotogrammi del rialzo (lei_chibi/davanti_rialzo.png, 64x76, con le
durate di corsa.json) messi in editor_pixel.html con la tavolozza di Lei divisa per materiale. La pagina salva ogni
fotogramma nel db dell'artifact (fotogrammi/01..25: w, h, px = una lettera della tavolozza per pixel, '.' vuoto, ms).
uso: editor_pixel.py OUT.html                 la pagina
     editor_pixel.py --importa DOCS.jsonl     i documenti salvati (db_list, una riga JSON per documento) nei png:
                                              fotogrammi/NN nel foglio e nelle durate, pose/<id> nelle pose chiave
Dopo un'importazione dei fotogrammi non rilanciare rialzo_davanti.py: rifarebbe il foglio dalle pose chiave."""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
LEI = os.path.join(QUI, 'lei_chibi')
FOGLIO, FW, FH = 'davanti_rialzo', 64, 76
FASI = [(12, 'A terra'), (5, 'Carponi'), (5, 'In ginocchio'), (3, 'In piedi')]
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
POSE = {'a_terra': 'rialzo_a_terra.png', 'carponi': 'rialzo_carponi.png', 'in_ginocchio': 'rialzo_in_ginocchio.png'}
LETTERA = {rgb: l for l, rgb, _, _ in PAL}
RGB = {l: rgb for l, rgb, _, _ in PAL}
CORSA = os.path.join(LEI, 'corsa.json')


def lettere(a):
    h, w = a.shape[:2]
    return ''.join(LETTERA[tuple(int(v) for v in a[y, x, :3])] if a[y, x, 3] else '.' for y in range(h) for x in range(w))


def png(px, w, h):
    assert len(px) == w * h and set(px) <= set(RGB) | {'.'}
    a = np.zeros((h, w, 4), np.uint8)
    for k, ch in enumerate(px):
        if ch != '.': a[k // w, k % w, :3] = RGB[ch]; a[k // w, k % w, 3] = 255
    return a


def pagina(out):
    sheet = np.asarray(Image.open(os.path.join(LEI, FOGLIO + '.png')).convert('RGBA'))
    durate = json.load(open(CORSA))['durate_ms'][FOGLIO]
    n = sheet.shape[1] // FW
    assert sheet.shape[:2] == (FH, n * FW) and len(durate) == n == sum(k for k, _ in FASI)
    fasi = [f for k, f in FASI for _ in range(k)]
    dati = {'pal': [[l, list(rgb), nm, g] for l, rgb, nm, g in PAL], 'w': FW, 'h': FH,
            'fotogrammi': [{'px': lettere(sheet[:, i * FW:(i + 1) * FW]), 'ms': durate[i], 'fase': fasi[i]}
                           for i in range(n)]}
    t = open(os.path.join(QUI, 'editor_pixel.html')).read()
    assert t.count('/*DATI*/null') == 1
    open(out, 'w').write(t.replace('/*DATI*/null', json.dumps(dati, ensure_ascii=False).replace('<', '\\u003c')))


def importa(src):
    f_png = os.path.join(LEI, FOGLIO + '.png')
    sheet = np.asarray(Image.open(f_png).convert('RGBA')).copy()
    corsa = json.load(open(CORSA))
    durate = corsa['durate_ms'][FOGLIO]
    fotogrammi = 0
    for riga in open(src):
        if not riga.strip(): continue
        d = json.loads(riga)
        i, v = d['id'].split('/')[-1], d['data']
        w, h = int(v['w']), int(v['h'])
        if i in POSE:
            Image.fromarray(png(v['px'], w, h)).save(os.path.join(LEI, POSE[i]))
            print('posa', i, w, h)
        elif i.isdigit() and 1 <= int(i) <= len(durate):
            k = int(i) - 1
            assert (w, h) == (FW, FH), i
            sheet[:, k * FW:(k + 1) * FW] = png(v['px'], w, h)
            durate[k] = int(v['ms'])
            fotogrammi += 1
    if fotogrammi:
        Image.fromarray(sheet).save(f_png)
        json.dump(corsa, open(CORSA, 'w'), ensure_ascii=False, indent=2)
        open(CORSA, 'a').write('\n')
        print('fotogrammi', fotogrammi, 'durata', sum(durate), 'ms')


if __name__ == '__main__':
    if sys.argv[1] == '--importa': importa(sys.argv[2])
    else: pagina(sys.argv[1])
