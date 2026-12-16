"""
Laporan tuning: bandingkan waktu per stage antar varian (base vs tuned) dari logs/*.csv.

  .venv\\Scripts\\python.exe tuning_report.py

Baris lama dengan runner "generic" (sebelum langkah 5) dihitung sebagai "base".
Catatan: waktu stage bergantung juga pada koin yang dimiliki saat stage mulai, jadi bandingkan
per jenis stage dan beri bobot lebih pada mode "ab" (varian bergantian di periode yang sama).
"""
import csv
import statistics
import sys
from collections import defaultdict

import mapping
import metrics

KIND_NAME = {1: "stand kecil", 2: "stand besar", 3: "truk", 4: "restoran kecil", 5: "restoran besar"}
MIN_N = 3


def variant(runner):
    r = (runner or "").split(":", 1)
    return r[1] if len(r) == 2 else "base"


def _read(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _fmt(vals):
    if not vals:
        return "-"
    med = statistics.median(vals)
    flag = "" if len(vals) >= MIN_N else " (data sedikit)"
    return f"n={len(vals):<3} median {med:6.2f} mnt, rata-rata {statistics.mean(vals):6.2f} mnt{flag}"


def report(out=sys.stdout):
    times = _read(metrics.stage_times_path())
    states = _read(metrics.stage_states_path())
    p = lambda *a: print(*a, file=out)
    if not times:
        p("Belum ada stage selesai di logs/stage_times.csv.")
        return

    variants = sorted({variant(r["runner"]) for r in times})
    p(f"Stage selesai: {len(times)}  |  varian: {', '.join(variants)}")

    p("\n== Waktu aktif per jenis stage ==")
    by = defaultdict(list)
    for r in times:
        kind = mapping.restaurant_info(r["restaurant"])[0]
        by[(kind, variant(r["runner"]))].append(float(r["active_minutes"]))
    for kind in sorted({k for k, _ in by}):
        p(f"{kind} {KIND_NAME[kind]}:")
        for v in variants:
            if (kind, v) in by:
                p(f"   {v:6} {_fmt(by[(kind, v)])}")

    p("\n== Waktu aktif per restoran ==")
    byr = defaultdict(list)
    for r in times:
        byr[(r["restaurant"], variant(r["runner"]))].append(float(r["active_minutes"]))
    for rest in sorted({k for k, _ in byr}):
        parts = [f"{v}: {statistics.median(byr[(rest, v)]):.2f} mnt (n={len(byr[(rest, v)])})"
                 for v in variants if (rest, v) in byr]
        p(f"   {rest:22} " + " | ".join(parts))

    if states:
        p("\n== Ke mana waktu bot habis (dari logs/stage_states.csv) ==")
        cols = [c for c in states[0] if c.startswith("s_")]
        for v in variants:
            rows = [r for r in states if variant(r["runner"]) == v]
            if not rows:
                continue
            tot = sum(float(r["bot_seconds"]) for r in rows) or 1.0
            mins = sum(float(r["active_seconds"]) for r in rows) / 60 or 1.0
            holds = sum(int(r["holds"]) for r in rows)
            scrolls = sum(int(r["scrolls"]) for r in rows)
            share = sorted(((sum(float(r[c]) for r in rows) / tot, c[2:]) for c in cols), reverse=True)
            p(f"{v} ({len(rows)} stage): upgrade (hold) {holds / mins:.1f}/mnt, scroll {scrolls / mins:.1f}/mnt")
            p("   " + ", ".join(f"{name} {100 * sh:.0f}%" for sh, name in share if sh >= 0.02))
            act = sum(float(r["active_seconds"]) for r in rows) or 1.0
            p(f"   di luar state machine (Renovate/Fly, peta, OCR, jeda antar tick): "
              f"{100 * max(0.0, 1 - tot / act):.0f}% dari waktu aktif "
              f"(stage yang dikerjakan lintas beberapa sesi bot ikut menaikkan angka ini)")


if __name__ == "__main__":
    report()
