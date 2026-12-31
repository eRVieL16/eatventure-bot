"""Uji cepat tanpa HP: layar bukan game, titik buta sweep, dan catatan run kedua.

  .venv\\Scripts\\python.exe tests/test_checks.py
"""
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import sim_tall as s
import config
import coverage
import panel_reader as pr
import supervisor
import tall_runner
from progress import Progress

GAME_IMG = np.zeros((733, 342, 3), np.uint8)
GAME_IMG[660:] = (254, 190, 75)
OTHER_IMG = np.full((733, 342, 3), 245, np.uint8)


def test_layar_bukan_game():
    """Selama layar bukan game tidak ada aksi sama sekali, waktu tidak dihitung, lalu lanjut sendiri."""
    supervisor.time = NS(monotonic=s.CLOCK.monotonic, sleep=lambda x: setattr(s.CLOCK, "t", s.CLOCK.t + x))
    screen = [OTHER_IMG]
    bot = s.make_bot()
    bot.mouse_controller = None                     # klik apa pun = error
    bot.window_capture.capture = lambda: screen[0]
    p = Progress(city_no=1, stage_idx=0)
    p.save = lambda *a: None
    sup = supervisor.Supervisor(bot, progress=p, fly=NS(badge_visible=lambda: False))
    steps = []
    sup._locate_pending = False
    sup.runner = NS(step=lambda: steps.append(1), name="x")
    for _ in range(20):
        sup.tick()
    assert not steps and p.stage_active_seconds == 0
    screen[0] = GAME_IMG
    sup.tick()
    assert len(steps) == 1 and p.stage_active_seconds < 1
    frames = [OTHER_IMG, GAME_IMG]                  # satu frame peralihan tidak menghentikan bot
    bot.window_capture.capture = lambda: frames.pop(0) if len(frames) > 1 else frames[0]
    sup.tick()
    assert len(steps) == 2
    # jendela scrcpy berubah ukuran: dikembalikan, bukan menunggu selamanya
    screen[0] = np.zeros((775, 346, 3), np.uint8)
    bot.window_capture = NS(capture=lambda: screen[0], resize_window=lambda: screen.__setitem__(0, GAME_IMG))
    sup.tick()
    assert len(steps) == 3


def test_iklan_di_tengah_langkah():
    """Layar berganti saat runner bekerja: tidak ada klik ke layar itu, tidak dicatat sebagai error."""
    import transition
    s.new_game()
    clicks = []
    bot = s.make_bot()
    bot.mouse_controller = NS(click=lambda *a, **k: clicks.append(a), hwnd=0)
    bot.window_capture.capture = lambda: OTHER_IMG
    tc = transition.TransitionController(bot)
    tc._save = lambda *a: None
    transition.time = s.CLOCK
    assert tc.check_and_advance(transition.RENOVATE) == transition.NOT_READY
    assert len(clicks) == 2, clicks                 # hanya dua klik pembuka menu, tidak ada klik lanjutan
    r = tall_runner.TallRunner(bot, NS(profile=s.profiled(), pano=s.GAME.map.copy()), None)
    r._step = lambda: (_ for _ in ()).throw(ValueError("ukuran gambar beda"))
    assert r.step() is None and r.stats["errors"] == r.stats["fallbacks"] == 0
    bot.window_capture.capture = lambda: GAME_IMG
    r.step()
    assert r.stats["errors"] == r.stats["fallbacks"] == 1   # error sungguhan tetap dicatat


def test_titik_buta():
    """Badge di mana pun yang bisa diketuk harus terlihat dari minimal satu posisi sweep."""
    blind_before = 0
    for max_off in (0, 150, 420, 540, 1000, 1467, 2300):
        stops = tall_runner.sweep_stops(max_off)
        assert stops[0] == 0 and max_off in stops and len(stops) == len(set(stops)), stops
        old = list(range(0, max_off, 420)) + [max_off]
        for x in range(12, 332, 8):
            for y in range(420, max_off + 580, 3):          # di atas y 420 tidak bisa digeser menjauhi tombol UI
                seen = lambda offs: any(pr.BADGE_Y0 + 12 <= y - o < pr.BADGE_Y1 - 12 and not pr.in_ui(x, y - o)
                                        for o in offs)
                assert seen(stops), f"titik buta: x={x} y={y} peta {max_off}"
                blind_before += not seen(old)
    assert blind_before, "uji ini harusnya gagal dengan langkah lama"


def test_posisi_meleset():
    """Posisi tersimpan meleset lebih dari 12px (kejadian nyata: Fish di Seafood Restaurant): panel diterima, posisi dikoreksi."""
    s.new_game()
    prof = s.profiled()
    soda, turkish = prof["stations"][2], prof["stations"][4]
    soda["y"] -= 14              # ikon tiruan di simulasi hanya bisa diketuk sampai 15px
    s.GAME.off = 1300 - 480
    s.GAME.coins = 1e9
    for st in s.GAME.st:
        st["lvl"] = 1
    r = tall_runner.TallRunner(s.make_bot(), NS(profile=prof, pano=s.GAME.map.copy()), None)
    r.offset = s.GAME.off
    assert r._open(soda) and s.GAME.open["food"] == "Soda" and abs(soda["y"] - 1300) <= 2, soda
    # panel station lain di kolom yang sama tidak boleh diambil
    ghost = {**turkish, "id": 50, "food": "Wrap", "y": 1300 + 24}
    prof["stations"].append(ghost)
    assert r._drifted_panel(s.GAME.frame(), ghost) is None


def test_drag_di_atas_panel():
    """Kejadian nyata (Drive Thru): panel terbuka menelan drag, station berikutnya tidak pernah tercapai."""
    s.new_game()
    s.GAME.st[0].update(x=170, y=1000, lvl=1)
    s.GAME.off, s.GAME.open = 600, s.GAME.st[0]
    r = tall_runner.TallRunner(s.make_bot(), NS(profile=s.profiled(), pano=s.GAME.map.copy()), None)
    r.offset = 600
    r._scroll_to(460, s.GAME.frame())
    assert s.GAME.taps["drag tertelan"] and abs(s.GAME.off - 460) < 15, (s.GAME.off, dict(s.GAME.taps))


def test_pindai_peta_drag_hilang():
    """Kejadian nyata (Cheese Shop): satu drag tidak bergerak tidak boleh dianggap dasar peta."""
    import profile_recorder as rec
    moves = {"up": [0, 0], "down": [-184, -184, 0, -184, -82, 0, 0]}
    r = rec.ProfileRecorder.__new__(rec.ProfileRecorder)
    r.bot = NS(mouse_controller=NS(click=lambda *a, **k: None), running=True)
    r.restaurant, r.profile = "uji", {}
    r._settle, r._dialog_visible = lambda: GAME_IMG, lambda img: None
    r._step = lambda d, before: (moves[d].pop(0), GAME_IMG)
    old = rec.save_profile, rec.cv2, rec.time
    rec.save_profile, rec.cv2 = lambda p: None, NS(imwrite=lambda *a: None)
    rec.time = NS(sleep=lambda x: None, monotonic=lambda: 0.0)
    try:
        assert r.scan_map() and r.pano.shape[0] == 733 + 184 * 3 + 82, r.pano.shape
    finally:
        rec.save_profile, rec.cv2, rec.time = old


def test_baru_tiba():
    """Kejadian nyata (Dumpling Hut, Restaurant): ketukan diabaikan game beberapa detik setelah tiba."""
    s.new_game()
    s.GAME.coins = 1e12
    bot = s.make_bot()
    click, until = bot.mouse_controller.click, s.CLOCK.t + 7
    bot.mouse_controller.click = lambda x, y, **k: click(x, y) if s.CLOCK.t > until else s.CLOCK.sleep(0.14)
    r = tall_runner.TallRunner(bot, NS(profile=s.profiled(), pano=s.GAME.map.copy()), NS(step=lambda: None))
    r._first, r._next_box = False, float("inf")
    while s.CLOCK.t < until + 8:
        r.step()
    assert r.stats["fallbacks"] == 0 and not r._skipped and s.GAME.st[0]["lvl"] > 0, r.stats
    # panel Unlock terbuka sendiri dan peta belum ada: dibeli, bukan dianggap kegagalan pemindaian
    s.new_game()
    s.GAME.coins = 1e12
    s.GAME.off, s.GAME.open = 600, s.GAME.st[0]
    r = tall_runner.TallRunner(s.make_bot(), NS(profile=s.profiled(), pano=None, scan_map=lambda: False), None)
    r._first, r._born = False, -100
    r.step()
    assert s.GAME.st[0]["lvl"] == 1 and r._scan_fails == 0


def test_station_lama_tanpa_nama():
    """Kejadian nyata (Big Ice Cream Stand): profil lama tanpa nama makanan di peta pendek. Station baru
    muncul dan bisa diketuk beberapa detik setelah tiba; bot lama tidak boleh dipanggil sebelum itu."""
    foods, spots = ["Ice Cream", "Popsicle"], [(150, 573), (148, 669)]
    s.GAME = s.Game(foods, spots, 892)
    s.GAME.coins = 1e12
    prof = {"foods": foods, "stations": [{"id": i + 1, "x": x, "y": y, "upgrades": 1, "hold_seconds": 0.0,
                                          "last_seen": "", "button": None} for i, (x, y) in enumerate(spots)]}
    ready, frame, bot = s.CLOCK.t + 8, s.GAME.frame, s.make_bot()
    s.GAME.frame = lambda: frame() if s.CLOCK.t > ready else s.GAME.map[s.GAME.off:s.GAME.off + 733].copy()
    click = bot.mouse_controller.click
    bot.mouse_controller.click = lambda x, y, **k: click(x, y) if s.CLOCK.t > ready else s.CLOCK.sleep(0.14)
    r = tall_runner.TallRunner(bot, NS(profile=prof, pano=s.GAME.map.copy()), NS(step=lambda: s.CLOCK.sleep(1)))
    r._first, r._next_box, end = False, float("inf"), s.CLOCK.t + 200
    while s.CLOCK.t < end and r.step() != tall_runner.ALL_MAXED:
        s.CLOCK.sleep(0.05)
    assert r.all_maxed and r.stats["fallbacks"] == 0, r.stats


def test_tutup_panel_kiri():
    """Kejadian nyata (Mezze Bar): panel station kiri ada di titik idle, jadi harus ditutup lewat titik lain."""
    for button_y in (300, 350, 400, 450, 500, 560):
        s.new_game()
        turkish, doner = s.GAME.st[0], s.GAME.st[1]
        s.GAME.off = 500
        turkish.update(x=41, y=500 + button_y + pr.BUTTON_DY, lvl=1)
        doner.update(x=41, y=turkish["y"] - 143, lvl=1)          # tertutup panel Turkish Coffee
        s.GAME.open = turkish
        r = tall_runner.TallRunner(s.make_bot(), NS(profile=s.profiled(), pano=s.GAME.map.copy()), None)
        r.offset = 500
        r._uncover({"x": 41, "y": doner["y"] + 5})
        assert s.GAME.open is not turkish, f"panel di y {button_y} tidak tertutup"


def test_posisi_dari_badge():
    """Kejadian nyata (Cheese Shop): Baguette tersimpan 9px terlalu atas, ketukannya membuka Mozzarella."""
    s.new_game()
    s.GAME.coins = 1e12
    prof = s.profiled()
    soda = prof["stations"][2]
    soda["y"] -= 9
    r = tall_runner.TallRunner(s.make_bot(), NS(profile=prof, pano=s.GAME.map.copy()), None)
    s.GAME.off = r.offset = 1300 - 480
    r._note_badges(s.GAME.frame())
    assert soda["y"] == 1291                        # sekali terlihat belum cukup
    s.CLOCK.t += 0.3
    r._note_badges(s.GAME.frame())
    assert abs(soda["y"] - 1300) <= 2, soda


def test_offset_lompat_petak():
    """Kejadian nyata (Mezze Bar): layar diam, tapi cocokan peta yang lemah meleset dua petak lantai."""
    s.new_game()
    r = tall_runner.TallRunner(s.make_bot(), NS(profile=s.profiled(), pano=s.GAME.map.copy()), None)
    s.GAME.off = r.offset = 500
    r._locate(s.GAME.frame())
    asli = tall_runner.st.locate
    try:
        tall_runner.st.locate = lambda *a, **k: (443, 5)
        r._locate(s.GAME.frame())
        assert r.offset == 500, r.offset
        s.GAME.off = 443                                # kali ini layar benar-benar bergeser
        r._locate(s.GAME.frame())
        assert r.offset == 443, r.offset
    finally:
        tall_runner.st.locate = asli


def test_posisi_lama_diganti():
    """Kejadian nyata (Mezze Bar): titik yang benar dibuang, posisi Salad yang salah dipertahankan."""
    for gagal in (True, False):
        s.new_game()
        prof = s.profiled()
        soda = prof["stations"][2]
        food, benar = soda["food"], soda["y"]
        soda["y"] -= 56
        r = tall_runner.TallRunner(s.make_bot(), NS(profile=prof, pano=s.GAME.map.copy()), None)
        r.offset = benar - 480
        s.GAME.open = s.GAME.st[2]
        if gagal:
            r._skipped.add(soda["id"])
        p = r._add_point(soda["x"], benar)
        pn = pr.Panel(pr.FOOD, pr.BUY, 87, 480 - pr.BUTTON_DY)
        asli = tall_runner.pr.match_food
        try:
            tall_runner.pr.match_food = lambda *a: food
            assert r._identify(p, pn) is False
        finally:
            tall_runner.pr.match_food = asli
        assert p not in r.points and soda["y"] == (benar if gagal else benar - 56), soda


def test_tombol_iklan():
    """Kejadian nyata (Cheese Shop): tombol tawaran iklan di y 473 dikira tombol Open, lalu iklan diputar."""
    tc = tall_runner.transition.TransitionController
    img = np.full((733, 342, 3), 120, np.uint8)
    for (x, y), strict, benar in (((172, 473), True, False), ((189, 386), True, False), ((171, 434), True, True),
                                  ((174, 462), True, True), ((172, 473), False, True), ((93, 436), False, False)):
        assert tc._is_dialog_button(img, (x, y), strict) is benar, (x, y, strict)


def test_layar_diam_tidak_dikenali():
    """Kejadian nyata (Big Drive Thru): peta tidak mengenali layar yang diam, bot pulang ke puncak 3x."""
    s.new_game()
    r = tall_runner.TallRunner(s.make_bot(), NS(profile=s.profiled(), pano=s.GAME.map.copy()), None)
    s.GAME.off = r.offset = 500
    r._locate(s.GAME.frame())
    pulang = []
    r._home = lambda: pulang.append(1)
    r.rec.pano = np.random.default_rng(0).integers(0, 255, r.rec.pano.shape, np.uint8)    # peta tidak cocok
    r._proven = r.rec.pano                          # tapi tadi sudah pernah cocok
    r._locate(s.GAME.frame())
    assert not pulang and r.offset == 500
    s.GAME.off = 900                                # layar benar-benar pindah: harus pulang ke puncak
    r._locate(s.GAME.frame())
    assert pulang


def test_ketuk_ulang_cepat():
    """Panel lama masih terbuka: ketukan pertama hanya menutupnya, jadi harus segera diketuk lagi."""
    s.new_game()
    s.TAP_CLOSES = True
    try:
        prof = s.profiled()
        r = tall_runner.TallRunner(s.make_bot(), NS(profile=prof, pano=s.GAME.map.copy()), None)
        s.GAME.off = r.offset = 1000
        lama, baru = s.GAME.st[1], s.GAME.st[2]
        lama.update(x=41, y=1500, lvl=1)
        baru.update(x=300, y=1500, lvl=1)
        prof["stations"][1].update(x=41, y=1500)
        prof["stations"][2].update(x=300, y=1500)
        s.GAME.open = lama
        t0 = s.CLOCK.t
        assert r._open(prof["stations"][2]) is not None
        assert s.GAME.open is baru and s.CLOCK.t - t0 < 1.2, s.CLOCK.t - t0
    finally:
        s.TAP_CLOSES = False


def test_setelah_unlock():
    """Kejadian nyata: ketukan pertama setelah membeli unlock selalu terbuang (41 dari 41)."""
    for makan in (True, False):
        s.new_game()
        s.EAT_AFTER_BUY = makan
        try:
            prof = s.profiled()
            r = tall_runner.TallRunner(s.make_bot(), NS(profile=prof, pano=s.GAME.map.copy()), None)
            s.GAME.off = r.offset = 1000
            s.GAME.coins = 1e9
            st, p = s.GAME.st[1], prof["stations"][1]
            st.update(x=41, y=1500, lvl=0)
            p.update(x=41, y=1500)
            r._work_on(p)                                   # membeli unlock
            assert st["lvl"] == 1
            n, t0 = s.GAME.taps["tap"], s.CLOCK.t
            pn = r._open(p)
            assert pn is not None and pn.kind == s.pr.FOOD
            assert s.GAME.taps["tap"] - n <= 1 and s.CLOCK.t - t0 < 0.6, (makan, s.CLOCK.t - t0)
        finally:
            s.EAT_AFTER_BUY = False


def _pindah(dialog, menu=lambda t: tall_runner.transition.READY):
    """Jalankan TransitionController dengan jam virtual. dialog(t, klik) dan menu(t) = isi layar."""
    tr = tall_runner.transition
    jam, klik = [0.0], []
    waktu = NS(monotonic=lambda: jam[0], sleep=lambda d: jam.__setitem__(0, jam[0] + d))
    tc = tr.TransitionController(NS(mouse_controller=NS(click=lambda x, y: klik.append((jam[0], x, y))),
                                    window_capture=None))
    tc._capture = lambda: jam.__setitem__(0, jam[0] + 0.03) or "gambar"
    tc._save = lambda *a: None
    tc._find_open_dialog = lambda img, strict=False: dialog(jam[0], klik)
    asli = tr.time, tr.read_menu
    tr.time, tr.read_menu = waktu, lambda img, kind: menu(jam[0])
    try:
        yield tc, jam, klik
    finally:
        tr.time, tr.read_menu = asli


def test_pindah_stage_cepat():
    """Dialog muncul di detik 5 sambil beranimasi dan sekali berkedip: Open tetap diketuk, tepat sekali."""
    def dialog(t, klik):
        if klik or t < 5 or 5.3 < t < 5.4:
            return None
        return 171, int(434 + max(0, 5.5 - t) * 80), "Open"
    for tc, jam, klik in _pindah(dialog, lambda t: tall_runner.transition.NO_MENU):
        assert tc._wait_arrival("renovate") == tall_runner.transition.DONE
        assert len(klik) == 1 and abs(klik[0][2] - 434) <= 3, klik
        assert jam[0] < 7.0, jam[0]


def test_dialog_tidak_tertutup():
    """Dialog yang tidak bereaksi pada ketukan pertama diketuk lagi, tidak dianggap sudah tertutup."""
    for tc, jam, klik in _pindah(lambda t, klik: None if len(klik) > 1 else (171, 434, "Open")):
        assert tc.dismiss_arrival_dialog(first_img="x", strict=False) is True
        assert len(klik) == 2, klik


def test_klik_renovate_tidak_bereaksi():
    """Kejadian nyata (Fish and Chips): klik pertama tidak bereaksi. Klik sekali lagi, jangan menyerah."""
    tr = tall_runner.transition
    for bereaksi in (True, False):
        klik = []
        def menu(t):
            return tr.NO_MENU if len(klik) and bereaksi else tr.READY
        def dialog(t, k):
            klik[:] = [c for c in k if c[2] != 434]
            return (171, 434, "Open") if klik and bereaksi and t > 5 and len(k) == len(klik) else None
        for tc, jam, k in _pindah(dialog, menu):
            asli = tc.mc.click
            tc.mc.click = lambda x, y: (asli(x, y), klik.append((0, x, y)))
            assert tc._wait_arrival("renovate") == (tr.DONE if bereaksi else tr.NOT_READY)
            assert len(k) == 2 and jam[0] < 8, (bereaksi, k, jam[0])     # ulang + Open / ulang + tutup menu


def test_menu_beranimasi():
    """Menu yang aktif langsung dipakai; yang terkunci ditunggu penuh supaya tidak salah baca."""
    tr = tall_runner.transition
    for buka, akhir, batas in ((0.5, tr.READY, 1.0), (0.5, tr.LOCKED, 1.5), (1.0, tr.READY, 1.5)):
        for tc, jam, _ in _pindah(lambda t, k: None, lambda t: akhir if t >= buka else tr.LOCKED):
            assert tc._opened_menu("renovate")[1] == akhir and jam[0] < batas, (buka, akhir, jam[0])


def test_lompat_saat_layar_diam():
    """Kejadian nyata (Mezze Bar): posisi melompat ke deretan meja yang mirip, lalu panel Salad dicatat
    sebagai Hummus MAX."""
    s.new_game()
    prof = s.profiled()
    r = tall_runner.TallRunner(s.make_bot(), NS(profile=prof, pano=s.GAME.map.copy()), None)
    a, b = prof["stations"][1], prof["stations"][2]
    s.GAME.off = r.offset = 1000
    s.GAME.st[1].update(x=41, y=1500, lvl=s.MAX_LEVEL)
    s.GAME.st[2].update(x=41, y=1643, lvl=0)
    a.update(x=41, y=1500, type="food")
    b.update(x=41, y=1643, type="food")
    img = s.GAME.frame()
    r._locate(img)
    r._proven = r.rec.pano
    st = tall_runner.st
    asli = st.locate, st.locate_near
    st.locate = lambda im, pano, near=None, tol=300: (None, 0) if near is not None else (1143, 99)
    st.locate_near = lambda *a, **k: (None, 0.0)
    try:
        r._locate(img)
        assert r.offset == 1000, r.offset           # layar diam: lompatan ditolak
    finally:
        st.locate, st.locate_near = asli
    s.GAME.open = s.GAME.st[1]                      # panel makanan a terbuka, tapi posisi terlanjur salah
    r.offset = 1143
    pn = r._panel_of(s.GAME.frame(), b)
    assert pn is not None and not r._is_own_panel(b, pn)
    assert abs(r.offset - 1000) <= 3 and b["id"] not in r.done, r.offset


def test_posisi_dari_panel():
    """Kejadian nyata (Italiano): dapur penuh tidak mirip peta. Posisi dihitung dari panel yang terbuka;
    tanpa panel, atau jika station-nya tidak masuk akal, tetap pulang ke puncak."""
    for buka, y_simpan, benar in ((True, 1500, True), (False, 1500, False), (True, 90, False)):
        s.new_game()
        prof = s.profiled()
        r = tall_runner.TallRunner(s.make_bot(), NS(profile=prof, pano=s.GAME.map.copy()), None)
        s.GAME.st[1].update(x=41, y=1500, lvl=s.MAX_LEVEL)
        prof["stations"][1].update(x=41, y=y_simpan, type="food", food=s.GAME.st[1]["food"])
        s.GAME.off, r.offset = 1000, 400
        s.GAME.open = s.GAME.st[1] if buka else None
        r.rec.pano = np.random.default_rng(0).integers(0, 255, r.rec.pano.shape, np.uint8)    # peta tidak cocok
        pulang = []
        r._home = lambda: pulang.append(1)
        r._save_miss = lambda p: None
        r._locate(s.GAME.frame())
        assert bool(pulang) is not benar, (buka, y_simpan)
        assert not benar or abs(r.offset - 1000) <= 3, r.offset


def test_peti_tidak_dibuka():
    """Peti bisa berisi chef tambahan: hanya dibuka jika TALL_OPEN_BOXES menyala."""
    asli = config.TALL_OPEN_BOXES
    try:
        for buka in (False, True):
            config.TALL_OPEN_BOXES = buka
            s.new_game()
            r = tall_runner.TallRunner(s.make_bot(), NS(profile=s.profiled(), pano=s.GAME.map.copy()), None)
            r._first, dibuka = False, []
            r._boxes = lambda img: dibuka.append(1)
            r._pick = lambda: r.points[0]
            r._work_on = lambda p: None
            r._step()
            assert bool(dibuka) is buka
    finally:
        config.TALL_OPEN_BOXES = asli


def test_dapur_dulu():
    """Stage 7: makanan bar pelayan hanya dikerjakan sampai dapur bisa dibuka, lalu diselesaikan terakhir."""
    asli = dict(tall_runner.mapping.WAITER_FOODS)
    tall_runner.mapping.WAITER_FOODS["Uji"] = tuple(s.FOODS[:1])
    try:
        s.new_game()
        rec = NS(profile=s.profiled(), pano=s.GAME.map.copy(), restaurant="Uji")
        r = tall_runner.TallRunner(s.make_bot(), rec, None)
        t0 = s.CLOCK.t
        while r.step() != tall_runner.ALL_MAXED:
            assert s.CLOCK.t - t0 < 1500, "tidak selesai"
        urut = [f for f, lv in s.GAME.log if lv == s.MAX_LEVEL]
        assert set(urut) == set(s.FOODS) and urut[-1] == s.FOODS[0], urut
        assert s.GAME.log[0][0] == s.FOODS[0], "koin awal harus dari bar pelayan"
        assert r.stats["fallbacks"] == r.stats["errors"] == 0, r.stats
    finally:
        tall_runner.mapping.WAITER_FOODS.clear()
        tall_runner.mapping.WAITER_FOODS.update(asli)


def test_batas_dapur():
    """Makanan bar pelayan berada di area pelayan, makanan chef di luarnya (cocok dengan profil asli)."""
    import json
    from profile_recorder import slug
    m = tall_runner.mapping
    assert set(m.WAITER_FOODS) <= set(m.SERVING_AREAS)
    for nama in m.SERVING_AREAS:
        prof = json.loads(Path("profiles", slug(nama) + ".json").read_text(encoding="utf-8"))
        makanan = {p["food"]: p for p in prof["stations"] if p.get("food")}
        assert set(m.WAITER_FOODS.get(nama, ())) <= set(makanan), nama
        for f, p in makanan.items():
            assert m.in_serving_area(nama, p["x"], p["y"]) is (f in m.WAITER_FOODS.get(nama, ())), (nama, f)


def test_peti_pelayan():
    """Stage 7: peti di area pelayan dibuka paling banyak dua kali, peti di dapur tidak pernah."""
    import cv2
    s.new_game()
    peti = cv2.imread(str(Path(config.ASSETS_DIR, "box4.png")))[:, :, :3]
    img = np.full((733, 342, 3), (190, 210, 220), np.uint8)
    h, w = peti.shape[:2]
    for x, y in ((100, 300), (200, 500), (10, 220)):        # pelayan, dapur, tertutup ikon kotak alat
        img[y:y + h, x:x + w] = peti
    klik = []
    bot = s.make_bot()
    r = tall_runner.TallRunner(bot, NS(profile=s.profiled(), pano=s.GAME.map.copy(), restaurant="The Fresh Kitchen"), None)
    r.offset, r._capture, r._locate = 800, lambda: img, lambda im: im
    r.mc = NS(click=lambda x, y: klik.append((x, y)), is_in_forbidden_zone=lambda x, y: False)
    for _ in range(4):
        r._waiter_crates()
    assert len(klik) == 2 and all(abs(x - 118) < 8 and 300 < y < 350 for x, y in klik), klik
    r.restaurant = "Cafe"                                   # bukan stage 7: tidak ada peti yang dibuka
    r._crate_taps.clear()
    r._waiter_crates()
    assert len(klik) == 2


def test_nama_makanan():
    cheese = ["Cheese", "Mozzarella", "Cottage Cheese", "Blue Cheese"]
    assert pr.match_food(["Level 1", "06", "Cheddar"], cheese) == "Cheese"
    assert pr.match_food(["Cottage Cheese"], cheese) == "Cottage Cheese"
    assert pr.match_food(["Cheddar"], ["Soda", "Burger"]) is None


def test_run_kedua():
    d = Path(tempfile.mkdtemp())
    coverage.DATA, coverage.REPORT, coverage.REPORT2 = d / "p.json", d / "a.md", d / "b.md"
    ok = dict(holds=5, errors=0, fallbacks=0, reasons=[], unread=0, known=3, maxed=1, missing=[])
    bad = {**ok, "fallbacks": 1, "reasons": ["x"]}
    look = lambda: {r["name"]: r["status"] for r in coverage.second_rows(coverage.load(), (1, 0))}
    visit = lambda city, tag, summary, fin: coverage.record(Progress(city, 2, stage_started_at=tag), summary, 60, fin)
    visit(1, "a", ok, False)
    assert look() == {}                                     # run pertama belum selesai
    visit(1, "a", ok, True)
    assert look() == {"Food Truck": "MENUNGGU"}
    visit(9, "b", ok, False)
    assert look() == {"Food Truck": "BERJALAN"}
    visit(9, "b", bad, True)
    assert look() == {"Food Truck": "CEK"}
    visit(15, "c", ok, True)                                # run ketiga tidak menghapus hasil run kedua
    assert look() == {"Food Truck": "CEK"}
    assert "| CEK | Food Truck | OK (San Francisco stage 3" in coverage.REPORT2.read_text(encoding="utf-8")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK", name)
