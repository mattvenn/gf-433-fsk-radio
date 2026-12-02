"""Render the tile's layout, top down, for the explainer's floorplan view (docs/img/floorplan.png).

The picture spans exactly the tile's outline (0 … 693.28 × 0 … 325.36 µm), so the page can put block boxes on it in µm.
Only the device and lower routing layers are drawn (COMP, Poly2, Metal1-3: no fill, vias or power stripes), in grey,
so the page's coloured block overlays carry the meaning.
    pip install klayout pillow;  python3 docs/explainer/floorplan.py   (needs the gf180mcuD .lyp under $PDK_ROOT)
"""
import os
import klayout.db as db
import klayout.lay as lay
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GDS = os.path.join(ROOT, 'gds', 'tt_um_mattvenn_gf433_vco.gds')
OUT = os.path.join(ROOT, 'docs', 'img', 'floorplan.png')
LYP = os.path.join(os.environ.get('PDK_ROOT', '/foss/pdks'), 'gf180mcuD/libs.tech/klayout/tech/gf180mcu.lyp')
SHOW = {(22, 0), (30, 0), (34, 0), (36, 0), (42, 0)}
W = 2000

lv = lay.LayoutView()
for k, v in (('background-color', '#000000'), ('grid-visible', 'false'), ('text-visible', 'false')):
    lv.set_config(k, v)
lv.load_layout(GDS, 0)
lv.load_layer_props(LYP)
it = lv.begin_layers()
while not it.at_end():
    lp = it.current()
    if (lp.source_layer, lp.source_datatype) not in SHOW:
        lp.visible = False
        lv.set_layer_properties(it, lp)
    it.next()
lv.max_hier()
bb = lv.active_cellview().cell.dbbox()
H = round(W * bb.height() / bb.width())
tmp = OUT + '.tmp.png'
lv.save_image_with_options(tmp, W, H, 0, 0, 0, bb, False)
im = ImageOps.autocontrast(Image.open(tmp).convert('L'), cutoff=1)
im.save(OUT, optimize=True)
os.remove(tmp)
print('wrote', OUT, W, 'x', H, 'for', bb)
