"""Check the packaged art using a disposable Tk root, without contacting any services."""
from pathlib import Path
import sys
import tempfile
import tkinter as tk
from unittest.mock import patch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ui_brand
import theme
from features.panel import splash
from ui_controls import RoundedButton

art = ui_brand.ART
with Image.open(art / 'sk.ico') as image:
    for n in (16,24,32,48,64,128,256):
        assert image.ico.getimage((n,n)).convert('RGBA').getextrema()[3] == (0,255)
for name in ('header','portrait','roblox','sk-rejoin'):
    with Image.open(art / (name+'.png')) as image:
        assert image.width==image.height and image.convert('RGBA').getextrema()[3]==(0,255)
assert ui_brand.tray_image(art.parent).size == (64,64)
root=tk.Tk()
root.withdraw()
try:
    for scale in (1,1.25,1.5):
        for mode in ('violet','blue','mint','pink','red','orange','black','white'):
            palette=theme.PALETTES[mode]
            for name,size in [('header',30),('roblox',16),('sk-rejoin',72)]:
                photo=ui_brand.icon(root,name,scale*size)
                assert photo.width()==photo.height()==round(scale*size)
            for nav in (True,False):
                button=RoundedButton(root,'Roblox',lambda:None,palette,scale,nav=nav)
                button.sk_symbol='roblox'
                with patch.object(button,'winfo_width',return_value=160),patch.object(button,'winfo_height',return_value=48):
                    button._draw()
                    assert 'image' in [button.type(i) for i in button.find_all()]
                button.destroy()
            with patch.object(root,'winfo_fpixels',return_value=scale*96):
                w=splash(root,palette,'test',False)
                canvas=w.winfo_children()[0]
                assert 'image' in [canvas.type(i) for i in canvas.find_all()]
                w.destroy()
    with tempfile.TemporaryDirectory() as tmp:
        with patch.object(ui_brand,'ART',Path(tmp)):
            assert ui_brand.icon(root,'missing',20) is None
            assert ui_brand.tray_image(Path(tmp)).size==(64,64)
finally:
    root.destroy()
print('PASS icons, status fallback, 8 palettes x 3 scales, action and navigation controls, splash')
