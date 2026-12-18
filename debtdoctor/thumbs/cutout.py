"""Cut out an enhanced crop (enhance.py output) with rembg birefnet-portrait. Usage: cutout.py PREFIX -> PREFIX_cut.png"""
import sys
from PIL import Image
from rembg import new_session, remove
p = sys.argv[1]
remove(Image.open(p + '_hd.png').convert('RGB'), session=new_session('birefnet-portrait')).save(p + '_cut.png')
print(p + '_cut.png')
