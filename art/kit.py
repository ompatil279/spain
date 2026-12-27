"""Deterministic construction in metres. Positive y points into the lot."""
import hashlib
import json
from math import dist, isfinite
from pathlib import Path
from typing import NamedTuple


class Box(NamedTuple):
    group: str
    slot: str
    center: tuple
    size: tuple
    solid: bool


def config():
    return json.loads(Path(__file__).with_name('corner.json').read_bytes())


def variant(source, key):
    return int.from_bytes(hashlib.sha256(f'{source}@{key}'.encode()).digest()[:4], 'big')


def generate(data):
    width = dist(*data['edge'])
    bays = data['bays']
    floors = data['floors']
    top = data['roof']
    if not isfinite(width) or not 1 <= bays <= 60 or not 1 <= floors <= 20 or width/bays < 2.1:
        raise ValueError('invalid bay schedule')
    pitch = width/bays
    cornice = max(data['ground'])+4.1
    storey = (top-cornice)/floors
    if not 2.8 <= storey <= 5:
        raise ValueError('incompatible storeys')
    parts = []

    def add(name, slot, x, y, z, w, depth, h, solid=False):
        if not all(isfinite(q) for q in (x,y,z,w,depth,h)) or min(w,depth,h) <= 0:
            raise ValueError(name)
        if x-w/2 < -.001 or x+w/2 > width+.001:
            raise ValueError('outside frontage '+name)
        parts.append(Box(name, slot, (x,y,z), (w,depth,h), solid))

    def ground(x):
        a, b = data['ground']
        return a+(b-a)*x/width

    for b in range(bays):
        x = (b+.5)*pitch
        floor = ground(x)
        name = f'ground_{b}'
        opening = pitch-.54
        for sign in (-1,1):
            px = x+sign*(pitch/2-.135)
            add(name,'stone',px,.14,(cornice+floor-.22)/2,.27,.52,cornice-floor+.22,True)
            add(name,'basalt',px,-.11,floor+.22,.27,.22,.64,True)
            add(name,'stone',px,-.14,cornice-.83,.27,.2,.19)
        add(name,'stone',x,.1,cornice-.43,opening,.51,.86,True)
        add(name,'wood',x,-.18,cornice-.45,opening,.12,.55)
        add(name,'wood',x,.08,floor+2.46,opening,.16,.1,True)
        for sign in (-1,1):
            add(name,'wood',x+sign*(opening/2-.04),.08,floor+1.22,.08,.16,2.44,True)
        add(name,'glass',x,.1,(floor+2.51+cornice-.86)/2,opening,.035,cornice-.86-floor-2.51)
        if str(b) in data.get('shops', {}):
            add(name,'tile',x,2.54,floor-.045,opening,5.08,.09,True)
            add(name,'plaster',x,5,floor+1.66,opening,.2,3.32,True)
            add(name,'plaster',x,2.5,floor+3.32,opening,5,.12,True)
            for sign in (-1,1):
                add(name,'plaster',x+sign*(opening/2-.05),2.6,floor+1.65,.1,4.9,3.3,True)
            # Side window and a full-height clear doorway on the left.
            pane = opening-1.22
            if pane > .22:
                add(name,'glass',x+.56,.1,floor+1.2,pane,.025,2.4,True)
                add(name,'wood',x-opening/2+1.14,.08,floor+1.2,.075,.14,2.4,True)
            for j in range(4):
                add(name,'wood',x,4.67,floor+.55+j*.42,opening-.24,.44,.05)
            add(name,'wood',x+.4,3.15,floor+.49,opening*.5,.66,.98,True)
            add(name,'light',x,2.65,floor+3.17,.58,.58,.08)
            if b == 4:
                # Book blocks are purely visual and stay behind the counter.
                for shelf in range(4):
                    for book in range(21):
                        code = variant(data['id'], f'book-{shelf}-{book}')
                        h = .19+(code%120)/1000
                        spacing = (opening-.32)/21
                        add(name,('shutter','tile','basalt','stone','wood')[code%5],
                            x+(book-10)*spacing,4.62,floor+.58+shelf*.42+h/2,
                            spacing*.92,.23,h)
            else:
                add(name,'glass',x+.4,2.84,floor+1.19,opening*.48,.02,.41)
                add(name,'stone',x+.4,3.15,floor+1.41,opening*.5,.66,.04)
                for j in range(3):
                    add(name,'stone',x+.15+j*.22,3.05,floor+1.49,.12,.12,.12)
            for sign in (-1,1):
                add(name,'curtain',x+sign*(opening/2-.18),.43,floor+2.83,.18,.12,.62)
        else:
            add(name,'wood',x,.19,floor+1.2,opening,.13,2.4,True)
            for j in (-1,1):
                add(name,'glass',x+j*opening*.235,.105,floor+1.4,opening*.41,.03,1.62)
        for level in range(1, floors+1):
            ref = f'{level}.{b}'
            seed = variant(data['id'], ref)
            overrides = data.get('overrides', {}).get(ref, {})
            balcony = overrides.get('balcony', level < floors and (level <= 2 or b%2 == 0))
            shutter = overrides.get('shutter', 'closed' if seed%6 == 0 else 'open')
            z = cornice+(level-1)*storey
            sill = .1 if balcony else .72
            w = min(1.36,pitch*.47)
            h = storey-.61-sill
            side = (pitch-w)/2
            for sign in (-1,1):
                add(ref,'plaster',x+sign*(pitch-side)/2,.23,z+storey/2,side,.46,storey)
                add(ref,'stone',x+sign*(w+.1)/2,-.045,z+sill+h/2,.1,.16,h)
            add(ref,'plaster',x,.23,z+sill/2,w,.46,sill)
            add(ref,'plaster',x,.23,z+storey-.305,w,.46,.61)
            add(ref,'stone',x,-.08,z+storey-.55,w+.44,.26,.16)
            add(ref,'stone',x,-.095,z+sill-.06,w+.33,.27,.12)
            add(ref,'glass',x,.21,z+sill+h/2,w,.04,h)
            add(ref,'curtain',x,.31,z+sill+h/2,w,.05,h)
            add(ref,'wood',x,.17,z+sill+h/2,.055,.09,h)
            add(ref,'wood',x,.17,z+sill+.73*h,w,.09,.052)
            for sign in (-1,1):
                sx = x+sign*w*(.25 if shutter=='closed' else .75)
                add(ref,'shutter',sx,-.074,z+sill+h/2,w*.47,.074,h)
                for j in range(14):
                    add(ref,'slat',sx,-.119,z+sill+h*(j+.5)/14,w*.41,.03,.037)
            if balcony:
                span = min(pitch-.25, w+.75)
                add(ref,'stone',x,-.41,z+.018,span,.9,.14)
                for j in range(16):
                    px = x+(j/15-.5)*(span-.12)
                    add(ref,'iron',px,-.81,z+.58,.021,.025,1.01)
                for rail in (.18,.95,1.1):
                    add(ref,'iron',x,-.81,z+rail,span-.09,.052,.044)
                    for sign in (-1,1):
                        add(ref,'iron',x+sign*(span/2-.06),-.405,z+rail,.033,.81,.042)
    for level in range(floors+1):
        z = cornice+level*storey
        add('bands','stone',width/2,-.053,z-.08,width,.22,.12)
    for j in range(3):
        add('cornice','stone',width/2,-.06-.06*j,top-.34+j*.13,width,.38+.16*j,.13)
    for x in (.105,width-.105):
        add('drain','iron',x,-.22,(top+ground(x))/2,.088,.088,top-ground(x))
        for j in range(floors+1):
            add('drain','basalt',x,-.22,cornice+j*storey-.22,.14,.14,.055)
    add('terrace','stone',width/2,.13,top+.42,width,.26,.84)
    add('terrace','basalt',width/2,.13,top+.87,width,.36,.08)
    return parts
