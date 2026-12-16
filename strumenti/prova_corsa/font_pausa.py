# Il carattere del menu di pausa della prova (Bru: "it has to open the classic menu of the game").
# E' il titolo del gioco (art/font/titolo.ttf, Archivo corsivo variabile, licenza OFL in
# art/font/OFL-Archivo.txt) fissato alle misure di data/stile.json "titoli" (wght 820, wdth 86), che usano
# le voci, i cartigli e la parola grande della pausa (Caratteri.titolo()), e ridotto alle lettere che servono.
# Il canvas del browser non sa scegliere gli assi di un carattere variabile: per questo un'istanza fissa.
# Uso: /usr/bin/python3 strumenti/prova_corsa/font_pausa.py   (serve fonttools, da PyPI)
import json
import os

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.normpath(os.path.join(QUI, "..", ".."))
DA = os.path.join(RADICE, "art", "font", "titolo.ttf")
A = os.path.join(QUI, "pausa_titolo.ttf")

LETTERE = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
           " .,;:!?'’\"-–—()/%+·"
           "ÀÈÉÌÒÙàèéìòù")


def main():
    with open(os.path.join(RADICE, "data", "stile.json"), encoding="utf-8") as f:
        assi = json.load(f)["titoli"]["assi"]
    font = TTFont(DA)
    font = instancer.instantiateVariableFont(font, {k: float(v) for k, v in assi.items()})
    opzioni = subset.Options()
    opzioni.layout_features = ["kern"]
    opzioni.name_IDs = ["*"]
    opzioni.notdef_outline = True
    sotto = subset.Subsetter(opzioni)
    sotto.populate(text=LETTERE)
    sotto.subset(font)
    font.save(A)
    hh, os2 = font["hhea"], font["OS/2"]
    print("salvato", os.path.relpath(A, RADICE), os.path.getsize(A), "byte, assi", assi,
          "em", font["head"].unitsPerEm, "hhea", hh.ascent, hh.descent,
          "typo", os2.sTypoAscender, os2.sTypoDescender, "usa typo", bool(os2.fsSelection & 128))


if __name__ == "__main__":
    main()
