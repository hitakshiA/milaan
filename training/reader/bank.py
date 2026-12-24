"""NIST SD19 -> one glyph bank with writer AND character for every glyph.
by_write.zip knows the writer, by_field.zip knows the character; the picture files are the same, so they are joined on (checksum, size).
Output: glyphs.npy (N x 2048 packed 128x128 bits), glyphs.npz (writer index, character code)."""
import zipfile, numpy as np, cv2, sys, time, collections
from concurrent.futures import ProcessPoolExecutor
D = '/opt/dlami/nvme/nist/'
def dec(a):
    k, names = a; z = zipfile.ZipFile(D + 'by_write.zip'); o = np.zeros((len(names), 2048), np.uint8)
    for i, n in enumerate(names):
        g = cv2.imdecode(np.frombuffer(z.read(n), np.uint8), 0); o[i] = np.packbits(g < 128)
    return k, o
if __name__ == '__main__':
    t = time.time(); C = collections.defaultdict(set)
    for i in zipfile.ZipFile(D + 'by_field.zip').infolist():
        if i.filename.endswith('.png'): C[i.CRC, i.file_size].add(int(i.filename.split('/')[-2], 16))
    R = [(i.filename, i.filename.split('/')[2], C.get((i.CRC, i.file_size), ())) for i in zipfile.ZipFile(D + 'by_write.zip').infolist() if i.filename.endswith('.png')]
    good = [(f, w, next(iter(c))) for f, w, c in R if len(c) == 1]; print('glyphs', len(R), 'matched to one character', len(good), 'no match', sum(not c for *_, c in R), 'ambiguous', sum(len(c) > 1 for *_, c in R))
    ws = sorted({w for _, w, _ in good}); wi = {w: i for i, w in enumerate(ws)}; good.sort(key=lambda g: (g[1], g[2])); G = np.lib.format.open_memmap(D + 'glyphs.npy', 'w+', np.uint8, (len(good), 2048)); S = 20000
    with ProcessPoolExecutor(7) as ex:
        for k, o in ex.map(dec, [(k, [g[0] for g in good[k:k + S]]) for k in range(0, len(good), S)]): G[k:k + len(o)] = o
    G.flush(); np.savez(D + 'glyphs.npz', w=np.array([wi[w] for _, w, _ in good], np.int32), c=np.array([c for *_, c in good], np.int16), names=np.array(ws)); print('writers', len(ws), 'digits', sum(48 <= c <= 57 for *_, c in good), round(time.time() - t, 1), 's')
