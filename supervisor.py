"""
Loop besar: baca posisi (progress.json + mapping) -> pilih runner untuk restoran -> jalankan
sampai stage selesai -> catat waktu -> pindah ke stage/city berikutnya.

Langkah 1: semua restoran masih memakai GenericStageRunner (state machine bot lama).
Profil per restoran (ProfiledRunner) menyusul di langkah berikutnya; file di profiles/<nama>.json.
"""
import logging
import time
from pathlib import Path

import config
import metrics
import transition
from progress import Progress
from state_machine import State

logger = logging.getLogger(__name__)

STAGE_DONE = "STAGE_DONE"
PROFILES_DIR = Path("profiles")
MAX_IDLE_GAP = 2.0      # jeda antar tick di atas ini dianggap bot dijeda (tidak dihitung)
SAVE_EVERY = 30.0       # detik; simpan progress (waktu aktif) berkala


def profile_path(restaurant):
    return PROFILES_DIR / (restaurant.lower().replace(" ", "_") + ".json")


class GenericStageRunner:
    """Bot lama apa adanya: scan red icon, hold station, stats, box, scroll."""
    name = "generic"

    def __init__(self, bot):
        self.bot = bot

    def step(self):
        self.bot.state_machine.update()
        if self.bot.consume_stage_completed():
            return STAGE_DONE
        return None


class Supervisor:
    def __init__(self, bot, progress=None, fly=None):
        self.bot = bot
        self.progress = progress or Progress.load()
        self.runner = None
        self._last_end = None
        self._last_save = time.monotonic()
        self._fly = fly
        self._next_fly_check = None

    # ---- dipanggil dari main.py ----
    def resume(self):
        """Bot mulai/lanjut (tombol Z): jeda sebelumnya tidak ikut dihitung."""
        self._last_end = None
        logger.info(f"[Supervisor] Posisi: {self.progress.describe()}")

    def pause(self):
        self._last_end = None
        self.progress.save()

    def tick(self):
        start = time.monotonic()
        if self._last_end is not None and start - self._last_end <= MAX_IDLE_GAP:
            self.progress.stage_active_seconds += start - self._last_end

        if self.runner is None:
            self.runner = self._pick_runner()

        try:
            outcome = self._maybe_fly(start)
            if outcome is None:
                outcome = self.runner.step()
        finally:
            end = time.monotonic()
            self.progress.stage_active_seconds += end - start
            self._last_end = end

        if outcome == STAGE_DONE:
            self._finish_stage()
        elif end - self._last_save >= SAVE_EVERY:
            self.progress.save()
            self._last_save = end

    # ---- internal ----
    def _maybe_fly(self, now):
        """Di stage terakhir: cek menu pesawat berkala; terbang jika Fly aktif."""
        if not self.progress.is_last_stage:
            return None
        if self._next_fly_check is None:
            self._next_fly_check = now + config.FLY_FIRST_CHECK_AFTER
        if now < self._next_fly_check:
            return None
        self._next_fly_check = now + config.FLY_CHECK_INTERVAL

        if self._fly is None:
            self._fly = transition.FlyController(self.bot)
        result = self._fly.check_and_fly()

        if result == transition.FLOWN:
            self.bot.state_machine.transition(State.WAIT_FOR_UNLOCK)
            return STAGE_DONE
        if result == transition.UNSURE:
            logger.warning("[Supervisor] Fly diklik tapi kedatangan di city baru belum terkonfirmasi. "
                           "Progress TIDAK dimajukan.")
            if config.FLY_PAUSE_IF_UNSURE:
                nxt = Progress(city_no=self.progress.city_no + 1, stage_idx=0).city_name
                self.bot.running = False
                logger.warning(f"[Supervisor] Bot DIJEDA. Cek layar HP: jika sudah di {nxt}, jalankan "
                               f"'progress.py set {nxt} 1', lalu tekan Z. Screenshot ada di logs/fly/.")
        return None

    def _pick_runner(self):
        p = self.progress
        prof = profile_path(p.restaurant)
        logger.info("=" * 60)
        logger.info(f"[Supervisor] STAGE MULAI: {p.describe()}")
        if prof.exists():
            logger.info(f"[Supervisor] Profil {prof} ada, tapi ProfiledRunner belum dibuat -> generic")
        else:
            logger.info(f"[Supervisor] Belum ada profil ({prof.name}) -> generic runner")
        if p.is_last_stage:
            nxt = Progress(city_no=p.city_no + 1, stage_idx=0).city_name
            logger.info(f"[Supervisor] Stage terakhir {p.city_name}: menu Fly ke {nxt} dicek "
                        f"tiap {config.FLY_CHECK_INTERVAL}s")
        self._next_fly_check = None
        logger.info("=" * 60)
        return GenericStageRunner(self.bot)

    def _finish_stage(self):
        p = self.progress
        secs = p.stage_active_seconds
        path = metrics.log_stage(p, self.runner.name, secs)
        logger.info(f"[Supervisor] STAGE SELESAI: {p.describe()} dalam {secs / 60:.1f} menit "
                    f"(dicatat di {path})")
        p.advance()
        p.save()
        self._last_save = time.monotonic()
        logger.info(f"[Supervisor] Berikutnya: {p.describe()}")
        self.runner = None
