
# -*- coding: utf-8 -*-
# ============================================================
# نکسوز ۱ - دستیار آفلاین فارسی
# مناسب اندروید و پایدروید
# نسخه یکپارچه
# ============================================================

import os
import re
import ast
import glob
import sqlite3
import operator
import datetime
import traceback
import hmac

from functools import lru_cache

from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.core.text import LabelBase
from kivy.resources import resource_find
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.widget import Widget


# ============================================================
# تنظیمات
# ============================================================

APP_NAME = "نکسوز ۱"
APP_VERSION = "۱"

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "nexus1_clean.db")

MAX_MESSAGE = 6000
MAX_TRAINING = 2_000_000
MAX_CHUNK = 10000

PRIVATE_CODE = "13232313"

Window.clearcolor = (0.025, 0.035, 0.065, 1)
Window.softinput_mode = "below_target"

BG = (0.025, 0.035, 0.065, 1)
PANEL = (0.055, 0.075, 0.125, 1)
PANEL2 = (0.085, 0.110, 0.175, 1)

USER_COLOR = (0.10, 0.25, 0.43, 1)
BOT_COLOR = (0.075, 0.105, 0.17, 1)

BLUE = (0.12, 0.40, 0.85, 1)
BLUE_DARK = (0.12, 0.23, 0.43, 1)

GREEN = (0.15, 0.72, 0.53, 1)
RED = (0.78, 0.25, 0.30, 1)

WHITE = (0.95, 0.97, 1, 1)
MUTED = (0.62, 0.69, 0.80, 1)


# ============================================================
# پشتیبانی فارسی و انتخاب فونت
# ============================================================

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    RTL_AVAILABLE = True
except Exception:
    arabic_reshaper = None
    get_display = None
    RTL_AVAILABLE = False

try:
    from fontTools.ttLib import TTFont
    FONTTOOLS_AVAILABLE = True
except Exception:
    TTFont = None
    FONTTOOLS_AVAILABLE = False


FONT_DIR = os.path.join(APP_DIR, "fonts")
os.makedirs(FONT_DIR, exist_ok=True)

FONT_NAME = "Roboto"
FONT_PATH = None
FONT_OK = False

FONT_FOLDERS = [
    FONT_DIR,
    "/system/fonts",
    "/system/product/fonts",
    "/system_ext/fonts",
    "/product/fonts",
    "/vendor/fonts",
]

FONT_NAMES = [
    "Vazirmatn-Regular.ttf",
    "Vazir.ttf",
    "NotoSansArabicUI-Regular.ttf",
    "NotoSansArabic-Regular.ttf",
    "NotoSansArabic-VF.ttf",
    "NotoNaskhArabicUI-Regular.ttf",
    "NotoNaskhArabic-Regular.ttf",
    "NotoNaskhArabic-VF.ttf",
    "DroidNaskh-Regular.ttf",
    "Roboto-Regular.ttf",
]

REQUIRED_GLYPHS = (
    "ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    "0123456789"
    "۰۱۲۳۴۵۶۷۸۹"
)


def font_supports(path):
    if not FONTTOOLS_AVAILABLE:
        return None

    try:
        font = TTFont(path, lazy=True)
        available = set()

        for table in font["cmap"].tables:
            available.update(table.cmap.keys())

        font.close()

        return all(
            ord(char) in available
            for char in REQUIRED_GLYPHS
        )

    except Exception:
        return False


def find_font_candidates():
    found = []
    seen = set()

    # ابتدا نام‌های شناخته‌شده
    for folder in FONT_FOLDERS:
        for name in FONT_NAMES:
            path = os.path.join(folder, name)

            if os.path.isfile(path):
                real = os.path.realpath(path)

                if real not in seen:
                    seen.add(real)
                    found.append(real)

    # سپس تمام فونت‌های مناسب در پوشه برنامه
    patterns = [
        "*.ttf",
        "*.otf",
        "*Arabic*.ttf",
        "*Arabic*.otf",
        "*Naskh*.ttf",
        "*Naskh*.otf",
        "*Persian*.ttf",
        "*Persian*.otf",
        "*Vazir*.ttf",
        "*Vazir*.otf",
    ]

    for folder in FONT_FOLDERS:
        if not os.path.isdir(folder):
            continue

        for pattern in patterns:
            try:
                for path in glob.glob(
                    os.path.join(folder, pattern)
                ):
                    real = os.path.realpath(path)

                    if real not in seen and os.path.isfile(real):
                        seen.add(real)
                        found.append(real)
            except Exception:
                pass

    return found


def choose_font():
    global FONT_NAME, FONT_PATH, FONT_OK

    candidates = find_font_candidates()

    # انتخاب فونتی که حروف فارسی و انگلیسی را دارد
    for path in candidates:
        try:
            support = font_supports(path)

            if support is False:
                continue

            LabelBase.register(
                name="NexusPersian",
                fn_regular=path
            )

            FONT_NAME = "NexusPersian"
            FONT_PATH = path
            FONT_OK = True

            return True

        except Exception:
            continue

    # فونت‌های جایگزین
    fallback_candidates = [
        "/system/fonts/NotoSansArabicUI-Regular.ttf",
        "/system/fonts/NotoSansArabic-Regular.ttf",
        "/system/fonts/NotoNaskhArabicUI-Regular.ttf",
        "/system/fonts/NotoNaskhArabic-Regular.ttf",
        "/system/fonts/Roboto-Regular.ttf",
        resource_find("data/fonts/Roboto-Regular.ttf"),
    ]

    for path in fallback_candidates:
        if not path or not os.path.isfile(path):
            continue

        try:
            LabelBase.register(
                name="NexusFallback",
                fn_regular=path
            )

            FONT_NAME = "NexusFallback"
            FONT_PATH = path
            FONT_OK = False

            return False

        except Exception:
            continue

    FONT_NAME = "Roboto"
    FONT_PATH = None
    FONT_OK = False

    return False


choose_font()


@lru_cache(maxsize=4096)
def display_text(value):
    value = str(value)

    if not RTL_AVAILABLE:
        return value

    try:
        return get_display(
            arabic_reshaper.reshape(value)
        )
    except Exception:
        return value


DIGIT_TABLE = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789"
)


def normalize(value):
    value = str(value).translate(DIGIT_TABLE).strip().lower()

    replacements = {
        "ي": "ی",
        "ى": "ی",
        "ك": "ک",
        "ۀ": "ه",
        "ة": "ه",
        "أ": "ا",
        "إ": "ا",
        "ؤ": "و",
        "‌": " ",
        "ـ": "",
        "×": "*",
        "÷": "/",
        "−": "-",
    }

    for old, new in replacements.items():
        value = value.replace(old, new)

    return re.sub(r"\s+", " ", value).strip()


# ============================================================
# پایگاه داده
# ============================================================

def db_connect():
    db = sqlite3.connect(DB_PATH, timeout=20)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def initialize_database():
    db = db_connect()

    db.executescript("""
    CREATE TABLE IF NOT EXISTS knowledge (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        content TEXT NOT NULL,
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS suggestions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        content TEXT NOT NULL,
        created_at TEXT NOT NULL,
        status TEXT DEFAULT 'جدید'
    );

    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );

    CREATE INDEX IF NOT EXISTS idx_knowledge_topic
    ON knowledge(topic);
    """)

    db.commit()
    db.close()


def save_message(role, content):
    db = db_connect()

    db.execute(
        """
        INSERT INTO messages(role,content,created_at)
        VALUES(?,?,?)
        """,
        (
            role,
            str(content)[:MAX_MESSAGE],
            str(datetime.datetime.now())
        )
    )

    db.commit()
    db.close()


def save_note(content):
    content = str(content).strip()

    if not content:
        return "متن یادداشت خالی است."

    db = db_connect()

    db.execute(
        """
        INSERT INTO notes(content,created_at)
        VALUES(?,?)
        """,
        (content, str(datetime.datetime.now()))
    )

    db.commit()
    db.close()

    return "یادداشت ذخیره شد."


def get_notes():
    db = db_connect()

    rows = db.execute(
        """
        SELECT content,created_at
        FROM notes
        ORDER BY id DESC
        LIMIT 50
        """
    ).fetchall()

    db.close()

    if not rows:
        return "هنوز یادداشتی ذخیره نشده است."

    return "\n\n".join(
        "• " + row["content"]
        for row in rows
    )


def save_suggestion(content):
    content = str(content).strip()

    if not content:
        return "متن پیشنهاد خالی است."

    if len(content) > 4000:
        return "متن پیشنهاد بیش از اندازه طولانی است."

    db = db_connect()

    db.execute(
        """
        INSERT INTO suggestions(content,created_at)
        VALUES(?,?)
        """,
        (content, str(datetime.datetime.now()))
    )

    db.commit()
    db.close()

    return "پیشنهاد در همین دستگاه ذخیره شد. ممنون از بازخوردت."


# ============================================================
# آموزش دانش
# ============================================================

def add_knowledge(topic, content):
    topic = str(topic).strip()[:250]
    content = str(content).strip()

    if not topic or not content:
        return 0

    db = db_connect()

    db.execute(
        """
        INSERT INTO knowledge(topic,content,created_at)
        VALUES(?,?,?)
        """,
        (topic, content, str(datetime.datetime.now()))
    )

    db.commit()
    db.close()

    return 1


def split_training_text(text):
    text = str(text).replace("\r\n", "\n")
    text = text.replace("\r", "\n").strip()

    if not text:
        return []

    return [
        item.strip()
        for item in re.split(r"\n\s*\n+", text)
        if item.strip()
    ]


def bulk_learn(default_topic, text):
    text = str(text).strip()

    if not text:
        return "متن آموزشی خالی است."

    if len(text) > MAX_TRAINING:
        return "متن از سقف مجاز این نسخه بیشتر است."

    blocks = split_training_text(text)

    if not blocks:
        return "متن قابل ذخیره پیدا نشد."

    db = db_connect()
    now = str(datetime.datetime.now())
    saved = 0

    try:
        for block in blocks:
            topic = str(default_topic).strip() or "آموزش عمومی"

            match = re.match(
                r"^(?:موضوع|عنوان)\s*[:：]\s*(.+?)\s*\n+",
                block,
                flags=re.I
            )

            if match:
                topic = match.group(1).strip()[:250] or topic
                block = block[match.end():].strip()

            if not block:
                continue

            for start in range(0, len(block), MAX_CHUNK):
                piece = block[start:start + MAX_CHUNK].strip()

                if piece:
                    db.execute(
                        """
                        INSERT INTO knowledge(topic,content,created_at)
                        VALUES(?,?,?)
                        """,
                        (topic, piece, now)
                    )
                    saved += 1

        db.commit()

    except Exception:
        db.rollback()
        db.close()
        raise

    db.close()

    return "آموزش ذخیره شد. تعداد بخش‌های ثبت‌شده: " + str(saved)


def get_knowledge_list():
    db = db_connect()

    rows = db.execute(
        """
        SELECT topic,COUNT(*) AS amount
        FROM knowledge
        GROUP BY topic
        ORDER BY topic
        LIMIT 200
        """
    ).fetchall()

    db.close()

    if not rows:
        return "هنوز مطلبی آموزش داده نشده است."

    return "\n".join(
        "• " + row["topic"] + " — " + str(row["amount"]) + " بخش"
        for row in rows
    )


# ============================================================
# جست‌وجوی دانش
# ============================================================

STOP_WORDS = set("""
از به با در را که و یا برای این آن یک من تو شما ما او
هست است بود شد می کن چه چرا چگونه چطور آیا درباره
مورد لطفا لطفاً اگر هم اما ولی پس تا روی شود دارد
دارم داری دارند کردم کنم بگو توضیح بده چیست چیه
""".split())


def words(text):
    return [
        word
        for word in re.findall(
            r"[\w]+",
            normalize(text),
            flags=re.UNICODE
        )
        if len(word) > 1 and word not in STOP_WORDS
    ]


def search_knowledge(question, limit=5):
    query_words = set(words(question))

    if not query_words:
        return []

    db = db_connect()

    rows = db.execute(
        """
        SELECT id,topic,content
        FROM knowledge
        ORDER BY id DESC
        LIMIT 8000
        """
    ).fetchall()

    db.close()

    scored = []

    for row in rows:
        topic_words = set(words(row["topic"]))
        content_words = set(words(row["content"][:5000]))

        title_hits = len(query_words & topic_words)
        body_hits = len(query_words & content_words)

        score = title_hits * 7 + body_hits

        if query_words.issubset(topic_words):
            score += 12

        if score >= 2:
            scored.append((
                score,
                row["id"],
                row["topic"],
                row["content"]
            ))

    scored.sort(
        key=lambda item: (item[0], item[1]),
        reverse=True
    )

    return scored[:limit]


# ============================================================
# تشخیص چندموضوعی
# ============================================================

CONNECTORS = re.compile(
    r"\s+(?:و همچنین|و درباره|و در مورد|راستی|موضوع بعدی|"
    r"همچنین|در ضمن|از طرفی|علاوه بر این|یک سؤال دیگر)\s+",
    re.I
)


def split_user_topics(message):
    text = str(message).strip()

    if not text:
        return []

    parts = []

    for line in re.split(r"\n+", text):
        line = line.strip()

        if not line:
            continue

        pieces = re.split(r"(?<=[؟?])\s+", line)

        for piece in pieces:
            piece = piece.strip(" ،,؛;؟?\t")

            if not piece:
                continue

            subparts = [
                x.strip(" ،,؛;؟?")
                for x in CONNECTORS.split(piece)
                if x.strip(" ،,؛;؟?")
            ]

            parts.extend(subparts)

    cleaned = []

    for part in parts:
        if len(words(part)) >= 2 or len(part) >= 12:
            if not cleaned or normalize(part) != normalize(cleaned[-1]):
                cleaned.append(part)

    return cleaned or [text]


# ============================================================
# ماشین‌حساب امن
# ============================================================

def calculate(expression):
    expression = normalize(expression).replace("^", "**")

    if len(expression) > 120:
        raise ValueError("عبارت طولانی است")

    tree = ast.parse(expression, mode="eval")

    allowed = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos
    }

    def run(node):
        if isinstance(node, ast.Expression):
            return run(node.body)

        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, (int, float))
            and not isinstance(node.value, bool)
        ):
            return node.value

        if isinstance(node, ast.BinOp):
            operation = allowed.get(type(node.op))

            if operation is None:
                raise ValueError("عملگر نامعتبر")

            left = run(node.left)
            right = run(node.right)

            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("توان بیش از اندازه بزرگ است")

            result = operation(left, right)

            if abs(result) > 10 ** 80:
                raise ValueError("نتیجه بیش از اندازه بزرگ است")

            return result

        if isinstance(node, ast.UnaryOp):
            operation = allowed.get(type(node.op))

            if operation is None:
                raise ValueError("عملگر نامعتبر")

            return operation(run(node.operand))

        raise ValueError("عبارت نامعتبر")

    return run(tree)


# ============================================================
# موتور پاسخ‌گویی
# ============================================================

def answer_one(message):
    text = normalize(message)

    if not text:
        return "پیامی دریافت نکردم."

    if text in (
        "سلام",
        "درود",
        "صبح بخیر",
        "عصر بخیر",
        "شب بخیر"
    ):
        return "سلام! من نکسوز ۱ هستم. چه موضوعی را بررسی کنیم؟"

    text = re.sub(
        r"^(سلام|درود)[، ]*",
        "",
        text
    ).strip()

    if not text:
        return "سلام! چه کمکی از دستم برمی‌آید؟"

    if "اسم تو" in text or "نام تو" in text or "تو کی هستی" in text:
        return "من نکسوز ۱ هستم؛ یک دستیار فارسی با پایگاه دانش محلی."

    if "ساعت" in text:
        return "ساعت دستگاه: " + datetime.datetime.now().strftime("%H:%M")

    if "تاریخ" in text:
        return "تاریخ دستگاه: " + str(datetime.date.today())

    if text.startswith("حساب:") or text.startswith("محاسبه:"):
        try:
            expression = message.split(":", 1)[1]
            return "نتیجه: " + str(calculate(expression))
        except Exception:
            return "عبارت ریاضی معتبر نیست. نمونه: حساب: 25*4+10"

    if text.startswith("یادداشت:"):
        return save_note(message.split(":", 1)[1])

    if text in ("یادداشت‌ها", "یادداشت ها", "یادداشت های من"):
        return get_notes()

    if text in ("دانش", "آموزش‌ها", "آموزش ها", "موضوعات"):
        return get_knowledge_list()

    results = search_knowledge(message)

    if results:
        best = results[0]

        response = (
            "موضوع مرتبط: "
            + best[2]
            + "\n\n"
            + best[3]
        )

        if (
            len(results) > 1
            and results[1][0] >= best[0] * 0.72
            and results[1][2] != best[2]
        ):
            response += (
                "\n\nموضوع مرتبط دیگر: "
                + results[1][2]
                + "\n"
                + results[1][3][:900]
            )

        return response

    return (
        "برای این پرسش هنوز مطلبی در دانش من ذخیره نشده است.\n\n"
        "بعداً می‌توانیم این موضوع را به من آموزش بدهیم."
    )


def nexus_answer(message):
    message = str(message).strip()

    if not message:
        return "پیامی دریافت نکردم."

    save_message("user", message)

    parts = split_user_topics(message)

    if len(parts) <= 1:
        response = answer_one(message)
    else:
        answers = []

        for index, part in enumerate(parts, 1):
            answers.append(
                "بخش "
                + str(index)
                + " — "
                + part
                + "\n"
                + answer_one(part)
            )

        response = "\n\n──────────────\n\n".join(answers)

    save_message("assistant", response)

    return response


# ============================================================
# اجزای گرافیکی گرد
# ============================================================

def rounded(widget, color, radius=18):
    with widget.canvas.before:
        Color(*color)

        shape = RoundedRectangle(
            pos=widget.pos,
            size=widget.size,
            radius=[dp(radius)] * 4
        )

    widget.bind(
        pos=lambda obj, value: setattr(shape, "pos", value),
        size=lambda obj, value: setattr(shape, "size", value)
    )

    return shape


class RoundedInput(TextInput):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.background_color = (0, 0, 0, 0)

        with self.canvas.before:
            Color(*PANEL2)

            self.bg_shape = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(17)] * 4
            )

        self.bind(
            pos=self.update_shape,
            size=self.update_shape
        )

    def update_shape(self, *args):
        self.bg_shape.pos = self.pos
        self.bg_shape.size = self.size


class RoundedPopup(Popup):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.background = ""
        self.background_color = (0, 0, 0, 0)

        with self.canvas.before:
            Color(*PANEL)

            self.panel_shape = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(22)] * 4
            )

        self.bind(
            pos=self.update_panel,
            size=self.update_panel
        )

    def update_panel(self, *args):
        self.panel_shape.pos = self.pos
        self.panel_shape.size = self.size


def make_label(text, size=15, color=WHITE, halign="right"):
    label = Label(
        text=display_text(text),
        font_name=FONT_NAME,
        font_size=dp(size),
        color=color,
        halign=halign,
        valign="top",
        size_hint_y=None
    )

    def update_width(obj, width):
        obj.text_size = (max(1, width), None)
        obj.texture_update()
        obj.height = max(
            dp(28),
            obj.texture_size[1] + dp(12)
        )

    label.bind(width=update_width)

    label.texture_update()

    label.height = max(
        dp(28),
        label.texture_size[1] + dp(12)
    )

    label.bind(
        texture_size=lambda obj, value: setattr(
            obj,
            "height",
            max(dp(28), value[1] + dp(12))
        )
    )

    return label


def make_input(
    hint,
    multiline=False,
    password=False,
    height=52
):
    return RoundedInput(
        hint_text=display_text(hint),
        font_name=FONT_NAME,
        font_size=dp(15),
        multiline=multiline,
        password=password,
        halign="right",
        background_normal="",
        background_active="",
        foreground_color=WHITE,
        hint_text_color=MUTED,
        cursor_color=(0.35, 0.72, 1, 1),
        padding=[
            dp(13),
            dp(12),
            dp(13),
            dp(12)
        ],
        size_hint_y=None,
        height=dp(height)
    )


def make_button(text, callback=None, color=BLUE, height=48):
    button = Button(
        text=display_text(text),
        font_name=FONT_NAME,
        font_size=dp(14),
        color=WHITE,
        background_normal="",
        background_down="",
        background_color=(0, 0, 0, 0),
        size_hint_y=None,
        height=dp(height)
    )

    with button.canvas.before:
        button._color = Color(*color)

        button._shape = RoundedRectangle(
            pos=button.pos,
            size=button.size,
            radius=[dp(17)] * 4
        )

    def update(*args):
        button._shape.pos = button.pos
        button._shape.size = button.size

    button.bind(pos=update, size=update)

    button.bind(
        state=lambda obj, state: setattr(
            button._color,
            "rgba",
            BLUE_DARK if state == "down" else color
        )
    )

    if callback:
        button.bind(on_release=callback)

    return button


def make_card():
    box = BoxLayout(
        orientation="vertical",
        padding=dp(12),
        spacing=dp(9)
    )

    rounded(box, PANEL, 20)

    return box


# ============================================================
# برنامه اصلی
# ============================================================

class NexusApp(App):

    def build(self):
        initialize_database()

        self.title = APP_NAME

        self.header_taps = 0
        self.last_header_tap = 0

        self.root_box = BoxLayout(
            orientation="vertical",
            padding=[
                dp(11),
                dp(9),
                dp(11),
                dp(9)
            ],
            spacing=dp(8)
        )

        self.create_header()
        self.create_chat()
        self.create_input_area()

        self.add_message(
            "سلام! من نکسوز ۱ هستم.\n"
            "می‌توانی چند پرسش را در یک پیام بنویسی.",
            "bot"
        )

        return self.root_box

    # --------------------------------------------------------
    # سربرگ
    # --------------------------------------------------------

    def create_header(self):
        header = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(57)
        )

        brand = make_button(
            "برای بهتر شدن برنامه چه چیزی می‌خواهی اضافه شود؟",
            self.header_tap,
            color=BLUE_DARK,
            height=52
        )

        brand.font_size = dp(13)

        header.add_widget(brand)
        self.root_box.add_widget(header)

    def header_tap(self, *args):
        now = datetime.datetime.now().timestamp()

        if now - self.last_header_tap > 3:
            self.header_taps = 0

        self.last_header_tap = now
        self.header_taps += 1

        if self.header_taps >= 5:
            self.header_taps = 0
            self.private_entry()

    # --------------------------------------------------------
    # گفت‌وگو
    # --------------------------------------------------------

    def create_chat(self):
        self.messages = GridLayout(
            cols=1,
            spacing=dp(9),
            padding=[
                dp(2),
                dp(7),
                dp(2),
                dp(7)
            ],
            size_hint_y=None
        )

        self.messages.bind(
            minimum_height=self.messages.setter("height")
        )

        self.scroll = ScrollView(
            do_scroll_x=False,
            bar_width=dp(3),
            scroll_type=["bars", "content"]
        )

        self.scroll.add_widget(self.messages)
        self.root_box.add_widget(self.scroll)

    def add_message(self, message, sender):
        is_user = sender == "user"

        row = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(55),
            spacing=dp(5)
        )

        bubble = BoxLayout(
            orientation="vertical",
            size_hint=(0.88, None),
            size_hint_y=None,
            padding=[
                dp(12),
                dp(10),
                dp(12),
                dp(10)
            ]
        )

        rounded(
            bubble,
            USER_COLOR if is_user else BOT_COLOR,
            18
        )

        label = make_label(
            str(message),
            14,
            WHITE
        )

        bubble.add_widget(label)

        def update(*args):
            label.width = max(
                dp(30),
                bubble.width - dp(24)
            )

            label.texture_update()

            bubble.height = max(
                dp(48),
                label.texture_size[1] + dp(22)
            )

            row.height = bubble.height + dp(3)

        bubble.bind(width=update)
        label.bind(texture_size=update)

        if is_user:
            row.add_widget(Widget())
            row.add_widget(bubble)
        else:
            row.add_widget(bubble)
            row.add_widget(Widget())

        self.messages.add_widget(row)

        Clock.schedule_once(
            lambda dt: self.scroll_to_bottom(),
            0.15
        )

    def scroll_to_bottom(self):
        if hasattr(self, "scroll"):
            self.scroll.scroll_y = 0

    # --------------------------------------------------------
    # کادر نوشتن
    # --------------------------------------------------------

    def create_input_area(self):
        area = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(58),
            spacing=dp(7)
        )

        self.input = make_input(
            "پیامت را بنویس...",
            multiline=False,
            height=55
        )

        self.input.bind(
            on_text_validate=self.send_message
        )

        self.input.bind(
            focus=self.keyboard_visibility
        )

        area.add_widget(self.input)

        area.add_widget(
            make_button(
                "ارسال",
                self.send_message,
                height=55
            )
        )

        self.root_box.add_widget(area)

        suggestion_row = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(39)
        )

        suggestion_row.add_widget(Widget())

        suggestion_row.add_widget(
            make_button(
                "ارسال پیشنهاد",
                self.suggestion_panel,
                color=BLUE_DARK,
                height=37
            )
        )

        self.root_box.add_widget(suggestion_row)

    def keyboard_visibility(self, instance, focused):
        Window.softinput_mode = "below_target"

        if focused:
            Clock.schedule_once(
                lambda dt: self.scroll_to_bottom(),
                0.25
            )

    def send_message(self, *args):
        message = self.input.text.strip()

        if not message:
            return

        if len(message) > MAX_MESSAGE:
            self.add_message(
                "پیام خیلی طولانی است. برای آموزش متن‌های بزرگ از بخش آموزش خصوصی استفاده کن.",
                "bot"
            )
            return

        self.input.text = ""

        self.add_message(message, "user")

        try:
            response = nexus_answer(message)

        except Exception:
            traceback.print_exc()
            response = "در پردازش پیام خطایی رخ داد."

        Clock.schedule_once(
            lambda dt: self.add_message(response, "bot"),
            0.05
        )

    # --------------------------------------------------------
    # پنجره‌ها
    # --------------------------------------------------------

    def show_popup(self, title, content, size=(0.94, 0.75)):
        popup = RoundedPopup(
            title=display_text(title),
            title_font=FONT_NAME,
            title_size=dp(15),
            title_color=WHITE,
            content=content,
            size_hint=size,
            separator_color=BLUE
        )

        popup.open()
        return popup

    # --------------------------------------------------------
    # پیشنهاد کاربران
    # --------------------------------------------------------

    def suggestion_panel(self, *args):
        layout = make_card()

        layout.add_widget(
            make_label(
                "برای بهتر شدن برنامه چه چیزی پیشنهاد می‌کنی؟",
                16
            )
        )

        field = make_input(
            "پیشنهادت را بنویس...",
            multiline=True,
            height=175
        )

        layout.add_widget(field)

        status = make_label("", 12, GREEN)
        layout.add_widget(status)

        popup = self.show_popup(
            "ارسال پیشنهاد",
            layout,
            (0.94, 0.62)
        )

        def submit(instance):
            result = save_suggestion(field.text)
            status.text = display_text(result)

            if result.startswith("پیشنهاد در"):
                field.text = ""

        layout.add_widget(
            make_button(
                "ثبت پیشنهاد",
                submit
            )
        )

    # --------------------------------------------------------
    # ورود خصوصی مخفی
    # --------------------------------------------------------

    def private_entry(self, *args):
        layout = make_card()

        code = make_input(
            "",
            password=True,
            height=48
        )

        layout.add_widget(code)

        popup = self.show_popup(
            "",
            layout,
            (0.82, 0.30)
        )

        def verify(instance):
            if hmac.compare_digest(
                normalize(code.text),
                normalize(PRIVATE_CODE)
            ):
                popup.dismiss()
                self.private_panel()
            else:
                code.text = ""

        layout.add_widget(
            make_button(
                "تأیید",
                verify
            )
        )

        code.bind(
            on_text_validate=verify
        )

    # --------------------------------------------------------
    # بخش خصوصی
    # --------------------------------------------------------

    def private_panel(self):
        layout = make_card()

        layout.add_widget(
            make_label(
                "آموزش و تنظیمات خصوصی",
                18
            )
        )

        layout.add_widget(
            make_label(
                "برای چند موضوع، ابتدای هر پاراگراف بنویس: موضوع: نام موضوع",
                12,
                MUTED
            )
        )

        topic = make_input(
            "موضوع پیش‌فرض",
            height=48
        )

        layout.add_widget(topic)

        scroll = ScrollView(
            do_scroll_x=False,
            size_hint=(1, 1)
        )

        content = make_input(
            "متن آموزشی طولانی را اینجا جای‌گذاری کن...",
            multiline=True,
            height=dp(430)
        )

        scroll.add_widget(content)
        layout.add_widget(scroll)

        status = make_label("", 12, GREEN)
        layout.add_widget(status)

        buttons = GridLayout(
            cols=2,
            spacing=dp(7),
            size_hint_y=None,
            height=dp(48)
        )

        def save(instance):
            try:
                result = bulk_learn(
                    topic.text,
                    content.text
                )
                status.text = display_text(result)
            except Exception:
                status.text = display_text(
                    "ذخیره آموزش با خطا روبه‌رو شد."
                )

        def show_topics(instance):
            status.text = display_text(
                get_knowledge_list()
            )

        buttons.add_widget(
            make_button(
                "ذخیره آموزش",
                save
            )
        )

        buttons.add_widget(
            make_button(
                "فهرست مطالب",
                show_topics,
                color=BLUE_DARK
            )
        )

        layout.add_widget(buttons)

        layout.add_widget(
            make_button(
                "مشاهده پیشنهادهای کاربران",
                self.show_suggestions,
                color=BLUE_DARK
            )
        )

        self.show_popup(
            "",
            layout,
            (0.97, 0.94)
        )

    # --------------------------------------------------------
    # پیشنهادهای ثبت‌شده
    # --------------------------------------------------------

    def show_suggestions(self, *args):
        db = db_connect()

        rows = db.execute(
            """
            SELECT content,created_at
            FROM suggestions
            ORDER BY id DESC
            LIMIT 100
            """
        ).fetchall()

        db.close()

        if rows:
            text = "\n\n".join(
                "• " + row["content"] + "\n" + row["created_at"]
                for row in rows
            )
        else:
            text = "هنوز پیشنهادی ثبت نشده است."

        layout = make_card()

        scroll = ScrollView(
            do_scroll_x=False
        )

        label = make_label(
            text,
            13
        )

        scroll.add_widget(label)
        layout.add_widget(scroll)

        self.show_popup(
            "پیشنهادهای ثبت‌شده",
            layout,
            (0.94, 0.82)
        )

    # --------------------------------------------------------
    # پایان برنامه
    # --------------------------------------------------------

    def on_stop(self):
        try:
            db = db_connect()
            db.execute("PRAGMA wal_checkpoint(PASSIVE)")
            db.close()
        except Exception:
            pass


# ============================================================
# اجرا
# ============================================================

if __name__ == "__main__":
    try:
        NexusApp().run()
    except Exception:
        traceback.print_exc()
