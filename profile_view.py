"""
Lihat profil restoran hasil recorder.

  .venv\\Scripts\\python.exe profile_view.py                -> daftar semua profil
  .venv\\Scripts\\python.exe profile_view.py "Mezze Bar"    -> ringkasan + gambar peta bertanda
                                                             (profiles/maps/<restoran>_view.png)
  .venv\\Scripts\\python.exe profile_view.py "Mezze Bar" --reset-map
                                                          -> hapus peta (dipindai ulang saat bot jalan)
"""
import json
import sys

import cv2

import mapping
from profile_recorder import MAPS_DIR, PROFILES_DIR, load_profile, map_path, profile_path, save_profile


def _resolve(name):
    for r in mapping.RESTAURANTS:
        if r.lower() == name.lower():
            return r
    raise SystemExit(f"Restoran '{name}' tidak dikenal. Contoh: " + ", ".join(list(mapping.RESTAURANTS)[:5]))


def list_profiles():
    files = sorted(PROFILES_DIR.glob("*.json")) if PROFILES_DIR.exists() else []
    if not files:
        print("Belum ada profil. Jalankan bot (RECORD_PROFILES = True) untuk mulai merekam.")
        return
    print(f"{'Restoran':24} {'jenis':>5} {'station':>7} {'upgrade':>7} {'peta':>6}  kunjungan")
    for f in files:
        with open(f, encoding="utf-8") as fh:
            p = json.load(fh)
        st = p.get("stations", [])
        peta = f"{p['map']['height']}px" if p.get("map") else "-"
        visits = ", ".join(sorted({v.get("city") or "?" for v in p.get("visits", [])}))
        print(f"{p['restaurant']:24} {p['kind']:>5} {len(st):>7} {sum(s['upgrades'] for s in st):>7} "
              f"{peta:>6}  {visits}")


def render(profile):
    pano = cv2.imread(str(map_path(profile["restaurant"])))
    if pano is None:
        return None
    for s in profile["stations"]:
        x, y = s["x"], s["y"]
        r = 9 + min(s["upgrades"], 10)
        cv2.circle(pano, (x, y), r, (0, 0, 255), 2)
        label = f"#{s['id']} x{s['upgrades']}"
        cv2.putText(pano, label, (x + r + 2, y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 3)
        cv2.putText(pano, label, (x + r + 2, y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    out = MAPS_DIR / f"{map_path(profile['restaurant']).stem}_view.png"
    cv2.imwrite(str(out), pano)
    return out


def show(name, reset_map=False):
    restaurant = _resolve(name)
    if not profile_path(restaurant).exists():
        print(f"Belum ada profil untuk {restaurant}.")
        return
    p = load_profile(restaurant)
    if reset_map:
        map_path(restaurant).unlink(missing_ok=True)
        p["map"] = None
        save_profile(p)
        print(f"Peta {restaurant} dihapus; akan dipindai ulang saat bot berada di restoran ini.")
        return
    print(f"{restaurant} (jenis {p['kind']}, max lvl {p['max_level']}, makanan: {', '.join(p['foods'])})")
    if p.get("map"):
        print(f"Peta: {p['map']['height']}px, {p['map']['frames']} frame, dipindai {p['map']['scanned_at']}")
    print(f"Station terekam: {len(p['stations'])}, gagal dilokasikan: {p.get('unlocated', 0)}")
    for s in sorted(p["stations"], key=lambda s: s["y"]):
        print(f"  #{s['id']:<3} peta ({s['x']:>3}, {s['y']:>4})  upgrade {s['upgrades']:>3}x  "
              f"hold {s['hold_seconds']:>6.1f}s  terakhir {s['last_seen']}")
    out = render(p)
    if out:
        print(f"Gambar: {out}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        list_profiles()
    else:
        show(" ".join(args), reset_map="--reset-map" in sys.argv)
