"""Check matched camera distances and compare dry and damp outputs."""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def compare(folder, destination):
    views = json.loads((folder/'views.json').read_bytes())
    result = Image.new('RGB',(1296, 772),'#172532')
    draw = ImageDraw.Draw(result)
    font = ImageFont.load_default(22)
    for row,style in enumerate(('dry','damp')):
        for col,d in enumerate((1,10,30)):
            key = style+str(d)
            frame = views[key]
            ref = views['dry'+str(d)]
            if any(frame[k]!=ref[k] for k in ('position','focus','lens_mm')):
                raise ValueError('camera changed')
            if abs(math.dist(frame['position'][:2],frame['focus'][:2])-d) > .001:
                raise ValueError('distance mismatch')
            image = Image.open(folder/(key+'.png')).convert('RGB')
            if style == 'damp':
                baseline = np.asarray(Image.open(folder/f'dry{d}.png').convert('RGB'),dtype=float)
                difference = np.abs(baseline-np.asarray(image)).mean()
                if difference < .1:
                    raise ValueError('unchanged material')
                print(d,'m mean RGB change',round(difference,2))
            x, y = 12+col*430, row*382
            draw.text((x,y+11),f'{style.upper()}    /    {d} m',font=font,fill='#f4e4be')
            result.paste(image.resize((414,311),Image.Resampling.LANCZOS),(x,y+48))
    result.resize((972,579),Image.Resampling.LANCZOS).quantize(96).save(destination)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    compare(args.folder,args.output)
