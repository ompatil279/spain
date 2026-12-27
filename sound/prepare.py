"""Downmix a private, generated 23 s ambience master and crossfade its loop."""
from pathlib import Path
import argparse
import subprocess
import numpy as np
from simulation.streetscape import TILES


def prepare(source):
    raw = subprocess.check_output(['ffmpeg','-v','error','-i',str(source),'-ar','16000',
                                   '-ac','1','-f','f32le','-'])
    samples = np.frombuffer(raw,dtype='<f4')
    if len(samples)!=23*16000 or not np.isfinite(samples).all():
        raise ValueError('expected 23 seconds')
    fade = np.linspace(0,np.pi/2,16000)
    join = samples[-16000:]*np.cos(fade)+samples[:16000]*np.sin(fade)
    clip = np.concatenate([samples[16000:-16000],join])
    clip *= .15/max(np.max(np.abs(clip)),.001)
    pcm = np.rint(clip*32767).astype('<i2')
    for i,block in enumerate(np.split(pcm,2)):
        (TILES.parent/f'Square{i}.uxpcm').write_bytes(block.tobytes())


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('source',type=Path)
    prepare(cli.parse_args().source)
