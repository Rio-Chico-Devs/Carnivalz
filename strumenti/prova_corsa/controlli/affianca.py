# GIF prima | ora dai fotogrammi (vista a zoom 1 da 332,140): un riquadro, ingrandito k volte
import sys, glob
from PIL import Image
a_dir, b_dir, out = sys.argv[1], sys.argv[2], sys.argv[3]
x0, y0, x1, y1 = [int(v) for v in sys.argv[4].split(',')]
k, ms = int(sys.argv[5]), int(sys.argv[6])
fa, fb = sorted(glob.glob(a_dir + '/f*.png')), sorted(glob.glob(b_dir + '/f*.png'))
fr = []
for pa, pb in zip(fa, fb):
    ims = [Image.open(p).convert('RGB').crop((x0 - 332, y0 - 140, x1 - 332, y1 - 140)).resize(((x1 - x0) * k, (y1 - y0) * k), Image.NEAREST) for p in (pa, pb)]
    o = Image.new('RGB', (ims[0].width * 2 + 8, ims[0].height), (255, 255, 255))
    o.paste(ims[0], (0, 0)); o.paste(ims[1], (ims[0].width + 8, 0))
    fr.append(o)
pal = [f.quantize(colors=255, method=Image.MEDIANCUT, dither=Image.Dither.NONE) for f in fr]
pal[0].save(out, save_all=True, append_images=pal[1:], duration=ms, loop=0, disposal=1, optimize=False)
print(out, len(fr), fr[0].size)
