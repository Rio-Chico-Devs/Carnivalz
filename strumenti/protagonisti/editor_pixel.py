"""L'editor di pixel per Bru (Bru: "mi dai uno strumento per metterci mano io ai pixel? con i colori della palette?",
poi "puoi farmi editare tutti i frame?", poi "nel pannello delle grafiche pixel devo poter editare anche gli altri
oggetti che attualmente abbiamo a disposizione", poi "mettimi anche le scene da poter editare"): tutti i fogli di Lei
che la demo usa, tutti i pezzi delle zone (piante, sassi, cristalli, creature, sassi volanti, fiale, i fiori del prato,
Veronica e Yhvina), ognuno con i suoi fotogrammi e i suoi colori, e le mappe delle zone (le scene).
Restano fuori gli effetti fatti dal codice (le luci e le onde del lago, la cascata, le ninfee che si cullano).
La pagina salva ogni fotogramma ritoccato nel db dell'artifact:
  - il rialzo, come prima: fotogrammi/01..25 (w, h, px = una lettera della tavolozza di Lei per pixel, '.' vuoto, ms);
  - tutto il resto: oggetti/<id>-fNN (w, h, px, ms, pal = [[carattere, r, g, b, a], ...], ogg, f);
  - le scene a tessere di 64x64, solo quelle ritoccate: scene/<zona>-<tx>-<ty> (zona, tx, ty, w, h, px, pal). La mappa
    e' quella che la pagina mostra (nelle zone con la vita della palude <zona>_fondo.png, senza le piante sull'acqua:
    il ritocco va anche in <zona>.png dove le due mappe sono uguali, cosi' vita_palude.py lo tiene).
uso: editor_pixel.py OUT.html                   la pagina
     editor_pixel.py --importa DOCS.jsonl ...   i documenti salvati (db_list con as_file, una riga JSON per documento,
                                                una collezione per file) nei png: i fotogrammi nei fogli, le durate di
                                                Lei in corsa.json, pose/<id> nelle pose chiave del rialzo; eliminati/<id>
                                                (Bru: "metti la possibilita' di scegliere di eliminare elementi da pixel
                                                editor, cosi li togliamo dal gioco"): via il file e i pezzi e gli animati
                                                delle zone che lo usano, scritto in eliminati.json (PROVA=1: dice solo
                                                cosa farebbe)
Dopo un'importazione del rialzo non rilanciare rialzo_davanti.py (rifarebbe il foglio dalle pose chiave), ne'
salto_davanti.py dopo quella del salto; sassi_volanti.py e lago_albero.py rifanno i loro fogli."""
import colorsys
import json
import os
import re
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(QUI, '..', '..'))
LEI = os.path.join(QUI, 'lei_chibi')
LIV = os.path.join(REPO, 'art', 'livelli')
CORSA = os.path.join(LEI, 'corsa.json')
TAVOLOZZE = os.path.join(QUI, 'tavolozze.json')       # i colori cambiati nell'editor: ambito -> originale -> colore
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
        'palude_ingresso', 'palude_rane', 'palude_tartaruga', 'valle', 'arena', 'base_corridoio', 'base_proiezione',
        'base_combattimento', 'base_infermeria', 'base_degenza', 'base_corridoi', 'base_hall', 'base_sotto',
        'base_ala_destra', 'base_svolta', 'base_porta_rossa', 'base_ala_sinistra', 'base_stanza', 'casa_arrivo',
        'casa_atrio', 'casa_corridoio', 'casa_porta', 'casa_angolo', 'casa_macerie', 'casa_biblioteca',
        'casa_scalone', 'casa_ballatoio', 'casa_corridoio_alto',
        'casa_salotto', 'casa_sala_pranzo', 'casa_cucina', 'casa_piano_sopra', 'casa_corridoio_sx', 'casa_peluche',
        'casa_corridoio_dx', 'casa_camera', 'casa_bagno_genitori', 'casa_ripostiglio', 'casa_soffitta',
        'casa_bagno', 'base_armeria', 'base_laboratorio', 'base_comando', 'base_alloggi', 'base_mensa',
        'base_magazzino',
        'cunicoli_varco', 'cunicoli_corridoio', 'cunicoli_fossa', 'cunicoli_raccolto', 'cunicoli_lamento',
        'cunicoli_ponte', 'cunicoli_bivio', 'cunicoli_sinistra', 'cunicoli_destra', 'cunicoli_piazza',
        'cunicoli_cargo', 'cunicoli_cripta', 'cunicoli_altare', 'cunicoli_trono', 'meridia_varco',
        'meridia_periferia', 'meridia_ingresso', 'meridia_complessi', 'meridia_struttura', 'meridia_garage_1',
        'meridia_garage_2', 'meridia_garage_3', 'meridia_garage_4', 'meridia_parco', 'meridia_strada',
        'meridia_supermercato', 'meridia_officina', 'meridia_edicola', 'meridia_vicolo', 'meridia_quartieri',
        'meridia_viale', 'meridia_piazza', 'meridia_jazz',
        'squarcio_varco', 'squarcio_corridoi_stretti', 'squarcio_sala_vetrata', 'squarcio_corridoio_tubi', 'squarcio_corridoi_infiniti',
        'squarcio_sorveglianza', 'squarcio_deposito', 'squarcio_valvole', 'squarcio_sala_schede', 'squarcio_centro_controllo',
        'squarcio_nastro', 'squarcio_cuore', 'squarcio_discarica', 'squarcio_padiglione',
        'vuoto_inizio', 'vuoto_dune', 'vuoto_arroyo', 'vuoto_riva', 'vuoto_lanterne', 'vuoto_radura',
        'vuoto_patio', 'vuoto_toril', 'vuoto_specchi', 'vuoto_carovana', 'vuoto_giostra', 'vuoto_baraccone',
        'vuoto_proscenio', 'vuoto_palco', 'vuoto_callejon', 'vuoto_travi', 'vuoto_ruedo']
TESSERA = 64                                           # le scene si salvano a tessere
EFFETTI = ('lago_luci', 'cascata', 'ninfee_bru')       # fatti dal codice: restano fuori
GRUPPI = ['Lei', 'Personaggi', 'Creature', 'Sassi volanti', 'Piante', 'Fiori del prato', 'Sassi e rocce', 'Caverna',
          'Oggetti', 'La grande casa', 'Scene']
NOMI = {'albero_alto_138': 'Albero alto', 'albero_alto_138_specchio': 'Albero alto, specchiato',
        'yhvina_giu': 'Yhvina cammina in giu\' (di fronte)', 'yhvina_su': 'Yhvina cammina in su (di spalle)',
        'yhvina_giu_ferma': 'Yhvina ferma di fronte (la vecchia, non usata)', 'yhvina_su_ferma': 'Yhvina ferma di spalle (la vecchia, non usata)',
        'yhvina_attesa_fotogrammi': 'Yhvina fluttua di fronte (la levitazione)', 'yhvina_lato': 'Yhvina cammina di lato (la vecchia, non usata)',
        'yhvina_cammina_destra': 'Yhvina cammina verso destra (la vecchia, non usata)',
        'yhvina_cammina_sinistra': 'Yhvina cammina verso sinistra (la vecchia, non usata)',
        'yhvina_vola_destra': 'Yhvina si muove verso destra', 'yhvina_vola_sinistra': 'Yhvina si muove verso sinistra',
        'yhvina_vola_giu': "Yhvina si muove in giu'", 'yhvina_vola_su': 'Yhvina si muove in su',
        'yhvina_ferma_davanti': 'Yhvina ferma di fronte (idle)', 'yhvina_ferma_dietro': 'Yhvina ferma di spalle (idle)',
        'yhvina_ferma_destra': 'Yhvina ferma verso destra (idle)', 'yhvina_ferma_sinistra': 'Yhvina ferma verso sinistra (idle)',
        'yhvina_levita_dietro': 'Yhvina fluttua di spalle (la levitazione)', 'yhvina_posa': 'Yhvina in posa (quando resta ferma; l\'aura la aggiunge il gioco)',
        'capsula_crio': 'Capsula criogenica', 'capsula_medica': 'Capsula medica (anche quelle a specchio)',
        'capsula_vuota': 'Capsula medica senza monitor', 'carrello_teli': 'Carrello coi teli',
        'carrello_teli_degenza': 'Carrello coi teli (degenza)', 'carrello_flaconi': 'Carrello coi flaconi',
        'cestino_degenza': 'Cestino (degenza)', 'flebo': 'Asta della flebo', 'lampada_muro': 'Lampada da muro',
        'monitor_cavi': 'Monitor coi cavi', 'pannello_tubi': 'Pannello coi tubi', 'porta': 'Porta della base',
        'albero_alto_grande_138': 'Albero alto grande', 'goblin': 'Goblin (nella caverna)',
        'goblin_fotogrammi': 'Goblin che mangia', 'preda_fotogrammi': 'La preda del goblin',
        'slime_fotogrammi': 'Slime', 'coniglio_1_fotogrammi': 'Coniglio 1', 'coniglio_2_fotogrammi': 'Coniglio 2',
        'volante_uno_fotogrammi': 'Sasso volante', 'volante_tozzo_fotogrammi': 'Sasso volante tozzo',
        'volante_lungo_fotogrammi': 'Sasso volante lungo', 'meteora_bru': 'Meteora',
        'masso_muschio_1': 'Masso col muschio 1', 'masso_muschio_3': 'Masso col muschio 3',
        'masso_muschio_8': 'Masso col muschio 8', 'masso_muschio_9': 'Masso col muschio 9',
        'arco_corridoio': "L'arco del corridoio (Edge III headquarters)", 'buco_tartaruga': 'Il buco della tartaruga'}
ALFA = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
ALFA_SCENA = ALFA + ''.join(chr(c) for c in range(0xC0, 0x180))      # le scene hanno fino a 254 colori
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


def registro():
    return json.load(open(TAVOLOZZE)) if os.path.exists(TAVOLOZZE) else {}


def ambito(o):
    """dove vale un cambio di colore: tutti i fogli di Lei; un oggetto con la sua copia specchiata; una scena"""
    return 'lei' if o['lei'] else re.sub(r'_specchio$', '', o['id'])


def cambi_di(reg, am):
    return {tuple(v['originale']): tuple(v['colore']) for v in reg.get(am, {}).values()}


def tavolozza(usati, lei, scena=False, cambi=None):
    """[carattere, [r, g, b, a], nome, gruppo (, originale)]: per Lei la sua (lettere, materiali) piu' i colori in piu'
    del foglio; per gli altri i colori del foglio, per famiglia, dal piu' scuro al piu' chiaro. Un colore cambiato
    nell'editor (cambi: originale -> colore) ha in fondo il suo originale"""
    lum = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    cambi = cambi or {}
    dietro = {c: o for o, c in cambi.items() if o != c}
    if lei:
        base = {l: tuple(cambi.get(rgb, rgb)) for l, rgb, _, _ in PAL}
        pal = [[l, list(base[l]) + [255], nm, g] + ([list(rgb) + [255]] if base[l] != rgb else []) for l, rgb, nm, g in PAL]
        sue = set(base.values())
        altri = sorted((c for c in usati if c[3] != 255 or c[:3] not in sue), key=lambda c: (c[3] < 255, lum(c)))
        liberi = [ch for ch in ALFA if ch not in RGB]
    else:
        pal, altri = [], sorted(usati, key=lambda c: (FAMIGLIE.index(famiglia(*c)), lum(c), c))
        liberi = list(ALFA_SCENA if scena or len(altri) > len(ALFA) else ALFA)
    assert len(altri) <= len(liberi), len(altri)
    for ch, c in zip(liberi, altri):
        nome = '#%02x%02x%02x' % c[:3] + (' al %d%%' % round(c[3] / 2.55) if c[3] < 255 else '')
        pal.append([ch, list(c), nome, 'Altri colori' if lei else famiglia(*c)] +
                   ([list(dietro[c[:3]]) + [c[3]]] if c[:3] in dietro else []))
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
    if '/casa/' in f: return 'La grande casa'
    if '/personaggi/' in f: return 'Personaggi'
    if '/base/' in f: return 'Oggetti'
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
    usi, animati, fermi, chiavi = {}, {}, set(), set()
    for z in ZONE:
        m = json.load(open(os.path.join(LIV, z + '.json')))
        an = m.get('animati', {})
        for p in json.load(open(os.path.join(LIV, m['pezzi'])))['pezzi']:
            if any(e in p[0] for e in EFFETTI): continue
            if p[0].startswith('pezzi/base/') and p[0].endswith('_specchio.png'): continue   # segue il suo pezzo
            if p[0].startswith('pezzi/base/') and p[0].count('/') > 2: continue   # ritagliati dalla mappa (hall.py)
            if p[0].startswith(('pezzi/casa/cucina/', 'pezzi/casa/scale/')): continue   # anche questi (casa_cucina.py, casa_scale.py)
            if p[0] in an:
                chiavi.add(p[0])                       # il pezzo fermo che la pagina sostituisce coi fotogrammi
                animati[an[p[0]]['file']] = an[p[0]]
                usi.setdefault(an[p[0]]['file'], []).append(m['nome'])
            else:
                fermi.add(p[0]); usi.setdefault(p[0], []).append(m['nome'])
    # gli oggetti della base da riusare che nessuna stanza ha ancora (gli elementi separati da Bru)
    liberi = sorted(set('pezzi/base/' + n for n in os.listdir(os.path.join(LIV, 'pezzi', 'base'))
                        if n.endswith('.png') and not n.endswith('_specchio.png')) - fermi - set(animati))
    for f in liberi:
        usi[f] = ['da riusare: ancora in nessuna stanza']
    # gli elementi della grande casa (casa.py, dal foglio di Bru) che il giardino dell'arrivo non usa ancora
    casa = sorted(set('pezzi/casa/' + n for n in os.listdir(os.path.join(LIV, 'pezzi', 'casa')) if n.endswith('.png'))
                  - fermi - set(animati))
    # e quelli dell'interno (casa_interni.py, dai fogli 53-55): i pezzi, le tessere delle pareti, le lastre e le caselle
    # (le copie specchiate no: si rifanno dai pezzi)
    casa += sorted(set('pezzi/casa/interni/' + n for n in os.listdir(os.path.join(LIV, 'pezzi', 'casa', 'interni'))
                       if n.endswith('.png') and not n.endswith('_specchio.png')) - fermi - set(animati))
    for f in casa:
        usi[f] = ['la grande casa: da usare nelle prossime zone']
    liberi += casa
    # i personaggi che non stanno in una stanza (Yhvina in attesa e' nell'infermeria, un pezzo a fotogrammi): la
    # camminata di Yhvina, ora in nessuna stanza (CAMMINATA_YHVINA in costruisci.py), i suoi fogli di 12 fotogrammi
    # 40x74, le pose ferme della camminata e la posa ferma da cui sono fatti
    # Yhvina che va e viene nell'infermeria (PATTUGLIA_YHVINA in costruisci.py): l'attesa (24 fotogrammi 48x91) e la
    # camminata di lato (12 fotogrammi 43x69, il disegno rivolto a destra: verso sinistra la pagina la specchia)
    for f, (fw, ms, uso) in {'pezzi/personaggi/yhvina_attesa_fotogrammi.png': (48, 50, "la vecchia levitazione di "
                                                                              "fronte (non piu' usata)"),
                             'pezzi/personaggi/yhvina_posa.png': (34, 80, "l'infermeria: la posa quando resta ferma "
                                                                  "un po' (ai capi del giro, dopo l'attesa)"),
                             'pezzi/personaggi/yhvina_lato.png': (49, 70, "la vecchia camminata di lato (non piu' "
                                                                  "usata)"),
                             'pezzi/personaggi/yhvina_cammina_destra.png': (48, 70, "la vecchia camminata verso "
                                                                            "destra (non piu' usata)"),
                             'pezzi/personaggi/yhvina_cammina_sinistra.png': (48, 70, "la vecchia camminata verso "
                                                                              "sinistra (non piu' usata)"),
                             'pezzi/personaggi/yhvina_vola_destra.png': (64, 70, "l'infermeria e Yhvina giocata: si "
                                                                         "muove verso destra"),
                             'pezzi/personaggi/yhvina_vola_sinistra.png': (64, 70, "l'infermeria e Yhvina giocata: si "
                                                                           "muove verso sinistra"),
                             'pezzi/personaggi/yhvina_vola_giu.png': (64, 70, "Yhvina giocata: si muove in giu'"),
                             'pezzi/personaggi/yhvina_vola_su.png': (64, 70, "Yhvina giocata: si muove in su"),
                             'pezzi/personaggi/yhvina_ferma_davanti.png': (48, 90, "Yhvina ferma di fronte (anche "
                                                                           "ai capi del giro nell'infermeria)"),
                             'pezzi/personaggi/yhvina_ferma_dietro.png': (48, 90, "Yhvina giocata: ferma di spalle"),
                             'pezzi/personaggi/yhvina_ferma_destra.png': (48, 90, "Yhvina giocata: ferma verso destra"),
                             'pezzi/personaggi/yhvina_ferma_sinistra.png': (48, 90, "Yhvina giocata: ferma verso "
                                                                            "sinistra"),
                             'pezzi/personaggi/yhvina_levita_dietro.png': (48, 50, "Yhvina giocata: ferma di spalle "
                                                                           "da un po', fluttua"),
                             'pezzi/personaggi/veronica_giu.png': (48, 50, "la sala combattimento: Veronica corre verso il basso (12 fotogrammi)"),
                             'pezzi/personaggi/veronica_su.png': (48, 50, "la sala combattimento: Veronica corre verso l'alto (12 fotogrammi)"),
                             'pezzi/personaggi/veronica_destra.png': (48, 50, "la sala combattimento: Veronica corre verso destra (12 fotogrammi)"),
                             'pezzi/personaggi/veronica_sinistra.png': (48, 50, "la sala combattimento: Veronica corre verso sinistra (12 fotogrammi)"),
                             'pezzi/personaggi/veronica_guardia.png': (48, 80, "la sala combattimento: la guardia "
                                                                       "quando resta ferma un po'"),
                             'pezzi/personaggi/veronica_guardia_alta.png': (88, 50, "la sala combattimento: la guardia "
                                                                            "alta (l'altra posa da ferma)"),
                             'pezzi/personaggi/yhvina_attesa_2.png': (48, 50, "l'infermeria: legge seduta sullo "
                                                                      "sgabello (una posa da ferma)"),
                             'pezzi/personaggi/yhvina_attesa_3.png': (48, 50, "l'infermeria: sbadiglia (una posa da "
                                                                      "ferma)")}.items():
        if os.path.exists(os.path.join(LIV, f)) and f not in animati:
            animati[f] = {'file': f, 'n': Image.open(os.path.join(LIV, f)).size[0] // fw, 'ms': ms}
            usi[f] = [uso]
    for n in sorted(os.listdir(os.path.join(LIV, 'pezzi', 'personaggi'))):
        f = 'pezzi/personaggi/' + n
        if not n.endswith('.png') or f in fermi or f in animati or f in chiavi:
            continue
        if n.endswith('_aura.png'):                   # la posa con l'aura: la fa yhvina_lato.py --aura dalla posa
            continue
        w = Image.open(os.path.join(LIV, f)).size[0]
        if f.endswith('yhvina_attesa.png'):
            fermi.add(f)
            usi[f] = ["il primo fotogramma della vecchia levitazione di fronte (non usato)"]
            continue
        if w > 40:
            animati[f] = {'file': f, 'n': w // 40, 'ms': 90}
            usi[f] = ["la camminata (per ora in nessuna stanza: nell'infermeria c'e' Yhvina in attesa)"]
        elif n.endswith('_ferma.png'):
            fermi.add(f)
            usi[f] = ["la camminata, quando si ferma e si gira (per ora in nessuna stanza)"]
        else:
            fermi.add(f)
            usi[f] = ['la posa ferma (yhvina_cammino.py ne prende testa, busto, guanti e gonna per la camminata)']
    for f in sorted(fermi) + sorted(animati) + liberi:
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
    for z in ZONE:                                     # le scene: la mappa che la pagina mostra
        m = json.load(open(os.path.join(LIV, z + '.json')))
        f = m['mappa']
        if m.get('vita'): f = json.load(open(os.path.join(LIV, m['vita'])))['fondo']
        w, h = Image.open(os.path.join(LIV, f)).size
        ogg.append({'id': 'scena-' + z, 'titolo': m['nome'], 'gruppo': 'Scene', 'file': os.path.join(LIV, f),
                    'x0': 0, 'y0': 0, 'fw': w, 'fh': h, 'n': 1, 'ms': None, 'msMod': False, 'msFisso': None,
                    'coll': 'scene', 'lei': False, 'uso': m['nome'], 'unaVolta': False, 'zona': z,
                    'mappa': os.path.join(LIV, m['mappa'])})
    ogg.sort(key=lambda o: GRUPPI.index(o['gruppo']))
    return ogg


def fotogrammi(o):
    a = np.asarray(Image.open(o['file']).convert('RGBA'))
    return [a[o['y0']:o['y0'] + o['fh'], o['x0'] + i * o['fw']:o['x0'] + (i + 1) * o['fw']] for i in range(o['n'])]


def testo(a, chiave):
    h, w = a.shape[:2]
    return ''.join(chiave[tuple(int(v) for v in a[y, x])] if a[y, x, 3] else '.' for y in range(h) for x in range(w))


def scena(o, reg):
    """una scena per la pagina: la mappa in WebP senza perdita, la tavolozza (gli indici partono da 1) e una somma
    di controllo degli indici, che la pagina rifa' per sapere se il browser l'ha letta esatta"""
    import base64, io
    a = np.asarray(Image.open(o['file']).convert('RGB'))
    usati = [tuple(c) + (255,) for c in np.unique(a.reshape(-1, 3), axis=0).tolist()]
    pal = tavolozza(usati, False, scena=True, cambi=cambi_di(reg, ambito(o)))
    assert len(pal) <= 254, (o['id'], len(pal))
    chiave = np.zeros(1 << 24, np.uint8)
    for i, p in enumerate(pal): chiave[(p[1][0] << 16) | (p[1][1] << 8) | p[1][2]] = i + 1
    idx = chiave[(a[..., 0].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 2]].ravel()
    assert idx.min() > 0
    somma = int((idx.astype(np.int64) * (np.arange(idx.size) % 251 + 1)).sum() % 2147483647)
    buf = io.BytesIO()
    Image.fromarray(a).save(buf, 'WEBP', lossless=True, quality=100, method=6)
    assert (np.asarray(Image.open(io.BytesIO(buf.getvalue())).convert('RGB')) == a).all()
    d = {k: o[k] for k in ('id', 'titolo', 'gruppo', 'fw', 'fh', 'n', 'ms', 'msMod', 'msFisso', 'coll', 'lei', 'uso',
                           'unaVolta', 'zona')}
    d.update(scena=True, pal=pal, somma=somma, img='data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode())
    return d


def pagina(out):
    dati = {'gruppi': GRUPPI, 'oggetti': [], 'tessera': TESSERA}
    reg = registro()
    for o in catalogo():
        if o['coll'] == 'scene':
            dati['oggetti'].append(scena(o, reg)); continue
        fot = fotogrammi(o)
        pal = tavolozza(colori(np.concatenate(fot, axis=1)), o['lei'], cambi=cambi_di(reg, ambito(o)))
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
    scene = {o['zona']: o for o in cat.values() if o['coll'] == 'scene'}
    mappe, toccate = {}, {}
    lei_pal = {l: tuple(rgb) + (255,) for l, rgb, _, _ in PAL}
    corsa = json.load(open(CORSA))
    fogli, cambiati, durate, colori_doc, eliminare = {}, {}, False, [], []
    for src in files:
        for riga in open(src):
            if not riga.strip(): continue
            d = json.loads(riga)
            i, v = d['id'].split('/')[-1], d['data']
            if 'originale' in v:                            # tavolozze/<ambito>-<originale>: un colore cambiato
                colori_doc.append(v); continue
            if v.get('eliminato'):                          # eliminati/<id>: Bru lo toglie dal gioco
                eliminare.append(v.get('ogg')); continue
            w, h = int(v['w']), int(v['h'])
            if 'zona' in v:                                 # una tessera di una scena
                o = scene[v['zona']]
                x0, y0 = int(v['tx']) * TESSERA, int(v['ty']) * TESSERA
                assert 0 < w <= TESSERA and 0 < h <= TESSERA and x0 + w <= o['fw'] and y0 + h <= o['fh'], i
                pal = {p[0]: tuple(int(t) for t in p[1:5]) for p in v['pal']}
                t = immagine(v['px'], w, h, pal)
                assert (t[..., 3] == 255).all(), i
                for f in dict.fromkeys((o['file'], o['mappa'])):
                    if f not in mappe: mappe[f] = np.asarray(Image.open(f).convert('RGB')).copy()
                ra = mappe[o['file']][y0:y0 + h, x0:x0 + w]
                if o['mappa'] != o['file']:                 # la vita della palude: anche nella mappa dove e' uguale
                    rb = mappe[o['mappa']][y0:y0 + h, x0:x0 + w]
                    uguale = (ra == rb).all(-1)
                    rb[uguale] = t[..., :3][uguale]
                ra[:] = t[..., :3]
                toccate.setdefault(o['titolo'], []).append((int(v['tx']), int(v['ty'])))
                continue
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
    for f, a in mappe.items(): Image.fromarray(a).save(f)
    for t, ts in toccate.items(): print('scena', t, 'tessere', len(ts))
    if durate:
        json.dump(corsa, open(CORSA, 'w'), ensure_ascii=False, indent=2)
        open(CORSA, 'a').write('\n')
    for t, ks in cambiati.items(): print(t, 'fotogrammi', sorted(ks))
    ricolora(cat, colori_doc)
    specchi_base()
    elimina(cat, eliminare)


ELIMINATI = os.path.join(QUI, 'eliminati.json')
CODICE = [os.path.join(REPO, 'strumenti', 'prova_corsa', 'costruisci.py'),
          os.path.join(REPO, 'strumenti', 'prova_corsa', 'modello.html')]


def elimina(cat, ids):
    """gli oggetti che Bru ha eliminato nell'editor (eliminati/<id>): via il file (e la sua copia _specchio, e il json
    accanto se c'e'), e dalle zone i pezzi e gli animati che lo usano; se il codice lo usa ancora (costruisci.py,
    modello.html: un personaggio, una posa) lo lascia e lo dice, va tolto a mano. eliminati.json tiene tutti quelli
    tolti, e a ogni importazione li toglie di nuovo dalle zone (un generatore rilanciato li rimetterebbe)"""
    prova = bool(os.environ.get('PROVA'))
    reg = json.load(open(ELIMINATI)) if os.path.exists(ELIMINATI) else {
        '_nota': 'Scritto da strumenti/protagonisti/editor_pixel.py --importa: gli oggetti che Bru ha eliminato '
                 "nell'editor (eliminati/<id>), tolti dal gioco.", 'eliminati': []}
    codice = ''.join(open(f).read() for f in CODICE)
    nuovi = []
    for oid in dict.fromkeys(i for i in ids if isinstance(i, str)):
        o = cat.get(oid)
        if o is None:
            if not any(e['ogg'] == oid for e in reg['eliminati']):
                print('eliminato: non lo trovo nel catalogo', oid)
            continue
        f = o['file']
        w, h = Image.open(f).size
        if o['lei'] or o['coll'] in ('scene', 'fotogrammi') or o['x0'] or o['y0'] or (o['fw'] * o['n'], o['fh']) != (w, h):
            print('eliminato: non si toglie da qui (Lei, una scena o un pezzo di un foglio con altro)', oid)
            continue
        rel = os.path.relpath(f, LIV).replace(os.sep, '/')
        base = os.path.basename(rel)[:-4]
        if re.search(r"[\'\"/]" + re.escape(base) + r"(\.png|\.json)?[\'\"]", codice):
            print('eliminato: lo usa ancora il codice, lo lascio (va tolto a mano):', oid, rel)
            continue
        files = [rel] + [r for r in (rel[:-4] + '_specchio.png', rel[:-4] + '.json') if os.path.exists(os.path.join(LIV, r))]
        nuovi.append({'ogg': oid, 'titolo': o['titolo'], 'file': files})
    tutti = [x for e in reg['eliminati'] + nuovi for x in e['file']]
    if not tutti:
        return
    # dalle zone: i pezzi e gli animati coi file tolti
    for jf in sorted(os.listdir(LIV)):
        if not jf.endswith('.json'):
            continue
        p = os.path.join(LIV, jf)
        try:
            m = json.load(open(p))
        except ValueError:
            continue
        cambiato = False
        if jf.endswith('_pezzi.json') and isinstance(m.get('pezzi'), list):
            resto = [q for q in m['pezzi'] if q[0] not in tutti]
            if len(resto) != len(m['pezzi']):
                print('eliminato:', jf, 'pezzi tolti', len(m['pezzi']) - len(resto)); m['pezzi'] = resto; cambiato = True
        an = m.get('animati')
        if isinstance(an, dict) and any(k in tutti for k in an):
            print('eliminato:', jf, 'animati tolti', [k for k in an if k in tutti])
            m['animati'] = {k: v for k, v in an.items() if k not in tutti}; cambiato = True
        if cambiato and not prova:
            json.dump(m, open(p, 'w'), indent=1, ensure_ascii=False)
    for r in tutti:
        q = os.path.join(LIV, r)
        if os.path.exists(q):
            print('eliminato: via', r)
            if not prova:
                os.remove(q)
    if nuovi and not prova:
        reg['eliminati'] += [dict(e, quando=__import__('time').strftime('%Y-%m-%d')) for e in nuovi]
        json.dump(reg, open(ELIMINATI, 'w'), indent=1, ensure_ascii=False)


def specchi_base():
    """i pezzi della base a specchio (la capsula medica della colonna a destra) sono il loro pezzo ribaltato: seguono
    i ritocchi e i colori cambiati"""
    cart = os.path.join(LIV, 'pezzi', 'base')
    for n in sorted(os.listdir(cart)):
        base = os.path.join(cart, n[:-len('_specchio.png')] + '.png')
        if n.endswith('_specchio.png') and os.path.exists(base):
            a = np.asarray(Image.open(base).convert('RGBA'))
            Image.fromarray(np.ascontiguousarray(a[:, ::-1])).save(os.path.join(cart, n))


def tingi(a, mappa):
    """i colori di mappa (rgb -> rgb) tutti insieme, l'alfa resta; quanti pixel"""
    rgb, vivi = a[..., :3], (a[..., 3] > 0 if a.shape[2] == 4 else np.ones(a.shape[:2], bool))
    dove = [(vivi & (rgb == s).all(-1), t) for s, t in mappa.items()]
    for m, t in dove: rgb[m] = t
    return int(sum(m.sum() for m, _ in dove))


def ricolora(cat, docs):
    """i colori cambiati nell'editor, nei file del loro ambito; il registro (TAVOLOZZE) tiene originale e colore di
    ognuno e si riapplica a ogni import (anche dopo un generatore che ha rimesso il colore di partenza)"""
    reg = registro()
    prima = {am: {k: tuple(v['colore']) for k, v in voci.items()} for am, voci in reg.items()}
    for v in docs:
        o3, c3 = tuple(int(t) for t in v['originale']), tuple(int(t) for t in v['colore'])
        assert len(o3) == len(c3) == 3 and all(0 <= t <= 255 for t in o3 + c3), v
        reg.setdefault(v['ambito'], {})['%02x%02x%02x' % o3] = {'originale': list(o3), 'colore': list(c3)}
    ogg = {}
    for o in cat.values(): ogg.setdefault(ambito(o), []).append(o)
    for am, voci in sorted(reg.items()):
        mappa = {}
        for k, v in voci.items():
            o3, c3 = tuple(v['originale']), tuple(v['colore'])
            altri = {tuple(w['colore']) for kk, w in voci.items() if kk != k}
            for src in (o3, prima.get(am, {}).get(k, o3)):     # il colore di partenza e quello messo l'altra volta
                if src != c3 and src not in altri: mappa[src] = c3
        if not mappa: continue
        if am == 'lei':
            dove = [(os.path.join(LEI, f), None) for f in sorted(os.listdir(LEI)) if f.endswith('.png')]
        else:
            assert am in ogg, am
            dove = []
            for o in ogg[am]:
                if o['coll'] == 'scene': dove += [(f, None) for f in dict.fromkeys((o['file'], o['mappa']))]
                else: dove.append((o['file'], (o['x0'], o['y0'], o['x0'] + o['n'] * o['fw'], o['y0'] + o['fh'])))
        n = 0
        for f, box in dict.fromkeys(dove):
            im = Image.open(f)
            a = np.asarray(im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')).copy()
            x0, y0, x1, y1 = box or (0, 0, a.shape[1], a.shape[0])
            k = tingi(a[y0:y1, x0:x1], mappa)
            if k: Image.fromarray(a).save(f); n += k
        print('colori', am, ', '.join('#%02x%02x%02x -> #%02x%02x%02x' % (s + t) for s, t in mappa.items()), 'pixel', n)
    reg = {am: {k: v for k, v in sorted(voci.items()) if v['originale'] != v['colore']} for am, voci in sorted(reg.items())}
    reg = {am: voci for am, voci in reg.items() if voci}
    if reg:                                                 # un ambito per riga
        open(TAVOLOZZE, 'w').write('{\n' + ',\n'.join(json.dumps(am) + ': ' + json.dumps(voci) for am, voci in reg.items()) + '\n}\n')
    elif os.path.exists(TAVOLOZZE): os.remove(TAVOLOZZE)


if __name__ == '__main__':
    if sys.argv[1] == '--importa': importa(sys.argv[2:])
    else: pagina(sys.argv[1])
