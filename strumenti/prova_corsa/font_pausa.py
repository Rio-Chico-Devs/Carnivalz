# Il carattere del menu di pausa della prova (Bru: "it has to open the classic menu of the game").
# E' il titolo del gioco (art/font/titolo.ttf, Archivo corsivo variabile, licenza OFL in
# art/font/OFL-Archivo.txt) fissato alle misure di data/stile.json "titoli" (wght 820, wdth 86), che usano
# le voci, i cartigli e la parola grande della pausa (Caratteri.titolo()), e ridotto alle lettere che servono.
# Il canvas del browser non sa scegliere gli assi di un carattere variabile: per questo un'istanza fissa.
# Dal 31 dicembre 2026 anche quello dei dialoghi (dialoghi.ttf, Bricolage Grotesque, OFL-BricolageGrotesque.txt, sezione
# "dialoghi") per il riquadro del testo (DIALOGO in modello.html).
# Uso: /usr/bin/python3 strumenti/prova_corsa/font_pausa.py   (serve fonttools, da PyPI)
import json
import os
import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.normpath(os.path.join(QUI, "..", ".."))
FONT = [("titolo.ttf", "titoli", "pausa_titolo.ttf"), ("dialoghi.ttf", "dialoghi", "dialoghi.ttf")]

LETTERE = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
           " .,;:!?'’\"-–—()/%+·"
           "ÀÈÉÌÒÙàèéìòù")


def istanza(da, sezione, a):
    with open(os.path.join(RADICE, "data", "stile.json"), encoding="utf-8") as f:
        assi = json.load(f)[sezione]["assi"]
    font = TTFont(os.path.join(RADICE, "art", "font", da))
    font = instancer.instantiateVariableFont(font, {k: float(v) for k, v in assi.items()})
    opzioni = subset.Options()
    opzioni.layout_features = ["kern"]
    opzioni.name_IDs = ["*"]
    opzioni.notdef_outline = True
    sotto = subset.Subsetter(opzioni)
    sotto.populate(text=LETTERE)
    sotto.subset(font)
    font.save(os.path.join(QUI, a))
    hh, os2 = font["hhea"], font["OS/2"]
    print("salvato", a, os.path.getsize(os.path.join(QUI, a)), "byte, assi", assi,
          "em", font["head"].unitsPerEm, "hhea", hh.ascent, hh.descent,
          "typo", os2.sTypoAscender, os2.sTypoDescender, "usa typo", bool(os2.fsSelection & 128))


def main():
    for f in FONT:                                 # con un nome (dialoghi) solo quello
        if len(sys.argv) < 2 or f[1] in sys.argv[1:]:
            istanza(*f)


if __name__ == "__main__":
    main()
