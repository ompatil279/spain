"""Cross-date image agreement on withheld targets. Never fit a transformation."""
import json
import numpy as np
from PIL import Image
from geospatial.integrity import ROOT, digest


def match(first, second, x, y, window=13, radius=12):
    """Integer-pixel normalized cross-correlation with an ambiguity check."""
    a = first[y-window:y+window+1, x-window:x+window+1].astype(float)
    pad = window+radius
    b = second[y-pad:y+pad+1, x-pad:x+pad+1].astype(float)
    if b.shape != (2*pad+1,2*pad+1) or a.shape != (2*window+1,2*window+1):
        raise ValueError("target outside search extent")
    a -= a.mean()
    if a.std() < 1:
        raise ValueError("textureless reference")
    patches = np.lib.stride_tricks.sliding_window_view(b,a.shape)
    zero = patches - patches.mean(axis=(2,3),keepdims=True)
    denom = np.sqrt((zero**2).sum(axis=(2,3))*(a**2).sum())
    scores = (zero*a).sum(axis=(2,3))/np.maximum(denom,1e-10)
    i,j = np.unravel_index(scores.argmax(),scores.shape)
    peak = float(scores[i,j])
    scores[max(0,i-2):i+3,max(0,j-2):j+3] = -1
    return int(j-radius),int(i-radius),peak,peak-float(scores.max())


def compare(territorial, local):
    meta = json.loads((ROOT/"inputs/orthophoto.json").read_bytes())
    if digest(territorial) != meta["image_sha256"] or digest(local) != "5ffd2962db9eb9ba4d8014b1d668aa809db92776f63d6da371659647ab93fdf7":
        raise ValueError("unreviewed image")
    a,b = (np.asarray(Image.open(p).convert("L")) for p in (territorial,local))
    if a.shape != b.shape or a.shape != (2560,2560):
        raise ValueError("grid mismatch")
    checks = []
    for target in meta["points"]:
        dx,dy,score,margin = match(a,b,*target["pixel"])
        length = float(np.hypot(dx,dy)*meta["pixel_m"])
        checks.append(dict(id=target["id"], east_m=dx*.25, north_m=-dy*.25,
                           distance_m=round(length,4), correlation=round(score,4),
                           peak_margin=round(margin,4), outlier=length>=1,
                           uncertain=score<.65 or margin<.05 or max(abs(dx),abs(dy))==12))
    return dict(method="2024 local minus 2025 territorial, image patch displacement only",
                control_fit=False, survey_accuracy_m=None, survey_gate="blocked",
                median_m=float(np.median([r["distance_m"] for r in checks])), targets=checks)
