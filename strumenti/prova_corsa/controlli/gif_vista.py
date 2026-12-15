# GIF dai fotogrammi (vista.js con la telecamera su 1040,430: il fotogramma parte da 332,140): un riquadro della scena, ingrandito k volte
import sys, glob
from PIL import Image
cartella, out, box, k, ms = sys.argv[1], sys.argv[2], [int(v) for v in sys.argv[3].split(',')], int(sys.argv[4]), int(sys.argv[5])
x0, y0, x1, y1 = box
fr = []
for f in sorted(glob.glob(cartella + '/f*.png')):
    im = Image.open(f).convert('RGB').crop((x0 - 332, y0 - 140, x1 - 332, y1 - 140))
    fr.append(im.resize(((x1 - x0) * k, (y1 - y0) * k), Image.NEAREST))
pal = [f.quantize(colors=255, method=Image.MEDIANCUT, dither=Image.Dither.NONE) for f in fr]
pal[0].save(out, save_all=True, append_images=pal[1:], duration=ms, loop=0, disposal=1, optimize=False)
print(out, len(fr), fr[0].size)
