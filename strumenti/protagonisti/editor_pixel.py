"""L'editor di pixel per Bru (Bru: "mi dai uno strumento per metterci mano io ai pixel? con i colori della palette?",
poi "puoi farmi editare tutti i frame?", poi "nel pannello delle grafiche pixel devo poter editare anche gli altri
oggetti che attualmente abbiamo a disposizione"): tutti i fogli di Lei che la demo usa e tutti i pezzi delle zone (piante,
sassi, cristalli, creature, sassi volanti, fiale, i fiori del prato), ognuno con i suoi fotogrammi e i suoi colori.
Restano fuori gli effetti fatti dal codice (le luci e le onde del lago, la cascata, le ninfee che si cullano).
La pagina salva ogni fotogramma ritoccato nel db dell'artifact:
  - il rialzo, come prima: fotogrammi/01..25 (w, h, px = una lettera della tavolozza di Lei per pixel, '.' vuoto, ms);
  - tutto il resto: oggetti/<id>-fNN (w, h, px, ms, pal = [[carattere, r, g, b, a], ...], ogg, f).
uso: editor_pixel.py OUT.html                   la pagina
     editor_pixel.py --importa DOCS.jsonl ...   i documenti salvati (db_list con as_file, una riga JSON per documento,
                                                una collezione per file) nei png: i fotogrammi nei fogli, le durate di
                                                Lei in corsa.json, pose/<id> nelle pose chiave del rialzo
Dopo un'importazione del rialzo non rilanciare rialzo_davanti.py (rifarebbe il foglio dalle pose chiave), ne'
salto_davanti.py dopo quella del salto; sassi_volanti.py e lago_albero.py rifanno i loro fogli."""
import colorsys
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(QUI, '..', '..'))
LEI = os.path.join(QUI, 'lei_chibi')
LIV = os.path.join(REPO, 'art', 'livelli')
CORSA = os.path.join(LEI, 'corsa.json')
RIALZO = 'davanti_rialzo'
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
# i fogli di Lei che la demo usa: file, nome, larghezza del fotogramma, durate da corsa.json che la demo legge
LEI_FOGLI = [
    (RIALZO, 'Si rialza', 64, True), ('davanti_salto', 'Salto di gioia (livello finito)', 64, True),
    ('davanti_corda', 'Salta la corda', 64, True), ('davanti_dorme', 'Dorme in piedi', 40, True),
    ('davanti_jojo', 'Posa JoJo', 48, True), ('davanti_attesa', 'Attesa di fronte', 40, True),
    ('dietro_attesa', 'Attesa di spalle', 40, True), ('lato_attesa', 'Attesa verso destra', 40, True),
    ('lato_sinistro_attesa', 'Attesa verso sinistra', 40, True), ('davanti_corsa', 'Corsa di fronte', 40, False),
    ('dietro_corsa', 'Corsa di spalle', 40, False), ('lato_corsa', 'Corsa verso destra', 40, False),
    ('lato_sinistro_corsa', 'Corsa verso sinistra', 40, False), ('dietro_ferma', 'Ferma di spalle', 40, False),
]
ZONE = ['comparsa', 'guida', 'pasto', 'ruscello', 'albero', 'caverna', 'masso', 'pozze', 'pianura', 'salita', 'cima',
        'palude_ingresso', 'palude_rane', 'palude_tartaruga']
EFFETTI = ('lago_luci', 'cascata', 'ninfee_bru')       # fatti dal codice: restano fuori
GRUPPI = ['Lei', 'Creature', 'Sassi volanti', 'Piante', 'Fiori del prato', 'Sassi e rocce', 'Caverna', 'Oggetti']
NOMI = {'albero_alto_138': 'Albero alto', 'albero_alto_138_specchio': 'Albero alto, specchiato',
        'albero_alto_grande_138': 'Albero alto grande', 'goblin': 'Goblin (nella caverna)',
        'goblin_fotogrammi': 'Goblin che mangia', 'preda_fotogrammi': 'La preda del goblin',
        'slime_fotogrammi': 'Slime', 'coniglio_1_fotogrammi': 'Coniglio 1', 'coniglio_2_fotogrammi': 'Coniglio 2',
        'volante_uno_fotogrammi': 'Sasso volante', 'volante_tozzo_fotogrammi': 'Sasso volante tozzo',
        'volante_lungo_fotogrammi': 'Sasso volante lungo', 'meteora_bru': 'Meteora',
        'masso_muschio_1': 'Masso col muschio 1', 'masso_muschio_3': 'Masso col muschio 3',
        'masso_muschio_8': 'Masso col muschio 8', 'masso_muschio_9': 'Masso col muschio 9'}
ALFA = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
FAMIGLIE = ['Rossi', 'Arancio e bruni', 'Gialli', 'Verdi', 'Azzurri', 'Blu', 'Viola e lilla', 'Grigi e neri',
            'Trasparenze']


def famiglia(r, g, b, a):
    if a < 255: return 'Trasparenze'
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if s < 0.16 or l < 0.07: return 'Grigi e neri'
    hd = h * 360
    for lim, nome in ((14, 'Rossi'), (46, 'Arancio e bruni'), (70, 'Gialli'), (165, 'Verdi'), (200, 'Azzurri'),
                      (255, 'Blu'), (335, 'Viola e lilla'), (361, 'Rossi')):
        if hd < lim: return nome


def colori(a):
    """i colori RGBA usati (alfa > 0)"""
    v = a[a[..., 3] > 0]
    return [tuple(int(t) for t in c) for c in np.unique(v.reshape(-1, 4), axis=0)]


def tavolozza(usati, lei):
    """[carattere, [r, g, b, a], nome, gruppo]: per Lei la sua (lettere, materiali) piu' i colori in piu' del foglio;
    per gli altri i colori del foglio, per famiglia, dal piu' scuro al piu' chiaro"""
    lum = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    if lei:
        pal = [[l, list(rgb) + [255], nm, g] for l, rgb, nm, g in PAL]
        altri = sorted((c for c in usati if c[3] != 255 or c[:3] not in LETTERA), key=lambda c: (c[3] < 255, lum(c)))
        liberi = [ch for ch in ALFA if ch not in RGB]
    else:
        pal, altri = [], sorted(usati, key=lambda c: (FAMIGLIE.index(famiglia(*c)), lum(c), c))
        liberi = list(ALFA)
    assert len(altri) <= len(liberi), len(altri)
    for ch, c in zip(liberi, altri):
        nome = '#%02x%02x%02x' % c[:3] + (' al %d%%' % round(c[3] / 2.55) if c[3] < 255 else '')
        pal.append([ch, list(c), nome, 'Altri colori' if lei else famiglia(*c)])
    return pal


def titolo(f):
    n = os.path.basename(f)[:-4]
    if n in NOMI: return NOMI[n]
    t = n.replace('_138', '').replace('_scuro', ' scuro').replace('_', ' ')
    t = t[0].upper() + t[1:]
    if '/fusi/' in f: t += ' (ruscello)' if '/ruscello/' in f else ' (strada)'
    if '/pozze/' in f: t += ' (palude)'
    return t


def gruppo(f):
    if '/pasto/goblin' in f or '/pasto/preda' in f or 'slime' in f or 'coniglio' in f: return 'Creature'
    if '/volante/' in f: return 'Sassi volanti'
    if '/piante138/' in f or '/pozze/' in f: return 'Piante'
    if '/caverna/' in f: return 'Caverna'
    if 'fiala' in f: return 'Oggetti'
    return 'Sassi e rocce'


def catalogo():
    """gli oggetti: id, titolo, gruppo, file, x0, y0 del primo fotogramma, fw, fh, n, durate (o None), se si possono
    cambiare, durata uguale per tutti (o None), collezione del db, se e' di Lei, dove si usa"""
    durate = json.load(open(CORSA))['durate_ms']
    ogg = []
    for nome, tit, fw, mod in LEI_FOGLI:
        f = os.path.join(LEI, nome + '.png')
        w, h = Image.open(f).size
        ms = durate.get(nome)
        ogg.append({'id': 'lei-' + nome, 'titolo': tit, 'gruppo': 'Lei', 'file': f, 'x0': 0, 'y0': 0, 'fw': fw, 'fh': h,
                    'n': w // fw, 'ms': ms, 'msMod': bool(mod and ms), 'msFisso': None if ms else 100,
                    'coll': 'fotogrammi' if nome == RIALZO else 'oggetti', 'lei': True, 'uso': 'Lei',
                    'unaVolta': nome in (RIALZO, 'davanti_salto')})
    usi, animati, fermi = {}, {}, set()
    for z in ZONE:
        m = json.load(open(os.path.join(LIV, z + '.json')))
        an = m.get('animati', {})
        for p in json.load(open(os.path.join(LIV, m['pezzi'])))['pezzi']:
            if any(e in p[0] for e in EFFETTI): continue
            if p[0] in an:
                animati[an[p[0]]['file']] = an[p[0]]
                usi.setdefault(an[p[0]]['file'], []).append(m['nome'])
            else:
                fermi.add(p[0]); usi.setdefault(p[0], []).append(m['nome'])
    for f in sorted(fermi) + sorted(animati):
        w, h = Image.open(os.path.join(LIV, f)).size
        a = animati.get(f)
        n = a['n'] if a else 1
        ogg.append({'id': f.replace('pezzi/', '', 1)[:-4].replace('/', '-'), 'titolo': titolo(f), 'gruppo': gruppo(f),
                    'file': os.path.join(LIV, f), 'x0': 0, 'y0': 0, 'fw': w // n, 'fh': h, 'n': n, 'ms': None,
                    'msMod': False, 'msFisso': a['ms'] if a else None, 'coll': 'oggetti', 'lei': False,
                    'uso': ', '.join(dict.fromkeys(usi[f])), 'unaVolta': False})
    fj = json.load(open(os.path.join(LIV, 'terreni', 'fiori.json')))
    for r, sp in enumerate(fj['specie']):
        ogg.append({'id': 'fiori-' + sp, 'titolo': sp[0].upper() + sp[1:] + ' al vento', 'gruppo': 'Fiori del prato',
                    'file': os.path.join(LIV, 'terreni', 'fiori.png'), 'x0': 0, 'y0': r * fj['h'], 'fw': fj['w'],
                    'fh': fj['h'], 'n': len(fj['pieghe']), 'ms': None, 'msMod': False, 'msFisso': 160,
                    'coll': 'oggetti', 'lei': False, 'uso': 'i prati di tutte le zone (le pieghe col vento)',
                    'unaVolta': False})
    ogg.sort(key=lambda o: GRUPPI.index(o['gruppo']))
    return ogg


def fotogrammi(o):
    a = np.asarray(Image.open(o['file']).convert('RGBA'))
    return [a[o['y0']:o['y0'] + o['fh'], o['x0'] + i * o['fw']:o['x0'] + (i + 1) * o['fw']] for i in range(o['n'])]


def testo(a, chiave):
    h, w = a.shape[:2]
    return ''.join(chiave[tuple(int(v) for v in a[y, x])] if a[y, x, 3] else '.' for y in range(h) for x in range(w))


def pagina(out):
    dati = {'gruppi': GRUPPI, 'oggetti': []}
    for o in catalogo():
        fot = fotogrammi(o)
        pal = tavolozza(colori(np.concatenate(fot, axis=1)), o['lei'])
        chiave = {tuple(p[1]): p[0] for p in pal}
        d = {k: o[k] for k in ('id', 'titolo', 'gruppo', 'fw', 'fh', 'n', 'ms', 'msMod', 'msFisso', 'coll', 'lei',
                               'uso', 'unaVolta')}
        d['pal'] = pal
        d['fot'] = [testo(f, chiave) for f in fot]
        if o['coll'] == 'fotogrammi': d['fasi'] = [f for k, f in FASI for _ in range(k)]
        dati['oggetti'].append(d)
    t = open(os.path.join(QUI, 'editor_pixel.html')).read()
    assert t.count('/*DATI*/null') == 1
    open(out, 'w').write(t.replace('/*DATI*/null', json.dumps(dati, ensure_ascii=False, separators=(',', ':'))
                                   .replace('<', '\\u003c')))
    print(len(dati['oggetti']), 'oggetti', os.path.getsize(out) // 1024, 'KB')


def immagine(px, w, h, pal):
    assert len(px) == w * h, (len(px), w, h)
    a = np.zeros((h, w, 4), np.uint8)
    for k, ch in enumerate(px):
        if ch != '.': a[k // w, k % w] = pal[ch]
    return a


def importa(files):
    cat = {o['id']: o for o in catalogo()}
    lei_pal = {l: tuple(rgb) + (255,) for l, rgb, _, _ in PAL}
    corsa = json.load(open(CORSA))
    fogli, cambiati, durate = {}, {}, False
    for src in files:
        for riga in open(src):
            if not riga.strip(): continue
            d = json.loads(riga)
            i, v = d['id'].split('/')[-1], d['data']
            w, h = int(v['w']), int(v['h'])
            if i in POSE:                                   # le pose chiave del rialzo (prima dell'editor di tutto)
                Image.fromarray(immagine(v['px'], w, h, lei_pal)).save(os.path.join(LEI, POSE[i]))
                print('posa', i, w, h)
                continue
            if i.isdigit():                                 # il rialzo: fotogrammi/NN, le lettere di Lei
                o, k, pal = cat['lei-' + RIALZO], int(i) - 1, lei_pal
            else:
                oid, nn = i.rsplit('-f', 1)
                o, k = cat[oid], int(nn) - 1
                pal = {p[0]: tuple(int(t) for t in p[1:5]) for p in v['pal']}
            assert (w, h) == (o['fw'], o['fh']) and 0 <= k < o['n'], i
            if o['file'] not in fogli:
                fogli[o['file']] = np.asarray(Image.open(o['file']).convert('RGBA')).copy()
            x = o['x0'] + k * o['fw']
            fogli[o['file']][o['y0']:o['y0'] + h, x:x + w] = immagine(v['px'], w, h, pal)
            cambiati.setdefault(o['titolo'], []).append(k + 1)
            if o['msMod'] and v.get('ms') and 20 <= int(v['ms']) <= 5000:
                corsa['durate_ms'][os.path.basename(o['file'])[:-4]][k] = int(v['ms']); durate = True
    for f, a in fogli.items(): Image.fromarray(a).save(f)
    if durate:
        json.dump(corsa, open(CORSA, 'w'), ensure_ascii=False, indent=2)
        open(CORSA, 'a').write('\n')
    for t, ks in cambiati.items(): print(t, 'fotogrammi', sorted(ks))


if __name__ == '__main__':
    if sys.argv[1] == '--importa': importa(sys.argv[2:])
    else: pagina(sys.argv[1])
