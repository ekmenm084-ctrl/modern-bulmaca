#!/usr/bin/env python3
"""
Işıl — Bağımsız Masaüstü Bulmaca Oyunu (Python / Tkinter)

Kurulum veya harici paket gerektirmez; standart Python 3 ile doğrudan çalışır:
    python isil_bulmaca.py
"""

from __future__ import annotations

import datetime
import json
import math
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from typing import Callable, Optional

try:
    import winsound
except ImportError:
    winsound = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Tema: Gece Feneri
# ---------------------------------------------------------------------------
THEME = {
    "bg": "#111a33",
    "bg_top": "#1c2a52",
    "card": "#202c52",
    "card_hover": "#283766",
    "card_disabled": "#17203e",
    "edge": "#141d3a",
    "border": "#2f3d6b",
    "ink": "#f3f5ff",
    "ink_dark": "#18233f",
    "mut": "#a3b0da",
    "lit": "#ffc857",
    "lit_hi": "#ffe09a",
    "lit_edge": "#b9852a",
    "lit_glow": "#5a4b39",
    "teal": "#5fd9c2",
    "teal_hi": "#a2f0e0",
    "teal_edge": "#2f917f",
    "teal_glow": "#25585f",
    "bad": "#c2536b",
    "bad_edge": "#7f2d3f",
    "white": "#ffffff",
}

CAT_ACCENTS = [
    "#ffc857",  # Artı
    "#5fd9c2",  # Çapraz
    "#ff8fa3",  # Hat
    "#b9a1ff",  # Üç renk
    "#7cc4ff",  # Karma
    "#ffc857",  # Kelime
]


# ---------------------------------------------------------------------------
# Oyun Verileri (isil-bulmaca.html ile birebir uyumlu)
# ---------------------------------------------------------------------------
NEED = 8
LEVELS_PER_CAT = 30
TOTAL_STARS = 540

CATS = [
    ("Artı", "Dokunduğun kare ve 4 komşusu değişir", 2),
    ("Çapraz", "Kare ve çapraz komşuları değişir", 2),
    ("Hat", "Tüm satır ve sütun değişir", 2),
    ("Üç renk", "Artı şekli; sönük, sarı, yeşil sırayla döner", 3),
    ("Karma", "Her karenin işareti kendi etkisini gösterir", 2),
    ("Kelime", "İpucunu oku, kelimeyi harf harf bul", 0),
]

WORDS = [
    ("ARI", "Bal yapan çalışkan böcek."),
    ("KAR", "Kışın gökten lapa lapa yağar."),
    ("GÖZ", "Dünyayı görmemizi sağlayan organ."),
    ("KEDİ", "Miyavlayan evcil dost."),
    ("ELMA", "Newton'un başına düştüğü anlatılan meyve."),
    ("SAAT", "Zamanın kaç olduğunu gösterir."),
    ("AYNA", "Baktığında sana seni gösterir."),
    ("BALIK", "Suda yaşar, solungaçla nefes alır."),
    ("GÜNEŞ", "Gündüzü aydınlatan yıldız."),
    ("KİTAP", "Sayfalarında dünyalar saklar."),
    ("DENİZ", "Dalgalı, tuzlu ve masmavi."),
    ("KALEM", "Kâğıtta iz bırakan yazı aracı."),
    ("ORMAN", "Ağaçların kalabalık evi."),
    ("ÇİLEK", "Çekirdekleri dışında olan kırmızı meyve."),
    ("KÖPRÜ", "İki yakayı birbirine bağlar."),
    ("BULUT", "Gökte süzülen yağmur taşıyıcısı."),
    ("FENER", "Karanlıkta elde taşınan ışık."),
    ("ZÜRAFA", "Uzun boynuyla yüksek yapraklara ulaşır."),
    ("PUSULA", "İbresi kuzeyi gösterir."),
    ("ŞEMSİYE", "Yağmurda başının üstünde açılır."),
    ("KELEBEK", "Tırtılken başlar, renkli kanatlarla uçar."),
    ("PENGUEN", "Uçamayan ama usta yüzen kuş."),
    ("ANAHTAR", "Kilidi açan küçük metal."),
    ("KARINCA", "Kendinden ağır yük taşıyan minik işçi."),
    ("YANARDAĞ", "Patlayınca lav püskürten dağ."),
    ("TELESKOP", "Uzaktaki yıldızları yakınlaştırır."),
    ("ASTRONOT", "Uzaya giden insan."),
    ("GÖKKUŞAĞI", "Yağmurdan sonra beliren yedi renkli yay."),
    ("KÜTÜPHANE", "Raflar dolusu kitabın sessiz evi."),
    ("KAPLUMBAĞA", "Evini sırtında taşıyan yavaş yürüyücü."),
]

QUESTS = [
    ("3 bölüm kazan", "w", 3, 2),
    ("7 yıldız topla", "s", 7, 3),
    ("İpucusuz ve geri almadan 2 bölüm kazan", "c", 2, 3),
]

TURKISH_UPPER_MAP = str.maketrans("iıöüçşğ", "İIÖÜÇŞĞ")


def tr_upper(text: str) -> str:
    return text.translate(TURKISH_UPPER_MAP).upper()


# ---------------------------------------------------------------------------
# Ses Motoru (Arka planda bloklamadan çalışır)
# ---------------------------------------------------------------------------
class SoundPlayer:
    def __init__(self) -> None:
        self._q: "queue.Queue[tuple[int, int]]" = queue.Queue(maxsize=12)
        if winsound is not None:
            t = threading.Thread(target=self._worker, daemon=True)
            t.start()

    def _worker(self) -> None:
        while True:
            freq, dur = self._q.get()
            try:
                f = max(37, min(32767, int(freq)))
                d = max(20, int(dur))
                winsound.Beep(f, d)  # type: ignore[union-attr]
            except Exception:
                pass

    def play(self, enabled: bool, freq: float, dur_sec: float = 0.08) -> None:
        if not enabled or winsound is None:
            return
        try:
            self._q.put_nowait((int(freq), int(dur_sec * 1000)))
        except queue.Full:
            pass


# ---------------------------------------------------------------------------
# Kayıt ve İlerleme Yönetimi
# ---------------------------------------------------------------------------
def _save_path() -> Path:
    try:
        p = Path.home() / ".isil_bulmaca_save.json"
        return p
    except Exception:
        return Path(__file__).with_name(".isil_bulmaca_save.json")


class GameState:
    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or _save_path()
        self.data: dict = {
            "lv": {},
            "hint": 5,
            "snd": 1,
            "streak": 0,
            "last": "",
            "win": 0,
            "best": 0,
            "day": None,
            "ach": {},
        }
        self.load()

    def load(self) -> None:
        try:
            if self.path.exists():
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self.data.update(loaded)
        except Exception:
            pass

    def save(self) -> None:
        try:
            self.path.write_text(
                json.dumps(self.data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    @staticmethod
    def _day_str(offset: int = 0) -> str:
        d = datetime.date.today() + datetime.timedelta(days=offset)
        return d.isoformat()

    def ensure_daily(self) -> None:
        today = self._day_str(0)
        day = self.data.get("day")
        if isinstance(day, dict) and day.get("d") == today:
            return
        yesterday = self._day_str(-1)
        if self.data.get("last") == yesterday:
            self.data["streak"] = int(self.data.get("streak", 0)) + 1
        else:
            self.data["streak"] = 1
        self.data["last"] = today
        self.data["day"] = {"d": today, "w": 0, "s": 0, "c": 0, "got": {}}
        self.data["hint"] = int(self.data.get("hint", 0)) + min(self.data["streak"], 5)
        self.save()

    def stars(self) -> int:
        return sum(int(x.get("s", 0)) for x in self.data["lv"].values())

    def score(self) -> int:
        return sum(int(x.get("p", 0)) for x in self.data["lv"].values())

    def count(self, c: int) -> int:
        prefix = f"{c}-"
        return sum(1 for k in self.data["lv"] if k.startswith(prefix))

    def cat_open(self, c: int) -> bool:
        return c == 0 or c == 5 or self.count(c - 1) >= NEED

    def achievements(self) -> list[tuple[str, str, bool]]:
        lv_len = len(self.data["lv"])
        st = self.stars()
        best = int(self.data.get("best", 0))
        streak = int(self.data.get("streak", 0))
        return [
            ("İlk ışık", "İlk bölümü bitir", lv_len >= 1),
            ("Isınma", "10 bölüm bitir", lv_len >= 10),
            ("Yarı yol", "75 bölüm bitir", lv_len >= 75),
            ("Aydınlanma", "180 bölüm bitir", lv_len >= 180),
            ("Yıldız avcısı", "100 yıldız topla", st >= 100),
            ("Kusursuz", "540 yıldız topla", st >= 540),
            ("Durdurulamaz", "Üst üste 10 bölüm kazan", best >= 10),
            ("Sadık oyuncu", "7 gün üst üste oyna", streak >= 7),
        ]

    def collect_rewards(self) -> list[str]:
        self.ensure_daily()
        out: list[str] = []
        day = self.data["day"]
        got = day.setdefault("got", {})
        for j, (title, key, target, bonus) in enumerate(QUESTS):
            sj = str(j)
            if not got.get(sj) and day.get(key, 0) >= target:
                got[sj] = 1
                self.data["hint"] += bonus
                out.append(f"Görev tamam: {title} (+{bonus} ipucu)")

        ach_map = self.data.setdefault("ach", {})
        for j, (title, _desc, reached) in enumerate(self.achievements()):
            sj = str(j)
            if not ach_map.get(sj) and reached:
                ach_map[sj] = 1
                self.data["hint"] += 2
                out.append(f"Başarım: {title} (+2 ipucu)")
        return out


# ---------------------------------------------------------------------------
# Seviye Üretici (HTML sürümüyle aynı deterministik PRNG)
# ---------------------------------------------------------------------------
def build_grid_level(c: int, i: int) -> dict:
    seed = (c + 1) * 7919 + i * 104729

    def rnd(m: int) -> int:
        nonlocal seed
        seed = (seed * 48271) % 2147483647
        return seed % m

    n = 3 if i < 8 else (4 if i < 19 else 5)
    k = CATS[c][2]
    total = n * n
    m = min(2 + (i // 3), total - 2)
    goal = 1 if (i % 4 == 3) else 0

    if c == 4:
        kind = [[0, 1, 4][rnd(3)] for _ in range(total)]
    elif c == 3:
        kind = [0] * total
    else:
        kind = [c] * total

    def hit(p: int) -> list[int]:
        r, q = divmod(p, n)
        t = kind[p]
        out: list[int] = []
        for j in range(total):
            jr, jq = divmod(j, n)
            a, b = abs(jr - r), abs(jq - q)
            if t == 0 and (a + b <= 1):
                out.append(j)
            elif t == 1 and (a == b and a <= 1):
                out.append(j)
            elif t == 2 and (a == 0 or b == 0):
                out.append(j)
            elif t == 4 and (a == 0 and b <= 1):
                out.append(j)
        return out

    tries = 0
    st: list[int] = []
    sol: list[int] = []
    while True:
        st = [goal] * total
        sol = [0] * total
        ids = list(range(total))
        for _ in range(m):
            p = ids.pop(rnd(len(ids)))
            v = 1 + rnd(k - 1)
            sol[p] = (k - v) % k
            for _ in range(v):
                for j in hit(p):
                    st[j] = (st[j] + 1) % k
        tries += 1
        if (not all(v == goal for v in st)) or tries >= 20:
            break

    par = sum(sol)
    limit = par + max(3, math.ceil(par / 2))
    time_limit = 20 + par * 6 if (i % 5 == 4) else 0

    return {
        "c": c,
        "i": i,
        "n": n,
        "k": k,
        "goal": goal,
        "kind": kind,
        "hit": hit,
        "st": st,
        "sol": sol,
        "par": par,
        "limit": limit,
        "time": time_limit,
    }


def build_word_level(i: int) -> dict:
    word, clue = WORDS[i]
    seed = i * 7919 + 13

    def rnd(m: int) -> int:
        nonlocal seed
        seed = (seed * 48271) % 2147483647
        return seed % m

    pool = "AEİKLMNRSTUY"
    letters = list(word)
    for _ in range(3):
        letters.append(pool[rnd(12)])
    for a in range(len(letters) - 1, 0, -1):
        b = rnd(a + 1)
        letters[a], letters[b] = letters[b], letters[a]

    return {
        "c": 5,
        "i": i,
        "w": word,
        "clue": clue,
        "L": letters,
        "pos": 0,
        "miss": 0,
        "used": 0,
        "over": False,
        "moves": 0,
        "left": 0,
        "time": 0,
    }


# ---------------------------------------------------------------------------
# Çizim Yardımcıları ve Özel Tkinter Bileşenleri
# ---------------------------------------------------------------------------
def draw_rounded_rect(
    canvas: tk.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    r: float = 14,
    **kwargs,
) -> int:
    r = max(0.0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    points = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=18, **kwargs)


def pick_font_family() -> str:
    if sys.platform == "win32":
        return "Segoe UI"
    if sys.platform == "darwin":
        return "SF Pro Rounded"
    return "DejaVu Sans"


FONT_FAMILY = pick_font_family()


class RoundedButton(tk.Canvas):
    """Gece feneri temasına uygun, 3B kenarlı yuvarlatılmış buton."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Optional[Callable[[], None]] = None,
        *,
        subtitle: str = "",
        primary: bool = False,
        disabled: bool = False,
        align: str = "center",
        height: int = 52,
        width: Optional[int] = None,
        radius: int = 16,
        font_size: int = 13,
        progress: Optional[float] = None,
        accent: str = THEME["lit"],
        bg_override: Optional[str] = None,
        edge_override: Optional[str] = None,
        fg_override: Optional[str] = None,
        sub_fg_override: Optional[str] = None,
    ) -> None:
        super().__init__(
            parent,
            height=height,
            width=width or 120,
            bg=THEME["bg"],
            highlightthickness=0,
            bd=0,
            cursor="arrow" if disabled else "hand2",
        )
        self._text = text
        self._subtitle = subtitle
        self._command = command
        self._primary = primary
        self._disabled = disabled
        self._align = align
        self._radius = radius
        self._font_size = font_size
        self._progress = progress
        self._accent = accent
        self._bg_override = bg_override
        self._edge_override = edge_override
        self._fg_override = fg_override
        self._sub_fg_override = sub_fg_override
        self._hovered = False
        self._pressed = False
        self._flash_color: Optional[str] = None

        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def set_text(self, text: str, subtitle: Optional[str] = None) -> None:
        self._text = text
        if subtitle is not None:
            self._subtitle = subtitle
        self.redraw()

    def set_disabled(self, disabled: bool) -> None:
        self._disabled = disabled
        self.configure(cursor="arrow" if disabled else "hand2")
        self.redraw()

    def flash_bad(self) -> None:
        self._flash_color = THEME["bad"]
        self.redraw()
        self.after(280, self._clear_flash)

    def _clear_flash(self) -> None:
        self._flash_color = None
        if self.winfo_exists():
            self.redraw()

    def _on_enter(self, _e: tk.Event) -> None:
        if not self._disabled:
            self._hovered = True
            self.redraw()

    def _on_leave(self, _e: tk.Event) -> None:
        self._hovered = False
        self._pressed = False
        self.redraw()

    def _on_press(self, _e: tk.Event) -> None:
        if not self._disabled:
            self._pressed = True
            self.redraw()

    def _on_release(self, e: tk.Event) -> None:
        if self._disabled:
            return
        was_pressed = self._pressed
        self._pressed = False
        self.redraw()
        if was_pressed and 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            if self._command:
                self._command()

    def redraw(self) -> None:
        self.delete("all")
        w = max(self.winfo_width(), 20)
        h = max(self.winfo_height(), 20)
        edge_h = 4
        dy = 3 if self._pressed else 0

        if self._flash_color:
            fill = self._flash_color
            edge = THEME["bad_edge"]
            fg = THEME["ink"]
            sub_fg = THEME["ink"]
        elif self._disabled:
            fill = THEME["card_disabled"]
            edge = THEME["edge"]
            fg = "#59648a"
            sub_fg = "#495378"
        elif self._primary:
            fill = THEME["lit_hi"] if self._hovered else THEME["lit"]
            edge = THEME["lit_edge"]
            fg = THEME["ink_dark"]
            sub_fg = "#4a3918"
        else:
            base = self._bg_override or THEME["card"]
            fill = THEME["card_hover"] if (self._hovered and not self._bg_override) else base
            edge = self._edge_override or THEME["edge"]
            fg = self._fg_override or THEME["ink"]
            sub_fg = self._sub_fg_override or THEME["mut"]

        # Alt gölge (3B kenar)
        draw_rounded_rect(
            self, 1, 1 + edge_h, w - 1, h - 1, r=self._radius, fill=edge, outline=""
        )
        # Ana yüzey
        top = 1 + dy
        bottom = h - 1 - edge_h + dy
        draw_rounded_rect(
            self, 1, top, w - 1, bottom, r=self._radius, fill=fill, outline=""
        )

        # Kategori ilerleme çubuğu (varsa)
        if self._progress is not None:
            bar_h = 4
            pad_x = 12
            by1 = bottom - bar_h - 3
            by2 = bottom - 3
            self.create_rectangle(
                pad_x, by1, w - pad_x, by2, fill="#2e3b63", outline=""
            )
            frac = max(0.0, min(1.0, self._progress))
            if frac > 0:
                self.create_rectangle(
                    pad_x,
                    by1,
                    pad_x + (w - 2 * pad_x) * frac,
                    by2,
                    fill=self._accent,
                    outline="",
                )

        # Metin
        cy = (top + bottom) / 2 - (3 if self._progress is not None else 0)
        if self._align == "left":
            tx = 16
            anchor = "w"
        else:
            tx = w / 2
            anchor = "center"

        if self._subtitle:
            self.create_text(
                tx,
                cy - 10,
                text=self._text,
                fill=fg,
                anchor=anchor,
                font=(FONT_FAMILY, self._font_size, "bold"),
            )
            self.create_text(
                tx,
                cy + 11,
                text=self._subtitle,
                fill=sub_fg,
                anchor=anchor,
                font=(FONT_FAMILY, max(9, self._font_size - 3)),
            )
        else:
            self.create_text(
                tx,
                cy,
                text=self._text,
                fill=fg,
                anchor=anchor,
                font=(FONT_FAMILY, self._font_size, "bold"),
            )


class LogoMark(tk.Canvas):
    """Ana menüdeki 3x3 ışıklı fener logosu."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(
            parent,
            width=102,
            height=102,
            bg=THEME["bg"],
            highlightthickness=0,
            bd=0,
        )
        size = 26
        gap = 7
        offset = 5
        lit_indices = {1, 3, 4, 5, 7}
        for idx in range(9):
            r, c = divmod(idx, 3)
            x1 = offset + c * (size + gap)
            y1 = offset + r * (size + gap)
            x2 = x1 + size
            y2 = y1 + size
            if idx in lit_indices:
                draw_rounded_rect(
                    self, x1 - 2, y1 - 2, x2 + 2, y2 + 2, r=9, fill=THEME["lit_glow"], outline=""
                )
                draw_rounded_rect(
                    self, x1, y1, x2, y2, r=8, fill=THEME["lit"], outline=""
                )
            else:
                draw_rounded_rect(
                    self, x1, y1, x2, y2, r=8, fill=THEME["card"], outline=""
                )


class PuzzleBoard(tk.Canvas):
    """3x3, 4x4 veya 5x5 kare bulmaca tahtası."""

    SYMBOLS = ["+", "×", "", "", "―"]

    def __init__(
        self,
        parent: tk.Widget,
        n: int,
        category: int,
        kind: list[int],
        on_tap: Callable[[int], None],
    ) -> None:
        super().__init__(
            parent,
            width=360,
            height=360,
            bg=THEME["bg"],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.n = n
        self.category = category
        self.kind = kind
        self.on_tap = on_tap
        self.states = [0] * (n * n)
        self.hint_idx: Optional[int] = None
        self.hover_idx: Optional[int] = None
        self.anim_set: set[int] = set()
        self.tile_rects: list[tuple[float, float, float, float]] = []

        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def update_board(
        self,
        states: list[int],
        flipped: Optional[list[int]] = None,
        hint_idx: Optional[int] = None,
    ) -> None:
        self.states = list(states)
        if hint_idx is not None:
            self.hint_idx = hint_idx
        elif flipped:
            # Oyuncu hamle yaptıysa ipucu vurgusunu temizle
            self.hint_idx = None

        if flipped:
            self.anim_set = set(flipped)
            self.redraw()
            self.after(140, self._end_anim)
        else:
            self.redraw()

    def set_hint(self, idx: int) -> None:
        self.hint_idx = idx
        self.redraw()

    def _end_anim(self) -> None:
        self.anim_set.clear()
        if self.winfo_exists():
            self.redraw()

    def _tile_at(self, x: int, y: int) -> Optional[int]:
        for idx, (x1, y1, x2, y2) in enumerate(self.tile_rects):
            if x1 <= x <= x2 and y1 <= y <= y2:
                return idx
        return None

    def _on_motion(self, e: tk.Event) -> None:
        idx = self._tile_at(e.x, e.y)
        if idx != self.hover_idx:
            self.hover_idx = idx
            self.redraw()

    def _on_leave(self, _e: tk.Event) -> None:
        if self.hover_idx is not None:
            self.hover_idx = None
            self.redraw()

    def _on_click(self, e: tk.Event) -> None:
        idx = self._tile_at(e.x, e.y)
        if idx is not None:
            self.on_tap(idx)

    def redraw(self) -> None:
        self.delete("all")
        w = max(self.winfo_width(), 200)
        h = max(self.winfo_height(), 200)
        side = min(w, h)
        pad = 8
        gap = 10 if self.n <= 4 else 8
        cell = (side - 2 * pad - gap * (self.n - 1)) / self.n
        ox = (w - side) / 2 + pad
        oy = (h - side) / 2 + pad
        rad = max(10.0, min(18.0, cell * 0.2))
        edge_h = 6 if self.n <= 4 else 5

        self.tile_rects = []
        for idx in range(self.n * self.n):
            r, c = divmod(idx, self.n)
            x1 = ox + c * (cell + gap)
            y1 = oy + r * (cell + gap)
            x2 = x1 + cell
            y2 = y1 + cell
            self.tile_rects.append((x1, y1, x2, y2))

            st = self.states[idx]
            anim_shrink = 4 if idx in self.anim_set else 0
            ax1 = x1 + anim_shrink
            ay1 = y1 + anim_shrink
            ax2 = x2 - anim_shrink
            ay2 = y2 - anim_shrink

            if st == 1:
                glow = THEME["lit_glow"]
                edge = THEME["lit_edge"]
                fill = THEME["lit_hi"] if idx == self.hover_idx else THEME["lit"]
                fg = THEME["ink_dark"]
            elif st == 2:
                glow = THEME["teal_glow"]
                edge = THEME["teal_edge"]
                fill = THEME["teal_hi"] if idx == self.hover_idx else THEME["teal"]
                fg = THEME["ink_dark"]
            else:
                glow = ""
                edge = THEME["edge"]
                fill = THEME["card_hover"] if idx == self.hover_idx else THEME["card"]
                fg = THEME["mut"]

            if glow:
                draw_rounded_rect(
                    self, ax1 - 3, ay1 - 3, ax2 + 3, ay2 + 3, r=rad + 3, fill=glow, outline=""
                )

            # Alt gölge
            draw_rounded_rect(
                self, ax1, ay1 + edge_h, ax2, ay2, r=rad, fill=edge, outline=""
            )
            # Kare yüzeyi
            draw_rounded_rect(
                self, ax1, ay1, ax2, ay2 - edge_h, r=rad, fill=fill, outline=""
            )

            # İpucu vurgusu
            if idx == self.hint_idx:
                draw_rounded_rect(
                    self,
                    ax1 + 4,
                    ay1 + 4,
                    ax2 - 4,
                    ay2 - edge_h - 4,
                    r=max(6.0, rad - 4),
                    fill="",
                    outline=THEME["white"],
                    width=4,
                )

            # Karma kategorisi sembolleri
            if self.category == 4:
                sym = self.SYMBOLS[self.kind[idx]]
                if sym:
                    fs = int(max(16, cell * 0.36))
                    self.create_text(
                        (ax1 + ax2) / 2,
                        (ay1 + ay2 - edge_h) / 2,
                        text=sym,
                        fill=fg,
                        font=(FONT_FAMILY, fs, "bold"),
                    )


class ScrollableFrame(tk.Frame):
    """Fare tekerleği destekli kaydırılabilir içerik alanı."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=THEME["bg"])
        self.canvas = tk.Canvas(
            self, bg=THEME["bg"], highlightthickness=0, bd=0
        )
        self.inner = tk.Frame(self.canvas, bg=THEME["bg"])
        self.win_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.pack(fill="both", expand=True)

        self.inner.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self.win_id, width=e.width),
        )
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_linux_up)
        self.canvas.bind_all("<Button-5>", self._on_linux_down)

    def _can_scroll(self) -> bool:
        bbox = self.canvas.bbox("all")
        if not bbox:
            return False
        return (bbox[3] - bbox[1]) > self.canvas.winfo_height()

    def _on_mousewheel(self, e: tk.Event) -> None:
        if self.winfo_exists() and self._can_scroll():
            self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")

    def _on_linux_up(self, _e: tk.Event) -> None:
        if self.winfo_exists() and self._can_scroll():
            self.canvas.yview_scroll(-1, "units")

    def _on_linux_down(self, _e: tk.Event) -> None:
        if self.winfo_exists() and self._can_scroll():
            self.canvas.yview_scroll(1, "units")


# ---------------------------------------------------------------------------
# Ana Uygulama
# ---------------------------------------------------------------------------
class IsilApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Işıl — Bulmaca")
        self.root.configure(bg=THEME["bg"])
        self.root.minsize(390, 660)

        # Pencereyi ekranın ortasında aç
        w, h = 450, 770
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2 - 20)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

        self.state = GameState()
        self.sound = SoundPlayer()
        self.token = 0
        self.timer_job: Optional[str] = None
        self.game: Optional[dict] = None
        self.back_action: Optional[Callable[[], None]] = None

        # Ana kapsayıcı
        self.container = tk.Frame(self.root, bg=THEME["bg"])
        self.container.pack(fill="both", expand=True, padx=18, pady=18)

        # Klavye kısayolları
        self.root.bind("<Escape>", self._on_escape)
        self.root.bind("<Control-z>", self._on_ctrl_z)
        self.root.bind("<Key>", self._on_key)

        self.show_menu()

    # -- Yardımcılar --
    def _clear_screen(self, back_action: Optional[Callable[[], None]] = None) -> None:
        if self.timer_job is not None:
            try:
                self.root.after_cancel(self.timer_job)
            except Exception:
                pass
            self.timer_job = None
        self.token += 1
        self.back_action = back_action
        self.game = None
        self.root.unbind_all("<MouseWheel>")
        self.root.unbind_all("<Button-4>")
        self.root.unbind_all("<Button-5>")
        for child in self.container.winfo_children():
            child.destroy()

    def _beep(self, freq: float, dur: float = 0.08, delay_ms: int = 0) -> None:
        enabled = bool(self.state.data.get("snd", 1))
        if not enabled:
            return
        if delay_ms <= 0:
            self.sound.play(True, freq, dur)
        else:
            self.root.after(delay_ms, lambda: self.sound.play(True, freq, dur))

    def _header(self, title: str, back_fn: Callable[[], None]) -> tk.Frame:
        row = tk.Frame(self.container, bg=THEME["bg"])
        row.pack(fill="x", pady=(0, 12))
        back_btn = RoundedButton(
            row, "‹", back_fn, width=48, height=44, radius=14, font_size=18
        )
        back_btn.pack(side="left", padx=(0, 12))
        lbl = tk.Label(
            row,
            text=title,
            bg=THEME["bg"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 20, "bold"),
            anchor="w",
        )
        lbl.pack(side="left", fill="x", expand=True)
        return row

    def _card_frame(
        self, parent: tk.Widget, *, done: bool = False, pady: tuple[int, int] = (0, 8)
    ) -> tk.Frame:
        outer = tk.Frame(
            parent,
            bg=THEME["teal"] if done else THEME["border"],
            highlightthickness=0,
            bd=0,
        )
        outer.pack(fill="x", pady=pady)
        pad_l = 4 if done else 1
        inner = tk.Frame(outer, bg=THEME["card"], padx=14, pady=10)
        inner.pack(fill="both", expand=True, padx=(pad_l, 1), pady=1)
        return inner

    # -- Klavye Kısayolları --
    def _on_escape(self, _e: tk.Event) -> None:
        if self.back_action:
            self.back_action()

    def _on_ctrl_z(self, _e: tk.Event) -> None:
        if self.game and self.game.get("c", -1) < 5:
            self._undo_grid()

    def _on_key(self, e: tk.Event) -> None:
        if not self.game or self.game.get("over"):
            return
        ch = e.char
        if not ch:
            return
        if self.game.get("c") == 5:
            up = tr_upper(ch)
            if up.isalpha():
                self._tap_word_char(up)
        else:
            low = ch.lower()
            if low == "h":
                self._hint_grid()
            elif low == "r":
                self.play_level(self.game["c"], self.game["i"])

    # ------------------------------------------------------------------
    # Ekran 1: Ana Menü
    # ------------------------------------------------------------------
    def show_menu(self) -> None:
        self.state.ensure_daily()
        self._clear_screen(back_action=None)

        top_spacer = tk.Frame(self.container, bg=THEME["bg"], height=26)
        top_spacer.pack()

        logo = LogoMark(self.container)
        logo.pack(pady=(6, 4))

        tk.Label(
            self.container,
            text="Işıl",
            bg=THEME["bg"],
            fg=THEME["lit"],
            font=(FONT_FAMILY, 42, "bold"),
        ).pack()

        tk.Label(
            self.container,
            text="Karelere dokun, tahtayı hedef renge getir.",
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 11),
        ).pack(pady=(2, 10))

        stats_txt = (
            f"★ {self.state.stars()} / {TOTAL_STARS}   •   Puan: {self.state.score()}\n"
            f"{self.state.data['streak']} günlük seri   •   {self.state.data['hint']} ipucu"
        )
        tk.Label(
            self.container,
            text=stats_txt,
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 11),
            justify="center",
        ).pack(pady=(0, 12))

        tk.Frame(self.container, bg=THEME["bg"]).pack(fill="both", expand=True)

        RoundedButton(
            self.container,
            "Oyna",
            self.resume_game,
            primary=True,
            height=56,
            font_size=15,
        ).pack(fill="x", pady=(0, 10))

        RoundedButton(
            self.container,
            "Kategoriler",
            self.show_categories,
            height=52,
        ).pack(fill="x", pady=(0, 10))

        RoundedButton(
            self.container,
            "Görevler ve başarımlar",
            self.show_tasks,
            height=52,
        ).pack(fill="x", pady=(0, 10))

        snd_label = "Ses: açık" if self.state.data.get("snd", 1) else "Ses: kapalı"
        RoundedButton(
            self.container,
            snd_label,
            self._toggle_sound,
            height=50,
        ).pack(fill="x")

    def _toggle_sound(self) -> None:
        self.state.data["snd"] = 0 if self.state.data.get("snd", 1) else 1
        self.state.save()
        if self.state.data["snd"]:
            self._beep(520, 0.07)
        self.show_menu()

    def resume_game(self) -> None:
        for c in range(4, -1, -1):
            if self.state.cat_open(c):
                for i in range(LEVELS_PER_CAT):
                    if f"{c}-{i}" not in self.state.data["lv"]:
                        self.play_level(c, i)
                        return
        self.show_categories()

    # ------------------------------------------------------------------
    # Ekran 2: Kategoriler
    # ------------------------------------------------------------------
    def show_categories(self) -> None:
        self._clear_screen(back_action=self.show_menu)
        self._header("Kategoriler", self.show_menu)

        scroll = ScrollableFrame(self.container)
        scroll.pack(fill="both", expand=True)

        for c, (name, desc, _k) in enumerate(CATS):
            is_open = self.state.cat_open(c)
            done_cnt = self.state.count(c)
            subtitle = desc if is_open else f"Önceki kategoride {NEED} bölüm bitir"
            btn = RoundedButton(
                scroll.inner,
                f"{name} ({done_cnt}/{LEVELS_PER_CAT})",
                command=(lambda idx=c: self.show_levels(idx)),
                subtitle=subtitle,
                disabled=not is_open,
                align="left",
                height=72,
                font_size=13,
                progress=done_cnt / LEVELS_PER_CAT,
                accent=CAT_ACCENTS[c],
            )
            btn.pack(fill="x", pady=(0, 10))

    # ------------------------------------------------------------------
    # Ekran 3: Bölüm Seçimi
    # ------------------------------------------------------------------
    def show_levels(self, c: int) -> None:
        self._clear_screen(back_action=self.show_categories)
        self._header(CATS[c][0], self.show_categories)

        scroll = ScrollableFrame(self.container)
        scroll.pack(fill="both", expand=True)

        grid = tk.Frame(scroll.inner, bg=THEME["bg"])
        grid.pack(fill="x", pady=(4, 8))
        for col in range(5):
            grid.columnconfigure(col, weight=1, uniform="lvcol")

        for i in range(LEVELS_PER_CAT):
            rec = self.state.data["lv"].get(f"{c}-{i}")
            unlocked = (i == 0) or (f"{c}-{i - 1}" in self.state.data["lv"])
            stars_txt = "★" * int(rec["s"]) if rec else ""
            btn = RoundedButton(
                grid,
                str(i + 1),
                command=(lambda cat=c, lv=i: self.play_level(cat, lv)),
                subtitle=stars_txt,
                disabled=not unlocked,
                height=62,
                radius=14,
                font_size=13,
                sub_fg_override=THEME["lit"] if stars_txt else None,
            )
            btn.grid(row=i // 5, column=i % 5, sticky="nsew", padx=4, pady=4)

    # ------------------------------------------------------------------
    # Ekran 4: Oynanış (Kare Bulmaca & Kelime)
    # ------------------------------------------------------------------
    def play_level(self, c: int, i: int) -> None:
        if c == 5:
            self.play_word(i)
            return

        level = build_grid_level(c, i)
        self._clear_screen(back_action=lambda: self.show_levels(c))
        self.game = {
            **level,
            "moves": 0,
            "hist": [],
            "used": 0,
            "over": False,
            "left": level["time"],
        }

        self._header(f"{CATS[c][0]} {i + 1}", lambda: self.show_levels(c))

        diff = ["Kolay", "Orta", "Zor", "Usta"][min(3, i // 8)]
        goal_txt = "sarı" if level["goal"] else "sönük"
        tk.Label(
            self.container,
            text=f"Hedef: tüm kareler {goal_txt}.  {diff} seviye.\n3 yıldız: en fazla {level['par']} hamle.",
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 10),
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        info_row = tk.Frame(self.container, bg=THEME["bg"])
        info_row.pack(fill="x", pady=(0, 6))
        self.mv_lbl = tk.Label(
            info_row,
            text="",
            bg=THEME["bg"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 11, "bold"),
            anchor="w",
        )
        self.mv_lbl.pack(side="left")
        self.tm_lbl = tk.Label(
            info_row,
            text="",
            bg=THEME["bg"],
            fg=THEME["lit"],
            font=(FONT_FAMILY, 11, "bold"),
            anchor="e",
        )
        self.tm_lbl.pack(side="right")

        board_wrap = tk.Frame(self.container, bg=THEME["bg"])
        board_wrap.pack(fill="both", expand=True, pady=6)
        self.board = PuzzleBoard(
            board_wrap,
            n=level["n"],
            category=c,
            kind=level["kind"],
            on_tap=self._tap_grid,
        )
        self.board.pack(fill="both", expand=True)

        tk.Label(
            self.container,
            text=f"{CATS[c][1]}.",
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 10),
            justify="center",
        ).pack(fill="x", pady=(4, 10))

        ctrl_row = tk.Frame(self.container, bg=THEME["bg"])
        ctrl_row.pack(fill="x")
        for col in range(3):
            ctrl_row.columnconfigure(col, weight=1, uniform="ctrl")

        RoundedButton(
            ctrl_row, "Geri al", self._undo_grid, height=48, font_size=11
        ).grid(row=0, column=0, sticky="ew", padx=(0, 5))

        self.hint_btn = RoundedButton(
            ctrl_row,
            f"İpucu ({self.state.data['hint']})",
            self._hint_grid,
            height=48,
            font_size=11,
        )
        self.hint_btn.grid(row=0, column=1, sticky="ew", padx=5)

        RoundedButton(
            ctrl_row,
            "Yenile",
            lambda: self.play_level(c, i),
            height=48,
            font_size=11,
        ).grid(row=0, column=2, sticky="ew", padx=(5, 0))

        self._draw_grid()
        if level["time"]:
            self._tick_timer(self.token)

    def _tick_timer(self, my_token: int) -> None:
        if my_token != self.token or not self.game or self.game["over"]:
            return
        self.timer_job = self.root.after(1000, lambda: self._on_timer(my_token))

    def _on_timer(self, my_token: int) -> None:
        if my_token != self.token or not self.game or self.game["over"]:
            return
        self.game["left"] -= 1
        self._draw_grid()
        if self.game["left"] <= 0:
            self._end_game(False)
        else:
            self._tick_timer(my_token)

    def _draw_grid(self, flipped: Optional[list[int]] = None) -> None:
        if not self.game:
            return
        g = self.game
        self.board.update_board(g["st"], flipped=flipped)
        self.mv_lbl.configure(text=f"Kalan hamle: {g['limit'] - g['moves']}")
        self.tm_lbl.configure(text=f"Süre: {g['left']} sn" if g["time"] else "")

    def _apply_grid(self, p: int, v: int) -> None:
        assert self.game is not None
        g = self.game
        affected = g["hit"](p)
        for j in affected:
            g["st"][j] = (g["st"][j] + v) % g["k"]
        g["sol"][p] = (g["sol"][p] + g["k"] - v) % g["k"]
        self._draw_grid(flipped=affected)

    def _tap_grid(self, p: int) -> None:
        if not self.game or self.game["over"]:
            return
        g = self.game
        g["moves"] += 1
        g["hist"].append(p)
        self._apply_grid(p, 1)
        self._beep(300 + p * 18, 0.07)
        if all(v == g["goal"] for v in g["st"]):
            self._end_game(True)
        elif g["moves"] >= g["limit"]:
            self._end_game(False)

    def _undo_grid(self) -> None:
        if not self.game or self.game["over"] or not self.game["hist"]:
            return
        g = self.game
        g["used"] = 1
        g["moves"] -= 1
        self._apply_grid(g["hist"].pop(), g["k"] - 1)
        self._beep(220, 0.07)

    def _hint_grid(self) -> None:
        if not self.game or self.game["over"]:
            return
        g = self.game
        p = next((idx for idx, val in enumerate(g["sol"]) if val), -1)
        if p < 0 or self.state.data["hint"] <= 0:
            return
        if self.board.hint_idx == p:
            return
        self.state.data["hint"] -= 1
        g["used"] = 1
        self.state.save()
        self.board.set_hint(p)
        self.hint_btn.set_text(f"İpucu ({self.state.data['hint']})")
        self._beep(880, 0.08)

    # ------------------------------------------------------------------
    # Kelime Modu
    # ------------------------------------------------------------------
    def play_word(self, i: int) -> None:
        g = build_word_level(i)
        self._clear_screen(back_action=lambda: self.show_levels(5))
        self.game = g

        self._header(f"Kelime {i + 1}", lambda: self.show_levels(5))

        clue_card = self._card_frame(self.container, pady=(0, 8))
        tk.Label(
            clue_card,
            text=g["clue"],
            bg=THEME["card"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 12),
            wraplength=360,
            justify="left",
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            self.container,
            text=f"{len(g['w'])} harf. Harfleri sırayla seç. 4. hatada bölüm biter.",
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 10),
            anchor="w",
        ).pack(fill="x", pady=(0, 12))

        # Cevap harf kutuları
        ans_wrap = tk.Frame(self.container, bg=THEME["bg"])
        ans_wrap.pack(fill="both", expand=True)
        ans_inner = tk.Frame(ans_wrap, bg=THEME["bg"])
        ans_inner.place(relx=0.5, rely=0.5, anchor="center")

        self.ans_labels: list[tk.Label] = []
        slot_w = 34 if len(g["w"]) <= 8 else 28
        for _ in g["w"]:
            slot = tk.Frame(ans_inner, bg=THEME["lit"], width=slot_w, height=46)
            slot.pack(side="left", padx=3)
            slot.pack_propagate(False)
            lbl = tk.Label(
                slot,
                text="",
                bg=THEME["bg"],
                fg=THEME["ink"],
                font=(FONT_FAMILY, 17 if len(g["w"]) <= 8 else 14, "bold"),
            )
            lbl.pack(fill="both", expand=True, pady=(0, 3))
            self.ans_labels.append(lbl)

        self.lives_lbl = tk.Label(
            self.container,
            text="",
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 11, "bold"),
        )
        self.lives_lbl.pack(pady=(6, 12))

        # Harf tuşları (5 sütun)
        keys_frame = tk.Frame(self.container, bg=THEME["bg"])
        keys_frame.pack(fill="x", pady=(0, 12))
        for col in range(5):
            keys_frame.columnconfigure(col, weight=1, uniform="kcol")

        self.word_btns: list[RoundedButton] = []
        self.word_used: list[bool] = [False] * len(g["L"])
        for j, ch in enumerate(g["L"]):
            btn = RoundedButton(
                keys_frame,
                ch,
                command=(lambda idx=j: self._tap_word_btn(idx)),
                height=54,
                radius=14,
                font_size=15,
            )
            btn.grid(row=j // 5, column=j % 5, sticky="nsew", padx=4, pady=4)
            self.word_btns.append(btn)

        ctrl_row = tk.Frame(self.container, bg=THEME["bg"])
        ctrl_row.pack(fill="x")
        ctrl_row.columnconfigure(0, weight=1, uniform="wc")
        ctrl_row.columnconfigure(1, weight=1, uniform="wc")

        self.word_hint_btn = RoundedButton(
            ctrl_row,
            f"Harf aç ({self.state.data['hint']})",
            self._hint_word,
            height=48,
            font_size=11,
        )
        self.word_hint_btn.grid(row=0, column=0, sticky="ew", padx=(0, 5))

        RoundedButton(
            ctrl_row,
            "Yenile",
            lambda: self.play_word(i),
            height=48,
            font_size=11,
        ).grid(row=0, column=1, sticky="ew", padx=(5, 0))

        self._draw_word()

    def _draw_word(self) -> None:
        if not self.game:
            return
        g = self.game
        for idx, lbl in enumerate(self.ans_labels):
            lbl.configure(text=g["w"][idx] if idx < g["pos"] else "")
        self.lives_lbl.configure(
            text=f"Kalan hata hakkı: {max(0, 3 - g['miss'])}"
        )

    def _tap_word_char(self, ch: str) -> None:
        if not self.game or self.game["over"]:
            return
        g = self.game
        for j, letter in enumerate(g["L"]):
            if not self.word_used[j] and letter == ch:
                self._tap_word_btn(j)
                return

    def _tap_word_btn(self, j: int) -> None:
        if not self.game or self.game["over"] or self.word_used[j]:
            return
        g = self.game
        if g["L"][j] == g["w"][g["pos"]]:
            self.word_used[j] = True
            self.word_btns[j].set_disabled(True)
            g["pos"] += 1
            self._beep(400 + g["pos"] * 50, 0.07)
            self._draw_word()
            if g["pos"] == len(g["w"]):
                self._end_game(True)
        else:
            g["miss"] += 1
            self._beep(160, 0.1)
            self.word_btns[j].flash_bad()
            self._draw_word()
            if g["miss"] > 3:
                self._end_game(False)

    def _hint_word(self) -> None:
        if not self.game or self.game["over"] or self.state.data["hint"] <= 0:
            return
        g = self.game
        target = g["w"][g["pos"]]
        j = next(
            (k for k, ch in enumerate(g["L"]) if not self.word_used[k] and ch == target),
            -1,
        )
        if j < 0:
            return
        self.state.data["hint"] -= 1
        g["used"] = 1
        self.state.save()
        self.word_hint_btn.set_text(f"Harf aç ({self.state.data['hint']})")
        self._tap_word_btn(j)

    # ------------------------------------------------------------------
    # Bölüm Sonu & Sonuç Ekranı
    # ------------------------------------------------------------------
    def _end_game(self, won: bool) -> None:
        assert self.game is not None
        g = self.game
        g["over"] = True
        if self.timer_job is not None:
            try:
                self.root.after_cancel(self.timer_job)
            except Exception:
                pass
            self.timer_job = None

        self.state.ensure_daily()
        my_token = self.token
        stars_earned = 0
        points_earned = 0
        messages: list[str] = []
        is_word = "w" in g

        if won:
            if is_word:
                stars_earned = min(
                    2 if g["used"] else 3,
                    2 if g["miss"] else 3,
                    1 if g["miss"] > 2 else 3,
                )
            else:
                if g["moves"] <= g["par"]:
                    stars_earned = 3
                elif g["moves"] <= g["par"] + 2:
                    stars_earned = 2
                else:
                    stars_earned = 1

            self.state.data["win"] = int(self.state.data.get("win", 0)) + 1
            self.state.data["best"] = max(
                int(self.state.data.get("best", 0)), self.state.data["win"]
            )

            bonus_part = (
                len(g["w"]) * 10
                if is_word
                else (g["limit"] - g["moves"]) * 10 + (g["left"] * 5 if g["time"] else 0)
            )
            points_earned = (
                stars_earned * 100
                + bonus_part
                + min(self.state.data["win"], 10) * 20
            )

            key = f"{g['c']}-{g['i']}"
            old = self.state.data["lv"].get(key, {"s": 0, "p": 0})
            self.state.data["lv"][key] = {
                "s": max(int(old.get("s", 0)), stars_earned),
                "p": max(int(old.get("p", 0)), points_earned),
            }

            day = self.state.data["day"]
            day["w"] += 1
            day["s"] += stars_earned
            if not g["used"]:
                day["c"] += 1

            messages = self.state.collect_rewards()
            for idx, freq in enumerate((523, 659, 784, 1047)):
                self._beep(freq, 0.16, delay_ms=idx * 90)
        else:
            self.state.data["win"] = 0
            self._beep(160, 0.28)

        self.state.save()
        snapshot = dict(g)
        self.root.after(
            520,
            lambda: self._show_result(
                my_token, snapshot, won, stars_earned, points_earned, messages
            ),
        )

    def _show_result(
        self,
        expected_token: int,
        g: dict,
        won: bool,
        stars_earned: int,
        points_earned: int,
        messages: list[str],
    ) -> None:
        if expected_token != self.token:
            return
        c, i = g["c"], g["i"]
        is_word = "w" in g
        self._clear_screen(back_action=lambda: self.show_levels(c))

        tk.Frame(self.container, bg=THEME["bg"]).pack(fill="both", expand=True)

        if won:
            heading = "Bölüm tamam"
        elif is_word:
            heading = "Hakların bitti"
        elif g["time"] and g["left"] <= 0:
            heading = "Süre doldu"
        else:
            heading = "Hamle bitti"

        tk.Label(
            self.container,
            text=heading,
            bg=THEME["bg"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 24, "bold"),
        ).pack(pady=(0, 8))

        if won:
            star_str = " ".join("★" if j < stars_earned else "☆" for j in range(3))
            tk.Label(
                self.container,
                text=star_str,
                bg=THEME["bg"],
                fg=THEME["lit"],
                font=(FONT_FAMILY, 40, "bold"),
            ).pack(pady=(0, 8))

            detail = (
                f"{g['w']}, {g['miss']} hata"
                if is_word
                else f"{g['moves']} hamle"
            )
            tk.Label(
                self.container,
                text=f"{detail}, {points_earned} puan\nKazanma serisi: {self.state.data['win']}",
                bg=THEME["bg"],
                fg=THEME["mut"],
                font=(FONT_FAMILY, 11),
                justify="center",
            ).pack(pady=(0, 12))

            for msg in messages:
                card = self._card_frame(self.container, done=True, pady=(0, 8))
                tk.Label(
                    card,
                    text=msg,
                    bg=THEME["card"],
                    fg=THEME["ink"],
                    font=(FONT_FAMILY, 10, "bold"),
                    anchor="w",
                    wraplength=360,
                    justify="left",
                ).pack(fill="x")
        else:
            tip = (
                "İpucu cümlesini tekrar oku ve bir daha dene."
                if is_word
                else "Kenar ve köşelerden başlayıp kalan deseni oku."
            )
            tk.Label(
                self.container,
                text=tip,
                bg=THEME["bg"],
                fg=THEME["mut"],
                font=(FONT_FAMILY, 11),
                wraplength=360,
                justify="center",
            ).pack(pady=(0, 12))

        tk.Frame(self.container, bg=THEME["bg"]).pack(fill="both", expand=True)

        if won:
            if i < LEVELS_PER_CAT - 1:
                next_fn: Callable[[], None] = lambda: self.play_level(c, i + 1)
            elif c < 5 and self.state.cat_open(c + 1):
                next_fn = lambda: self.play_level(c + 1, 0)
            else:
                next_fn = self.show_categories

            RoundedButton(
                self.container,
                "Sonraki bölüm",
                next_fn,
                primary=True,
                height=54,
                font_size=14,
            ).pack(fill="x", pady=(0, 10))

        RoundedButton(
            self.container,
            "Tekrar oyna",
            lambda: self.play_level(c, i),
            primary=not won,
            height=52,
        ).pack(fill="x", pady=(0, 10))

        RoundedButton(
            self.container,
            "Bölümler",
            lambda: self.show_levels(c),
            height=50,
        ).pack(fill="x")

    # ------------------------------------------------------------------
    # Ekran 5: Görevler ve Başarımlar
    # ------------------------------------------------------------------
    def show_tasks(self) -> None:
        self.state.ensure_daily()
        self.state.collect_rewards()
        self.state.save()
        self._clear_screen(back_action=self.show_menu)
        self._header("Görevler", self.show_menu)

        scroll = ScrollableFrame(self.container)
        scroll.pack(fill="both", expand=True)

        day = self.state.data["day"]
        got = day.get("got", {})
        for j, (title, key, target, bonus) in enumerate(QUESTS):
            done = bool(got.get(str(j)))
            card = self._card_frame(scroll.inner, done=done)
            tk.Label(
                card,
                text=title + (" ✓" if done else ""),
                bg=THEME["card"],
                fg=THEME["ink"],
                font=(FONT_FAMILY, 11, "bold"),
                anchor="w",
            ).pack(fill="x")
            prog = min(int(day.get(key, 0)), target)
            tk.Label(
                card,
                text=f"{prog}/{target}, ödül {bonus} ipucu",
                bg=THEME["card"],
                fg=THEME["mut"],
                font=(FONT_FAMILY, 10),
                anchor="w",
            ).pack(fill="x", pady=(2, 0))

        tk.Label(
            scroll.inner,
            text="Başarımlar",
            bg=THEME["bg"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 17, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(14, 8))

        ach_map = self.state.data.get("ach", {})
        for j, (title, desc, _reached) in enumerate(self.state.achievements()):
            done = bool(ach_map.get(str(j)))
            card = self._card_frame(scroll.inner, done=done)
            tk.Label(
                card,
                text=title + (" ✓" if done else ""),
                bg=THEME["card"],
                fg=THEME["ink"],
                font=(FONT_FAMILY, 11, "bold"),
                anchor="w",
            ).pack(fill="x")
            tk.Label(
                card,
                text=desc,
                bg=THEME["card"],
                fg=THEME["mut"],
                font=(FONT_FAMILY, 10),
                anchor="w",
            ).pack(fill="x", pady=(2, 0))


def _enable_windows_dpi() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def main() -> None:
    _enable_windows_dpi()
    root = tk.Tk()
    IsilApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
