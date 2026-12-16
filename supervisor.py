"""
Loop besar: baca posisi (progress.json + mapping) -> pilih runner untuk restoran -> jalankan
sampai stage selesai -> catat waktu -> pindah ke stage/city berikutnya.

Semua restoran masih memakai GenericStageRunner (state machine bot lama). Selama bekerja,
ProfileRecorder merekam peta dan posisi station ke profiles/<restoran>.json (langkah 3).
ProfiledRunner yang memakai profil itu menyusul.
"""
import logging
import time

import config
import locator
import mapping
import metrics
import transition
import tuning
from profile_recorder import ProfileRecorder, load_profile
from progress import Progress
from state_machine import State

logger = logging.getLogger(__name__)

STAGE_DONE = "STAGE_DONE"
MAX_IDLE_GAP = 2.0      # jeda antar tick di atas ini dianggap bot dijeda (tidak dihitung)
SAVE_EVERY = 30.0       # detik; simpan progress (waktu aktif) berkala


class GenericStageRunner:
    """Bot lama apa adanya: scan red icon, hold station, stats, box, scroll.
    Dengan recorder: sekali di awal (dan jika peta usang) peta restoran dipindai dulu."""
    name = "generic"
    SCAN_RETRY_AFTER = 120.0

    def __init__(self, bot, recorder=None):
        self.bot = bot
        self.recorder = recorder
        self._next_scan = time.monotonic() + config.RECORD_SCAN_DELAY
        self._first = True

    def step(self):
        if self._first:
            # dialog "Open" sisa pindah stage/city menutupi layar; bot lama tidak selalu mengenalinya
            self._first = False
            try:
                if transition.TransitionController(self.bot).dismiss_arrival_dialog():
                    return None
            except Exception as e:
                logger.warning(f"[Supervisor] Cek dialog awal stage gagal: {e}")
        rec = self.recorder
        if rec is not None and rec.needs_scan and time.monotonic() >= self._next_scan:
            ok = False
            try:
                ok = rec.scan_map()
            except Exception as e:
                logger.warning(f"[Recorder] Pemindaian peta error: {e}")
            if not ok:
                self._next_scan = time.monotonic() + self.SCAN_RETRY_AFTER
            return None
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
        self._fly = fly                 # TransitionController (Renovate + Fly)
        self._next_menu_check = None
        self._next_badge_check = 0.0
        self.bot.supervised_transitions = True   # bot lama tidak lagi memindah stage sendiri
        self._locate_pending = bool(config.LOCATE_ON_START)   # cek posisi lewat OCR di tick pertama
        self._arrival_img = None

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

        if self._locate_pending:
            # dijalankan di loop utama (bukan di thread hotkey) karena membuka menu game
            self._locate_pending = False
            self.verify_position("mulai")

        if self.runner is None:
            self.runner = self._pick_runner()

        try:
            outcome = self._maybe_advance(start)
            if outcome is None:
                outcome = self.runner.step()
        finally:
            end = time.monotonic()
            self.progress.stage_active_seconds += end - start
            self._last_end = end

        if outcome == STAGE_DONE:
            self._finish_stage()
            self._check_arrival()
        elif end - self._last_save >= SAVE_EVERY:
            self.progress.save()
            self._last_save = end

    # ---- internal ----
    def _maybe_advance(self, now):
        """Cek menu kiri bawah: Renovate (stage biasa) atau Fly (stage terakhir).
        Dibuka saat badge merah terlihat, atau berkala sebagai cadangan."""
        last = self.progress.is_last_stage
        kind = transition.FLY if last else transition.RENOVATE
        interval = config.FLY_CHECK_INTERVAL if last else config.RENOVATE_CHECK_INTERVAL
        if self._next_menu_check is None:
            self._next_menu_check = now + config.FLY_FIRST_CHECK_AFTER
        due = now >= self._next_menu_check
        if not due and now >= self._next_badge_check:
            self._next_badge_check = now + config.ADVANCE_BADGE_INTERVAL
            try:
                if self._fly is None:
                    self._fly = transition.TransitionController(self.bot)
                due = self._fly.badge_visible()
            except Exception as e:
                logger.debug(f"[Supervisor] Cek badge gagal: {e}")
            if due:
                logger.info(f"[Supervisor] Badge merah di tombol {kind} -> buka menu")
        if not due:
            return None
        self._next_menu_check = now + interval

        try:
            if self._fly is None:
                self._fly = transition.TransitionController(self.bot)
            result = self._fly.check_and_advance(kind)
        except Exception as e:
            logger.warning(f"[Supervisor] Cek menu {kind} error: {e}")
            return None

        if result == transition.DONE:
            self.bot.state_machine.transition(State.WAIT_FOR_UNLOCK)
            self._arrival_img = getattr(self._fly, "last_arrival_img", None)
            return STAGE_DONE
        if result == transition.UNSURE:
            logger.warning(f"[Supervisor] {kind} diklik tapi restoran baru belum terkonfirmasi. "
                           "Posisi dicek lewat OCR...")
            res = self._locate()
            if res is not None and res.city_no is not None:
                here = (res.city_no, res.stage_idx)
                nxt = self.progress.peek_next()
                if here == (nxt.city_no, nxt.stage_idx):
                    logger.info("[Supervisor] OCR: sudah di stage berikutnya -> stage selesai")
                    self.bot.state_machine.transition(State.WAIT_FOR_UNLOCK)
                    return STAGE_DONE
                if here == (self.progress.city_no, self.progress.stage_idx):
                    logger.info("[Supervisor] OCR: masih di stage yang sama, dicoba lagi nanti")
                    return None
                if res.confident:
                    self._apply_position(res, "setelah transisi tidak pasti")
                    return None
            if config.FLY_PAUSE_IF_UNSURE:
                nxt = self.progress.peek_next()
                self.bot.running = False
                logger.warning(f"[Supervisor] Bot DIJEDA. Cek layar HP: jika sudah di {nxt.describe()}, "
                               f"jalankan 'progress.py set {nxt.city_name} {nxt.stage_idx + 1}', lalu "
                               f"tekan Z. Screenshot ada di logs/fly/.")
        return None

    # ---- locator (OCR) ----
    def _locate(self):
        try:
            res = locator.locate(self.bot, self.progress)
            logger.info(f"[Locator] {res.describe()}")
            return res
        except Exception as e:
            logger.warning(f"[Locator] Gagal membaca posisi dari layar: {e}")
            return None

    def _apply_position(self, res, why):
        old = self.progress.describe()
        self.progress.set_position(res.city_no, res.stage_idx)
        self.progress.save()
        self.runner = None
        self.bot.recorder = None
        logger.warning(f"[Locator] progress.json DIPERBAIKI ({why}): {old} -> {self.progress.describe()}")

    def verify_position(self, why):
        """Bandingkan progress.json dengan layar game; perbaiki jika hasil OCR YAKIN."""
        res = self._locate()
        if res is None or res.city_no is None:
            return res
        if (res.city_no, res.stage_idx) == (self.progress.city_no, self.progress.stage_idx):
            logger.info("[Locator] Posisi di progress.json cocok dengan layar game")
        elif res.confident:
            self._apply_position(res, why)
        else:
            logger.warning(f"[Locator] Layar game tampaknya {mapping.describe(res.city_no, res.stage_idx)}, beda dengan "
                           f"progress.json ({self.progress.describe()}), tapi belum pasti. progress.json "
                           f"tidak diubah; cek lalu pakai 'progress.py set <city> <stage>' jika perlu.")
        return res

    def _check_arrival(self):
        """Setelah pindah stage: nama di dialog Open harus sama dengan restoran yang diharapkan."""
        img, self._arrival_img = self._arrival_img, None
        if img is None or not config.VERIFY_ARRIVAL:
            return
        try:
            seen = locator.read_arrival(img).next_restaurant
        except Exception as e:
            logger.warning(f"[Locator] OCR dialog Open gagal: {e}")
            return
        expected = self.progress.restaurant
        if seen is None:
            logger.info("[Locator] Nama restoran di dialog Open tidak terbaca")
        elif seen == expected:
            logger.info(f"[Locator] Dialog Open: {seen} (sesuai mapping)")
        else:
            logger.warning(f"[Locator] Dialog Open menunjukkan {seen}, mapping mengharapkan {expected}. "
                           f"Cek posisi lewat menu...")
            self.verify_position("dialog Open tidak sesuai mapping")

    def _pick_runner(self):
        p = self.progress
        logger.info("=" * 60)
        logger.info(f"[Supervisor] STAGE MULAI: {p.describe()}")
        recorder = None
        if config.RECORD_PROFILES:
            try:
                recorder = ProfileRecorder(self.bot, p.restaurant, p.city_no, p.city_name)
                logger.info(f"[Supervisor] Generic runner + recorder profil ({recorder.summary()})")
            except Exception as e:
                logger.warning(f"[Supervisor] Recorder tidak aktif: {e}")
        else:
            logger.info("[Supervisor] Generic runner (RECORD_PROFILES = False)")
        self.bot.recorder = recorder

        map_h = None
        try:
            prof = recorder.profile if recorder is not None else load_profile(p.restaurant)
            map_h = (prof.get("map") or {}).get("height")
        except Exception:
            pass
        params, label = tuning.params_for(p.restaurant, map_h, p.stages_completed)
        tuning.apply(self.bot, params)
        sm = self.bot.state_machine
        if hasattr(sm, "take_stats"):
            sm.take_stats()          # rincian waktu dihitung mulai stage ini
        logger.info(f"[Supervisor] Tuning {label}: {tuning.describe(params)}")

        nxt = p.peek_next()
        if p.is_last_stage:
            logger.info(f"[Supervisor] Stage terakhir {p.city_name}: Fly ke {nxt.city_name} saat tombol "
                        f"aktif (badge dicek tiap {config.ADVANCE_BADGE_INTERVAL}s, menu tiap "
                        f"{config.FLY_CHECK_INTERVAL}s)")
        else:
            logger.info(f"[Supervisor] Renovate ke {nxt.restaurant} saat koin cukup (badge dicek tiap "
                        f"{config.ADVANCE_BADGE_INTERVAL}s, menu tiap {config.RENOVATE_CHECK_INTERVAL}s)")
        self._next_menu_check = None
        logger.info("=" * 60)
        runner = GenericStageRunner(self.bot, recorder)
        runner.name = f"generic:{label}"
        return runner

    def _finish_stage(self):
        p = self.progress
        secs = p.stage_active_seconds
        path = metrics.log_stage(p, self.runner.name, secs)
        sm = self.bot.state_machine
        if hasattr(sm, "take_stats"):
            t_state, visits = sm.take_stats()
            metrics.log_states(p, self.runner.name, secs, t_state, visits)
        logger.info(f"[Supervisor] STAGE SELESAI: {p.describe()} dalam {secs / 60:.1f} menit "
                    f"(dicatat di {path})")
        p.advance()
        p.save()
        self._last_save = time.monotonic()
        logger.info(f"[Supervisor] Berikutnya: {p.describe()}")
        self.bot.recorder = None
        self.runner = None
