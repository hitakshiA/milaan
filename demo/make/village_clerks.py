"""Rows of digits of possible clerks for the village file, to choose one by eye. usage: village_clerks.py out.png seed ..."""
import sys; from pathlib import Path; a = sys.argv[:]; sys.argv = ['x', 'draw_none']; src = (Path(__file__).with_name('village.py')).read_text().split("q, draw, _ = world()")[0]; exec(compile(src, str(Path(__file__).with_name('village.py')), 'exec'))
I = np.full((len(a[2:]) * 110, 2300, 3), 255, np.float32)
for i, s in enumerate(a[2:]):
    L = np.zeros(I.shape[:2], np.float32); c = Clerk(int(s), 31, 'Kalam-Regular', BLUE).page(5); words(L, s, 5, i * 110 + 70, 40); x = 120
    for t in ('0 1 2 3 4', '5 6 7 8 9', '55.00', '25.52', '0.55', '72.68', '19.40', '38.96'): b = c.write(L, t, x, i * 110 + 78, 600); x = b[2] + 60
    ink.lay(I, L, BLUE, np.random.default_rng(1), 30)
cv2.imwrite(a[1], I)
