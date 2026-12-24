"""Make a picture bigger without stretching it. Patram cuts a picture into tiles of 378 px that step by 266 px, and one visual token covers 28 px.
A strip is otherwise enlarged only as far as the next tiling, so a 27 px digit gets about one token. fit() enlarges by k and fills up with white to an exact tiling."""
import cv2, numpy as np
STEP, EDGE, MOST = 266, 112, 24
def tiles(h, w): return max(1, -(-(h - EDGE) // STEP)), max(1, -(-(w - EDGE) // STEP))
def fit(im, k=1., most=MOST, fill=None):
    h, w = im.shape[:2]
    while True:
        r, c = tiles(round(h * k), round(w * k))
        if r * c <= most: break
        k *= .97
    if k != 1: im = cv2.resize(im, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    H, W = r * STEP + EDGE, c * STEP + EDGE; h, w = im.shape[:2]; f = (255, 255, 255) if fill is None else tuple(float(x) for x in np.median(im.reshape(-1, im.shape[-1]), 0)); t, l = (H - h) // 2, (W - w) // 2
    return cv2.copyMakeBorder(im, t, H - h - t, l, W - w - l, cv2.BORDER_CONSTANT, value=f), k, r * c
