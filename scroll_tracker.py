"""
Peta restoran: ukur scroll, bangun panorama satu restoran, dan cari posisi layar di panorama itu.

offset = berapa px (client) tampilan sudah turun dari puncak peta. 0 = paling atas.
map_y  = screen_y + offset  -> posisi station tetap walau layar di-scroll.

Cara kerja:
- Layar dipotong jadi ubin kecil (48x40). Ubin polos dan ubin di area tombol UI dilewati.
- Tiap ubin dicari di gambar lain pada kolom x yang sama (peta hanya scroll vertikal); setiap
  kandidat posisi memberi satu suara. Pelanggan yang bergerak hanya merusak ubinnya sendiri,
  dan lantai berpola berulang memberi suara yang tersebar, jadi pergeseran yang benar menang
  lewat konsensus ubin-ubin yang diam (station, meja, dinding).
- measure_shift(before, after): pergeseran antar dua screenshot.
- build_panorama(frames): tempel frame hasil scroll terkendali (tanpa momentum) jadi satu gambar.
- locate(frame, pano): offset absolut frame di panorama, tanpa perlu tahu riwayat scroll.
"""
import cv2
import numpy as np

# area peta (koordinat client 342x733)
X0, X1 = 14, 330
Y0, Y1 = 72, 650
# tombol UI yang menempel di layar (tidak ikut scroll): (x0, y0, x1, y1)
UI_ZONES = [
    (0, 72, 62, 235),      # toko, timer pelanggan/truk (kiri atas)
    (286, 72, 342, 415),   # event, trofi, hadiah, balapan, event ke-5 (kanan atas)
    (0, 595, 62, 650),     # tombol menu kiri bawah
]
TILE_W, TILE_H = 48, 40
STEP_X, STEP_Y = 32, 28
MIN_STD = 20.0         # ubin terlalu polos -> tidak dipakai
MIN_SCORE = 0.80       # per kandidat
PEAK_DROP = 0.05       # kandidat lain dalam ubin yang skornya >= best - ini ikut voting
MAX_PEAKS = 4
AGREE_PX = 3
MIN_SUPPORT = 6        # minimal jumlah ubin yang setuju
DOMINANCE = 1.5        # pemenang harus >= 1.5x kandidat kedua
PEAK_MARGIN = 0.04     # locate_near: puncak harus setinggi ini di atas posisi lain
STILL_PX = 3           # |dy| <= ini = tidak bergerak (puncak/dasar peta)
SLACK_X = 3            # toleransi geser horizontal


def _gray(img):
    return img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def _in_ui(x, y):
    for zx0, zy0, zx1, zy1 in UI_ZONES:
        if x < zx1 and x + TILE_W > zx0 and y < zy1 and y + TILE_H > zy0:
            return True
    return False


def _tiles(gray):
    for y in range(Y0, Y1 - TILE_H + 1, STEP_Y):
        for x in range(X0, X1 - TILE_W + 1, STEP_X):
            if _in_ui(x, y):
                continue
            t = gray[y:y + TILE_H, x:x + TILE_W]
            if t.std() >= MIN_STD:
                yield x, y, t


def _peaks(res):
    """Kandidat posisi baris (y, skor) dari hasil matchTemplate, dengan non-max suppression."""
    col = res.max(axis=1).copy()
    best = float(col.max()) if col.size else -1.0
    out = []
    while len(out) < MAX_PEAKS and col.size:
        i = int(col.argmax())
        sc = float(col[i])
        if sc < MIN_SCORE or sc < best - PEAK_DROP:
            break
        out.append((i, sc))
        col[max(0, i - 8):i + 9] = -1
    return out


def _consensus(cands):
    """cands: per ubin [(shift, skor)]. Return (shift, support) atau (None, support)."""
    allv = [v for c in cands for v, _ in c]
    if not allv:
        return None, 0
    lo, hi = min(allv), max(allv)
    hist = np.zeros(hi - lo + 1, np.int32)
    for c in cands:
        seen = set()
        for v, _ in c:
            for u in range(v - AGREE_PX, v + AGREE_PX + 1):
                if lo <= u <= hi and u not in seen:
                    seen.add(u)
                    hist[u - lo] += 1
    i = int(hist.argmax())
    best, sup = lo + i, int(hist[i])
    rest = hist.copy()
    rest[max(0, i - 3 * AGREE_PX):i + 3 * AGREE_PX + 1] = 0
    second = int(rest.max()) if rest.size else 0
    if sup < MIN_SUPPORT or sup < DOMINANCE * second:
        return None, sup
    vals = [min((abs(u - best), u) for u, _ in c)[1] for c in cands
            if any(abs(u - best) <= AGREE_PX for u, _ in c)]
    return int(round(float(np.median(vals)))), sup


def _match_all(frame_gray, search_gray, search_y0, search_y1, window=None):
    """Cari ubin frame di search_gray[search_y0:search_y1] (kolom x sama).
    Return (shift, support); shift = y_search - y_frame."""
    cands = []
    for x, y, t in _tiles(frame_gray):
        xa, xb = max(0, x - SLACK_X), min(search_gray.shape[1], x + TILE_W + SLACK_X)
        ya, yb = search_y0, search_y1
        if window:
            ya, yb = max(ya, y + window[0]), min(yb, y + window[1] + TILE_H)
        if yb - ya < TILE_H:
            continue
        res = cv2.matchTemplate(search_gray[ya:yb, xa:xb], t, cv2.TM_CCOEFF_NORMED)
        c = [(ya + py - y, sc) for py, sc in _peaks(res)]
        if c:
            cands.append(c)
    return _consensus(cands)


def measure_shift(before, after, direction=None, max_px=260):
    """(dy, support). dy = px konten bergerak ke BAWAH di layar (positif = melihat bagian lebih
    atas). direction 'up'/'down' membatasi pencarian ke arah drag. dy None jika tidak yakin."""
    window = {"up": (-STILL_PX - 2, max_px), "down": (-max_px, STILL_PX + 2)}.get(direction)
    return _match_all(_gray(before), _gray(after), Y0, Y1, window)


def build_panorama(frames_with_offsets):
    """frames_with_offsets: [(offset, frame_bgr), ...] -> panorama BGR (lebar 342)."""
    h = max(o for o, _ in frames_with_offsets) + frames_with_offsets[0][1].shape[0]
    w = frames_with_offsets[0][1].shape[1]
    pano = np.zeros((h, w, 3), np.uint8)
    valid = np.zeros(frames_with_offsets[0][1].shape[:2], bool)
    valid[Y0:Y1] = True
    for zx0, zy0, zx1, zy1 in UI_ZONES:          # tombol UI menempel di layar, bukan bagian peta
        valid[zy0:zy1, zx0:zx1] = False
    # frame tengah ditempel terakhir: bagian peta dekat tengah layar paling bersih
    order = sorted(frames_with_offsets, key=lambda of: of[0])
    for o, f in order:
        region = pano[o:o + f.shape[0]]
        region[valid] = f[valid]
    return pano


def locate(frame, pano, near=None, tol=300):
    """(offset, support): offset absolut frame di panorama. near: offset perkiraan
    (membatasi pencarian). offset None jika tidak yakin."""
    window = None if near is None else (near - tol, near + tol)
    off, sup = _match_all(_gray(frame), _gray(pano), 0, pano.shape[0], window)
    if off is not None:
        hi = max(0, pano.shape[0] - frame.shape[0])
        if not -5 <= off <= hi + 5:             # layar tidak bisa berada di luar peta: cocokan palsu
            return None, sup
        off = min(hi, max(0, off))
    return off, sup


def similarity(a, b, dy):
    """Bagian piksel yang cocok jika konten a bergeser dy ke bawah menjadi b (0..1)."""
    a, b = _gray(a), _gray(b)
    valid = np.zeros(a.shape, bool)
    valid[Y0:Y1, X0:X1] = True
    for x0, y0, x1, y1 in UI_ZONES:
        valid[y0:y1, x0:x1] = False
    h = a.shape[0]
    ya0, ya1 = max(0, -dy), min(h, h - dy)          # baris a yang masih terlihat di b
    ok = valid[ya0:ya1] & valid[ya0 + dy:ya1 + dy]
    if not ok.any():
        return 0.0
    diff = cv2.absdiff(a[ya0:ya1], b[ya0 + dy:ya1 + dy])
    return float((diff[ok] < 14).mean())


def shift_by_overlap(before, after, nominal, min_score=0.5, near_tie=0.03):
    """Cadangan measure_shift untuk area polos / berpola berulang. nominal = geser yang diharapkan
    dari drag terkendali (dy, bertanda). Pola lantai cocok di banyak geseran, jadi geseran nominal
    dipilih selama nilainya setara yang terbaik; kurang dari nominal berarti ujung peta."""
    sign = 1 if nominal > 0 else -1
    scores = {d: similarity(before, after, sign * d) for d in range(0, abs(nominal) + 7)}
    best = max(scores.values())
    if best < min_score:
        return None
    return sign * max(d for d, s in scores.items() if s >= best - near_tie and
                      s >= max(scores.get(d - 1, 0), scores.get(d + 1, 0)))


def locate_near(frame, pano, near, tol=60):
    """Cadangan locate() saat posisi kira-kira diketahui: cari puncak kemiripan yang tajam.
    Halaman luar restoran berbeda di tiap city, jadi ubin locate() sering tidak cukup;
    isi restorannya tetap sama. Return (offset, ketajaman) atau (None, ketajaman)."""
    hi = max(0, pano.shape[0] - frame.shape[0])
    a, b = _gray(frame), _gray(pano)
    lo, hi = max(0, near - tol), min(hi, near + tol)
    if lo > hi:
        return None, 0.0
    score = {o: similarity(a, b[o:o + frame.shape[0]], 0) for o in range(lo, hi + 1)}
    best = max(score, key=score.get)
    rest = [s for o, s in score.items() if abs(o - best) > 8]
    if not rest:
        return None, 0.0
    sharp = score[best] - max(rest)
    return (best if sharp >= PEAK_MARGIN else None), sharp
