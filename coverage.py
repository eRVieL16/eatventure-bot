"""
Progress tes per restoran unik: mana yang sudah berjalan, bermasalah, atau belum pernah dites.

  .venv\\Scripts\\python.exe coverage.py      # tabel di layar + tulis TEST_PROGRESS.md dan RUN_KEDUA.md

RUN_KEDUA.md: restoran yang sudah pernah selesai, apakah tetap OK saat ditemui kedua kalinya (di city lain).

Data disimpan di test_progress.json, diisi otomatis oleh Supervisor (saat stage selesai, dan
berkala selama stage berjalan). Hanya stage yang dikerjakan TallRunner yang dihitung.

Status:
  OK          selesai dengan mode tall, tanpa bot lama dan tanpa error
  CEK         selesai, tapi ada masalah (lihat catatan)
  BERJALAN    pernah dimulai, belum pernah selesai
  BELUM       belum pernah dites
"""
import json
import logging
import os
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import mapping

logger = logging.getLogger(__name__)

DATA = Path("test_progress.json")
REPORT = Path("TEST_PROGRESS.md")
REPORT2 = Path("RUN_KEDUA.md")
KEEP_RUNS = 50
KIND_NAME = {1: "stand kecil", 2: "stand besar", 3: "truk", 4: "restoran kecil", 5: "restoran besar"}
ORDER = {"CEK": 0, "BERJALAN": 1, "BELUM": 2, "OK": 3}


def load(path=None):
    path = path or DATA
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _save(data):
    tmp = DATA.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, DATA)


def problems(s):
    out = []
    if s["errors"]:
        out.append(f"{s['errors']} error")
    if s["fallbacks"]:
        out.append(f"{s['fallbacks']}x pindah ke bot lama ({'; '.join(sorted(set(s['reasons'])))})")
    if s["unread"]:
        out.append(f"{s['unread']} nama makanan tidak terbaca")
    if s.get("lost"):
        out.append(f"{s['lost']}x peta tidak cocok dengan layar")
    if s.get("rechecks", 0) > 1:
        out.append(f"{s['rechecks']}x semua MAX tapi menu terkunci")
    if not s["holds"]:
        out.append("tidak ada upgrade")
    return out


def record(progress, summary, seconds, finished):
    """Simpan hasil satu stage. Stage yang sama (started_at sama) menimpa catatan sebelumnya."""
    data = load()
    runs = data.setdefault(progress.restaurant, [])
    run = {"started_at": progress.stage_started_at, "city": progress.city_name, "city_no": progress.city_no,
           "stage": progress.stage_idx + 1, "minutes": round(seconds / 60, 2), "finished": finished,
           "updated_at": datetime.now().isoformat(timespec="seconds"), **summary}
    if runs and runs[-1]["started_at"] == run["started_at"]:
        runs[-1] = run
    else:
        runs.append(run)
    data[progress.restaurant] = runs[-KEEP_RUNS:]
    _save(data)
    if finished:
        write_report(data)
        write_second_report(data, (progress.city_no, progress.stage_idx))


def status(runs):
    """(status, catatan) dari catatan terakhir; stage selesai lebih penting daripada yang terpotong."""
    if not runs:
        return "BELUM", []
    done = [r for r in runs if r["finished"]]
    if not done:
        return "BERJALAN", problems(runs[-1])
    bad = problems(done[-1])
    return ("CEK" if bad else "OK"), bad


def rows(data):
    freq = Counter(r for _, stages in mapping.CITY_ORDER for r in stages)
    out = []
    for name, (kind, foods) in mapping.RESTAURANTS.items():
        runs = data.get(name, [])
        st, notes = status(runs)
        done = [r["minutes"] for r in runs if r["finished"]]
        known = max((r["known"] for r in runs), default=0)
        out.append({"name": name, "kind": kind, "status": st, "notes": notes, "freq": freq[name],
                    "runs": len(done), "last": done[-1] if done else None,
                    "known": f"{known}/{len(foods)}"})
    return sorted(out, key=lambda r: (ORDER[r["status"]], -r["freq"], r["name"]))


def write_report(data=None):
    data = load() if data is None else data
    rs = rows(data)
    n = Counter(r["status"] for r in rs)
    lines = ["# Progress tes per restoran unik", "",
             f"Diperbarui {datetime.now():%Y-%m-%d %H:%M}. File ini dibuat otomatis oleh `coverage.py`.", "",
             f"**OK {n['OK']} · CEK {n['CEK']} · BERJALAN {n['BERJALAN']} · BELUM {n['BELUM']}** "
             f"dari {len(rs)} restoran", "",
             "| Status | Restoran | Jenis | Muncul di (city) | Selesai | Terakhir (mnt) | Makanan dikenal | Catatan |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rs:
        last = "-" if r["last"] is None else f"{r['last']:.1f}"
        lines.append(f"| {r['status']} | {r['name']} | {KIND_NAME[r['kind']]} | {r['freq']} | {r['runs']}x | "
                     f"{last} | {r['known']} | {', '.join(r['notes']) or '-'} |")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return rs


# ---- run kedua ----
def next_visit(name, pos):
    """Kemunculan berikutnya setelah pos=(city_no, stage_idx): "City stage n", atau "-"."""
    for c, (city, stages) in enumerate(mapping.CITY_ORDER, 1):
        for i, r in enumerate(stages):
            if r == name and (c, i) > tuple(pos):
                return f"{city} stage {i + 1}"
    return "-"


def second_rows(data, pos):
    """Satu baris per restoran yang run pertamanya sudah selesai."""
    out = []
    for name in mapping.RESTAURANTS:
        runs = data.get(name, [])
        first = next((i for i, r in enumerate(runs) if r["finished"]), None)
        if first is None:
            continue
        later = runs[first + 1:]
        second = next((r for r in later if r["finished"]), later[-1] if later else None)
        st, notes = status([second]) if second else ("MENUNGGU", [])
        out.append({"name": name, "status": st, "notes": notes, "run1": runs[first], "status1": status([runs[first]])[0],
                    "run2": second, "next": next_visit(name, pos)})
    return sorted(out, key=lambda r: ({"CEK": 0, "BERJALAN": 1, "OK": 2, "MENUNGGU": 3}[r["status"]], r["name"]))


def write_second_report(data=None, pos=None):
    data = load() if data is None else data
    if pos is None:
        last = max((r for runs in data.values() for r in runs), key=lambda r: r["updated_at"], default=None)
        pos = (last["city_no"], last["stage"] - 1) if last else (0, 0)
    rs = second_rows(data, pos)
    n = Counter(r["status"] for r in rs)
    where = lambda r: f"{r['city']} stage {r['stage']}, {r['minutes']:.1f} mnt"
    lines = ["# Hasil run kedua", "",
             f"Diperbarui {datetime.now():%Y-%m-%d %H:%M}. File ini dibuat otomatis oleh `coverage.py`.", "",
             "Isinya restoran yang run pertamanya sudah selesai. Run kedua terjadi saat restoran yang sama "
             "muncul lagi di city lain.", "",
             f"**OK {n['OK']} · CEK {n['CEK']} · BERJALAN {n['BERJALAN']} · MENUNGGU {n['MENUNGGU']}** "
             f"dari {len(rs)} restoran", "",
             "| Run kedua | Restoran | Run 1 | Run 2 | Muncul lagi di | Catatan run 2 |",
             "|---|---|---|---|---|---|"]
    for r in rs:
        run2 = where(r["run2"]) if r["run2"] else "-"
        lines.append(f"| {r['status']} | {r['name']} | {r['status1']} ({where(r['run1'])}) | {run2} | {r['next']} | "
                     f"{', '.join(r['notes']) or '-'} |")
    REPORT2.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return rs


def main():
    rs = write_report()
    write_second_report()
    for r in rs:
        last = "" if r["last"] is None else f"{r['last']:.1f} mnt"
        print(f"{r['status']:9} {r['name']:22} {r['runs']}x {last:9} makanan {r['known']:5} {', '.join(r['notes'])}")
    print("\n" + ", ".join(f"{k} {v}" for k, v in Counter(r["status"] for r in rs).items()) + f" -> {REPORT}, {REPORT2}")


if __name__ == "__main__":
    sys.exit(main())
