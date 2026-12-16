"""
Posisi bot di game (city & stage), disimpan di progress.json supaya restart bisa melanjutkan.

Lihat posisi:   .venv\\Scripts\\python.exe progress.py
Set posisi:     .venv\\Scripts\\python.exe progress.py set Beirut 7
                .venv\\Scripts\\python.exe progress.py set 68 7      (nomor city lintas putaran)
"""
import json
import os
import sys
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path

import config
import mapping

PROGRESS_FILE = Path(getattr(config, "PROGRESS_FILE", "progress.json"))


def _now():
    return datetime.now().isoformat(timespec="seconds")


@dataclass
class Progress:
    city_no: int
    stage_idx: int                      # 0-based
    stage_active_seconds: float = 0.0   # waktu bot benar-benar berjalan di stage ini
    stage_started_at: str = ""
    stages_completed: int = 0           # total stage selesai sejak progress dibuat
    updated_at: str = ""

    # ---- info turunan ----
    @property
    def city_name(self):
        return mapping.city_for(self.city_no)[0]

    @property
    def restaurant(self):
        return mapping.restaurant_for(self.city_no, self.stage_idx)

    @property
    def stage_count(self):
        return mapping.stage_count(self.city_no)

    @property
    def is_last_stage(self):
        return self.stage_idx == self.stage_count - 1

    def describe(self):
        return mapping.describe(self.city_no, self.stage_idx)

    # ---- perubahan ----
    def advance(self):
        """Pindah ke stage berikutnya; setelah stage terakhir pindah ke city berikutnya."""
        if self.is_last_stage:
            self.city_no += 1
            self.stage_idx = 0
        else:
            self.stage_idx += 1
        self.stages_completed += 1
        self.stage_active_seconds = 0.0
        self.stage_started_at = _now()

    def peek_next(self):
        """Posisi berikutnya (Progress baru) tanpa mengubah posisi sekarang."""
        if self.is_last_stage:
            return Progress(city_no=self.city_no + 1, stage_idx=0)
        return Progress(city_no=self.city_no, stage_idx=self.stage_idx + 1)

    def set_position(self, city_no, stage_idx):
        mapping.restaurant_for(city_no, stage_idx)  # validasi
        self.city_no, self.stage_idx = city_no, stage_idx
        self.stage_active_seconds = 0.0
        self.stage_started_at = _now()

    # ---- simpan / muat ----
    @classmethod
    def load(cls, path=PROGRESS_FILE):
        path = Path(path)
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
            prog = cls(**known)
            mapping.restaurant_for(prog.city_no, prog.stage_idx)  # validasi
            return prog
        prog = cls(city_no=config.START_CITY_NO, stage_idx=config.START_STAGE - 1,
                   stage_started_at=_now())
        prog.save(path)
        return prog

    def save(self, path=PROGRESS_FILE):
        path = Path(path)
        self.updated_at = _now()
        data = asdict(self)
        data["_info"] = self.describe()
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)


def _parse_city(arg):
    return int(arg) if arg.isdigit() else mapping.find_city(arg)


def main(argv):
    prog = Progress.load()
    if len(argv) >= 3 and argv[0] == "set":
        city_no = _parse_city(" ".join(argv[1:-1]))
        stage_no = int(argv[-1])
        prog.set_position(city_no, stage_no - 1)
        prog.save()
        print("Posisi diset:", prog.describe())
    elif argv:
        print(__doc__)
        return 1
    else:
        print("Posisi sekarang:", prog.describe())
        print(f"Waktu aktif di stage ini: {prog.stage_active_seconds:.0f}s, "
              f"stage selesai: {prog.stages_completed}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
