"""Separate the deterministic test listener mix into three PCM16 review files."""
import argparse
from pathlib import Path
import wave
import numpy as np


def write(path, samples):
    with wave.open(str(path),'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(samples.astype('<i2').tobytes())


def export(source, destination):
    raw = np.fromfile(source,dtype='<i2')
    if raw.size!=24*16000*3:
        raise ValueError('unexpected capture length')
    tracks = raw.reshape(-1,3).astype(np.int32)
    if np.max(np.abs(tracks[:,0]+tracks[:,1]-tracks[:,2]))>1:
        raise ValueError('mix differs from its stems')
    destination.mkdir(exist_ok=True)
    for name,track in zip(('Ambience','Movement','StreetMix'),tracks.T):
        if not 0<np.max(np.abs(track))<32767:
            raise ValueError('silent or clipping stem')
        write(destination/(name+'.wav'),track)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('capture',type=Path)
    cli.add_argument('destination',type=Path)
    a = cli.parse_args()
    export(a.capture,a.destination)
