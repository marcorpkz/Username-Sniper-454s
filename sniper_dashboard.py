import sys
import os
import time
import queue
import random
import string
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk
import requests


# ================= TEMA =================

ctk.set_appearance_mode("dark")

BG = "#09090B"
SIDEBAR = "#0D0D10"
CARD = "#121216"
CARD_2 = "#0E0E12"
FIELD = "#18181D"
FIELD_HOVER = "#222229"
BORDER = "#23232A"
BORDER_HI = "#3D1B24"
RED = "#F01830"
RED_HOVER = "#FF3349"
RED_DARK = "#7A0C1E"
RED_SOFT = "#2A0E15"
WHITE = "#F4F4F6"
MUTED = "#8B8B97"
DIM = "#5A5A66"
GREEN = "#36C78C"
GREEN_SOFT = "#0F2A20"
AMBER = "#F0B94F"

FONT = "Segoe UI"
MONO = "Consolas"


def font(size, weight="normal"):
    return (FONT, size, weight)


# ================= CONFIGURAÇÕES =================

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VALID_FILE = os.path.join(BASE_DIR, "validos.txt")

# Tipos de caracteres do modo aleatório: (letras, números, "_")
# O Roblox só aceita "_" como caractere especial (no máximo um, fora das pontas).
CHARSET_MODES = {
    "Letters only": (True, False, False),
    "Numbers only": (False, True, False),
    "Letters + Numbers": (True, True, False),
    "Letters + _": (True, False, True),
    "Numbers + _": (False, True, True),
    "Letters + Numbers + _": (True, True, True),
}
CHARSET_CHIPS = {
    "Letters only": "A–Z",
    "Numbers only": "0–9",
    "Letters + Numbers": "A–Z 0–9",
    "Letters + _": "A–Z  _",
    "Numbers + _": "0–9  _",
    "Letters + Numbers + _": "A–Z 0–9 _",
}
DEFAULT_CHARSET = "Letters + Numbers"
DEFAULT_LENGTH = 4
MIN_LENGTH = 3
MAX_LENGTH = 20

FEED_LIMIT = 200

events = queue.Queue()
stop_event = threading.Event()
pause_event = threading.Event()
pause_event.set()

running = False
paused = False

total = 0
taken = 0
censored = 0
errors = 0
rate_limits = 0
session_found = 0
started_at = None
ended_at = None

run_txt_total = 0
run_txt_name = None

validos = []
validos_set = set()

# Usernames carregados de um arquivo TXT (testados em sequência no modo TXT)
txt_usernames = []
txt_file_name = None

if os.path.exists(VALID_FILE):
    with open(VALID_FILE, "r", encoding="utf-8") as f:
        for line in f:
            name = line.strip()
            if name and name not in validos_set:
                validos.append(name)
                validos_set.add(name)


# ================= BUSCA =================

def generate_username(length, mode=DEFAULT_CHARSET):

    use_letters, use_digits, use_underscore = CHARSET_MODES[mode]

    pool = ""
    if use_letters:
        pool += string.ascii_letters
    if use_digits:
        pool += string.digits

    while True:
        chars = random.choices(pool, k=length)

        # Roblox: no máximo um "_", e nunca no início ou no fim
        if use_underscore:
            chars[random.randint(1, length - 2)] = "_"

        # Garante que cada tipo escolhido aparece pelo menos uma vez
        if use_letters and not any(c.isalpha() for c in chars):
            continue
        if use_digits and not any(c.isdigit() for c in chars):
            continue

        return "".join(chars)


def search_worker(length, usernames_to_check=None, charset_mode=DEFAULT_CHARSET):

    session = requests.Session()
    txt_mode = usernames_to_check is not None
    username_iterator = iter(usernames_to_check) if txt_mode else None
    retry_username = None

    try:
        while not stop_event.is_set():

            pause_event.wait()

            if stop_event.is_set():
                break

            if retry_username is not None:
                # Depois de um rate limit, testa o mesmo nome de novo
                username, retry_username = retry_username, None
            elif txt_mode:
                username = next(username_iterator, None)
                if username is None:
                    break
            else:
                username = generate_username(length, charset_mode)

            events.put(("target", username))

            try:
                response = session.get(
                    "https://auth.roblox.com/v1/usernames/validate",
                    params={
                        "Username": username,
                        "Birthday": "2000-01-01"
                    },
                    timeout=(5, 5)
                )

                if response.status_code == 429:
                    events.put(("rate_limit", username))
                    retry_username = username

                    # Espera respeitando o limite e permitindo parar/pausar.
                    for _ in range(30):
                        if stop_event.is_set():
                            break
                        pause_event.wait()
                        if stop_event.wait(1):
                            break
                    continue

                response.raise_for_status()
                code = response.json().get("code")

                if code == 0:
                    events.put(("result", "VALID", username))
                    try:
                        import winsound
                        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                    except (ImportError, RuntimeError):
                        pass
                elif code == 1:
                    events.put(("result", "TAKEN", username))
                elif code == 2:
                    events.put(("result", "CENSORED", username))
                else:
                    events.put(("error", username))

            except (requests.RequestException, ValueError):
                events.put(("error", username))

            # Intervalo entre verificações; STOP interrompe a espera.
            if stop_event.wait(2.0):
                break

    except Exception as exc:
        events.put(("worker_error", str(exc)))
    finally:
        session.close()
        events.put(("finished", stop_event.is_set()))


# ================= JANELA =================

app = ctk.CTk(fg_color=BG)
app.title("Username Sniper | by 454s")
app.geometry("1440x880")
app.minsize(1220, 780)

app.grid_columnconfigure(1, weight=1)
app.grid_rowconfigure(0, weight=1)


def card(parent, color=CARD, radius=14, border=BORDER):
    return ctk.CTkFrame(
        parent,
        fg_color=color,
        corner_radius=radius,
        border_width=1,
        border_color=border
    )


def small_label(parent, text, color=DIM):
    return ctk.CTkLabel(
        parent,
        text=text,
        text_color=color,
        font=font(11, "bold"),
        height=18
    )


# ================= BARRA LATERAL =================

sidebar = ctk.CTkFrame(app, width=340, fg_color=SIDEBAR, corner_radius=0)
sidebar.grid(row=0, column=0, sticky="nsw")
sidebar.pack_propagate(False)

ctk.CTkFrame(
    app, width=1, fg_color=BORDER, corner_radius=0
).grid(row=0, column=0, sticky="nse")

SIDE_PAD = 26

# Marca
brand = ctk.CTkFrame(sidebar, fg_color="transparent")
brand.pack(fill="x", padx=SIDE_PAD, pady=(28, 0))

logo_box = ctk.CTkFrame(
    brand, width=48, height=48, fg_color=RED, corner_radius=12
)
logo_box.pack(side="left")
logo_box.pack_propagate(False)

ctk.CTkLabel(
    logo_box, text="454", text_color=WHITE, font=font(15, "bold")
).pack(expand=True)

brand_text = ctk.CTkFrame(brand, fg_color="transparent")
brand_text.pack(side="left", padx=(14, 0))

ctk.CTkLabel(
    brand_text,
    text="Username Sniper",
    text_color=WHITE,
    font=font(19, "bold"),
    height=26
).pack(anchor="w")

ctk.CTkLabel(
    brand_text,
    text="ROBLOX   •   BY 454S",
    text_color=DIM,
    font=font(10, "bold"),
    height=16
).pack(anchor="w")


# Fonte dos nomes
small_label(sidebar, "SOURCE").pack(anchor="w", padx=SIDE_PAD, pady=(36, 8))

source_switch = ctk.CTkSegmentedButton(
    sidebar,
    values=["RANDOM", "TXT LIST"],
    command=lambda value: on_source_change(value),
    height=40,
    corner_radius=10,
    border_width=3,
    font=font(12, "bold"),
    fg_color=FIELD,
    selected_color=RED_DARK,
    selected_hover_color=RED,
    unselected_color=FIELD,
    unselected_hover_color=FIELD_HOVER,
    text_color=WHITE,
    text_color_disabled=DIM
)
source_switch.pack(fill="x", padx=SIDE_PAD)
source_switch.set("RANDOM")

source_body = ctk.CTkFrame(sidebar, fg_color="transparent")
source_body.pack(fill="x", padx=SIDE_PAD, pady=(26, 0))


# ---- Painel do modo aleatório ----

random_panel = ctk.CTkFrame(source_body, fg_color="transparent")

length_header = ctk.CTkFrame(random_panel, fg_color="transparent")
length_header.pack(fill="x")

small_label(length_header, "LENGTH").pack(side="left")

length_value_label = ctk.CTkLabel(
    length_header,
    text=f"{DEFAULT_LENGTH} chars",
    text_color=RED,
    font=font(12, "bold"),
    height=18
)
length_value_label.pack(side="right")

length_slider = ctk.CTkSlider(
    random_panel,
    from_=MIN_LENGTH,
    to=MAX_LENGTH,
    number_of_steps=MAX_LENGTH - MIN_LENGTH,
    command=lambda value: on_length_change(value),
    height=18,
    button_length=0,
    button_color=RED,
    button_hover_color=RED_HOVER,
    progress_color=RED_DARK,
    fg_color=FIELD
)
length_slider.set(DEFAULT_LENGTH)
length_slider.pack(fill="x", pady=(12, 2))

length_ticks = ctk.CTkFrame(random_panel, fg_color="transparent")
length_ticks.pack(fill="x")
ctk.CTkLabel(
    length_ticks, text=str(MIN_LENGTH), text_color=DIM,
    font=font(10), height=14
).pack(side="left", padx=4)
ctk.CTkLabel(
    length_ticks, text=str(MAX_LENGTH), text_color=DIM,
    font=font(10), height=14
).pack(side="right", padx=4)

small_label(random_panel, "CHARACTERS").pack(anchor="w", pady=(24, 10))

charset_var = tk.StringVar(value=DEFAULT_CHARSET)

chip_grid = ctk.CTkFrame(random_panel, fg_color="transparent")
chip_grid.pack(fill="x")
for col in range(3):
    chip_grid.grid_columnconfigure(col, weight=1, uniform="chips")

chips = {}
for index, mode in enumerate(CHARSET_MODES):
    chip = ctk.CTkButton(
        chip_grid,
        text=CHARSET_CHIPS[mode],
        height=38,
        width=10,
        corner_radius=9,
        border_width=1,
        font=font(12, "bold"),
        command=lambda m=mode: select_charset(m)
    )
    chip.grid(
        row=index // 3, column=index % 3,
        sticky="ew",
        padx=(0 if index % 3 == 0 else 6, 0),
        pady=(0 if index < 3 else 6, 0)
    )
    chips[mode] = chip

charset_caption = ctk.CTkLabel(
    random_panel,
    text=DEFAULT_CHARSET,
    text_color=MUTED,
    font=font(11),
    height=18
)
charset_caption.pack(anchor="w", pady=(10, 0))

preview_box = ctk.CTkFrame(
    random_panel, fg_color=FIELD, corner_radius=10, height=46
)
preview_box.pack(fill="x", pady=(14, 0))
preview_box.pack_propagate(False)

small_label(preview_box, "PREVIEW").pack(side="left", padx=(14, 0))

preview_label = ctk.CTkLabel(
    preview_box,
    text="",
    text_color=WHITE,
    font=(MONO, 15, "bold"),
    cursor="hand2"
)
preview_label.pack(side="right", padx=(0, 14))
preview_label.bind("<Button-1>", lambda _event: refresh_preview())


# ---- Painel do modo TXT ----

txt_panel = ctk.CTkFrame(source_body, fg_color="transparent")

file_card = ctk.CTkFrame(txt_panel, fg_color=FIELD, corner_radius=12)
file_card.pack(fill="x")

file_icon = ctk.CTkLabel(
    file_card,
    text="▤",
    width=44,
    height=44,
    fg_color=RED_SOFT,
    corner_radius=10,
    text_color=RED,
    font=font(20, "bold")
)
file_icon.pack(side="left", padx=14, pady=14)

file_text = ctk.CTkFrame(file_card, fg_color="transparent")
file_text.pack(side="left", fill="x", expand=True, pady=14)

file_name_label = ctk.CTkLabel(
    file_text,
    text="No file loaded",
    text_color=WHITE,
    font=font(13, "bold"),
    height=20,
    anchor="w"
)
file_name_label.pack(fill="x")

file_count_label = ctk.CTkLabel(
    file_text,
    text="One username per line",
    text_color=MUTED,
    font=font(11),
    height=18,
    anchor="w"
)
file_count_label.pack(fill="x")

choose_file_button = ctk.CTkButton(
    txt_panel,
    text="CHOOSE .TXT FILE",
    height=40,
    corner_radius=10,
    fg_color="transparent",
    hover_color=RED_SOFT,
    border_width=1,
    border_color=RED_DARK,
    text_color=WHITE,
    text_color_disabled=DIM,
    font=font(12, "bold"),
    command=lambda: load_txt_file()
)
choose_file_button.pack(fill="x", pady=(12, 0))

ctk.CTkLabel(
    txt_panel,
    text="Names are checked in order. Duplicates are skipped.",
    text_color=DIM,
    font=font(11),
    wraplength=280,
    justify="left",
    anchor="w"
).pack(fill="x", pady=(10, 0))


# ---- Regras do Roblox ----

rules_card = ctk.CTkFrame(
    sidebar, fg_color=CARD_2, corner_radius=12,
    border_width=1, border_color=BORDER
)
rules_card.pack(fill="x", padx=SIDE_PAD, pady=(26, 0))

small_label(rules_card, "ROBLOX RULES").pack(anchor="w", padx=16, pady=(14, 6))

RULES = (
    "3 to 20 characters",
    "Letters, numbers and _ only",
    "One _ at most, never at the ends",
)

for index, rule in enumerate(RULES):
    rule_row = ctk.CTkFrame(rules_card, fg_color="transparent")
    rule_row.pack(
        fill="x", padx=16,
        pady=(0, 14 if index == len(RULES) - 1 else 0)
    )
    ctk.CTkLabel(
        rule_row, text="✓", text_color=GREEN, font=font(11, "bold"),
        width=14, height=20
    ).pack(side="left")
    ctk.CTkLabel(
        rule_row, text=rule, text_color=MUTED, font=font(11), height=20
    ).pack(side="left", padx=(6, 0))


# ---- Controles (rodapé da barra lateral) ----

side_footer = ctk.CTkFrame(sidebar, fg_color="transparent")
side_footer.pack(side="bottom", fill="x", padx=SIDE_PAD, pady=(0, 24))

start_button = ctk.CTkButton(
    side_footer,
    text="▶   START SEARCH",
    height=54,
    corner_radius=12,
    fg_color=RED,
    hover_color=RED_HOVER,
    text_color=WHITE,
    text_color_disabled="#C9A4AB",
    font=font(14, "bold"),
    command=lambda: start_search()
)
start_button.pack(fill="x")

secondary_controls = ctk.CTkFrame(side_footer, fg_color="transparent")
secondary_controls.pack(fill="x", pady=(10, 0))
secondary_controls.grid_columnconfigure((0, 1), weight=1, uniform="controls")

pause_button = ctk.CTkButton(
    secondary_controls,
    text="Ⅱ   PAUSE",
    height=44,
    width=10,
    corner_radius=10,
    fg_color=FIELD,
    hover_color=FIELD_HOVER,
    border_width=1,
    border_color=BORDER,
    text_color=WHITE,
    text_color_disabled=DIM,
    font=font(12, "bold"),
    state="disabled",
    command=lambda: pause_search()
)
pause_button.grid(row=0, column=0, sticky="ew", padx=(0, 5))

stop_button = ctk.CTkButton(
    secondary_controls,
    text="■   STOP",
    height=44,
    width=10,
    corner_radius=10,
    fg_color="transparent",
    hover_color=RED_SOFT,
    border_width=1,
    border_color=RED_DARK,
    text_color=RED,
    text_color_disabled=DIM,
    font=font(12, "bold"),
    state="disabled",
    command=lambda: stop_search()
)
stop_button.grid(row=0, column=1, sticky="ew", padx=(5, 0))

results_row = ctk.CTkFrame(side_footer, fg_color="transparent")
results_row.pack(fill="x", pady=(16, 0))

ctk.CTkLabel(
    results_row,
    text="Saved to validos.txt",
    text_color=DIM,
    font=font(11),
    height=18
).pack(side="left")

ctk.CTkButton(
    results_row,
    text="OPEN FILE  ↗",
    width=10,
    height=24,
    fg_color="transparent",
    hover_color=FIELD,
    text_color=MUTED,
    font=font(11, "bold"),
    command=lambda: open_results_file()
).pack(side="right")

ctk.CTkFrame(
    side_footer, height=1, fg_color=BORDER, corner_radius=0
).pack(fill="x", pady=(0, 22), before=start_button)


# ================= ÁREA PRINCIPAL =================

main = ctk.CTkFrame(app, fg_color="transparent")
main.grid(row=0, column=1, sticky="nsew", padx=30, pady=(26, 18))
main.grid_columnconfigure(0, weight=1)
main.grid_rowconfigure(3, weight=1)


# ---- Cabeçalho ----

header = ctk.CTkFrame(main, fg_color="transparent")
header.grid(row=0, column=0, sticky="ew")
header.grid_columnconfigure(0, weight=1)

ctk.CTkLabel(
    header,
    text="Dashboard",
    text_color=WHITE,
    font=font(28, "bold"),
    height=36
).grid(row=0, column=0, sticky="w")

ctk.CTkLabel(
    header,
    text="Real-time overview of your username hunt",
    text_color=MUTED,
    font=font(12),
    height=18
).grid(row=1, column=0, sticky="w")

status_pill = ctk.CTkFrame(
    header,
    fg_color=CARD,
    corner_radius=20,
    border_width=1,
    border_color=BORDER
)
status_pill.grid(row=0, column=1, rowspan=2, sticky="e")

status_dot = ctk.CTkLabel(
    status_pill, text="●", text_color=DIM, font=font(15), width=12, height=22
)
status_dot.pack(side="left", padx=(16, 8), pady=8)

status_text = ctk.CTkLabel(
    status_pill, text="IDLE", text_color=WHITE, font=font(12, "bold"), height=22
)
status_text.pack(side="left", padx=(0, 18), pady=8)


# ---- Estatísticas ----

stats = ctk.CTkFrame(main, fg_color="transparent")
stats.grid(row=1, column=0, sticky="ew", pady=(22, 0))

for i in range(4):
    stats.grid_columnconfigure(i, weight=1, uniform="stats")


def create_stat(title, accent, col, highlight=False):

    panel = card(stats, border=BORDER_HI if highlight else BORDER)
    panel.grid(
        row=0, column=col,
        sticky="ew",
        padx=(0 if col == 0 else 7, 0 if col == 3 else 7)
    )

    title_row = ctk.CTkFrame(panel, fg_color="transparent")
    title_row.pack(fill="x", padx=20, pady=(16, 0))

    ctk.CTkLabel(
        title_row, text="●", text_color=accent, font=font(10),
        width=8, height=18
    ).pack(side="left", padx=(0, 8))

    small_label(title_row, title, MUTED).pack(side="left")

    value = ctk.CTkLabel(
        panel,
        text="0",
        text_color=accent if highlight else WHITE,
        font=font(32, "bold"),
        height=44
    )
    value.pack(anchor="w", padx=20, pady=(4, 0))

    caption = ctk.CTkLabel(
        panel, text="", text_color=DIM, font=font(11), height=18
    )
    caption.pack(anchor="w", padx=20, pady=(0, 16))

    return value, caption


available_value, available_caption = create_stat("AVAILABLE", GREEN, 0, highlight=True)
checked_value, checked_caption = create_stat("CHECKED", RED, 1)
taken_value, taken_caption = create_stat("TAKEN", MUTED, 2)
errors_value, errors_caption = create_stat("ERRORS", AMBER, 3)


# ---- Alvo atual ----

target_card = card(main)
target_card.grid(row=2, column=0, sticky="ew", pady=(14, 0))

target_inner = ctk.CTkFrame(target_card, fg_color="transparent")
target_inner.pack(fill="x", padx=22, pady=(18, 18))
target_inner.grid_columnconfigure(0, weight=1)

target_left = ctk.CTkFrame(target_inner, fg_color="transparent")
target_left.grid(row=0, column=0, sticky="w")

small_label(target_left, "CURRENT TARGET").pack(anchor="w")

target_label = ctk.CTkLabel(
    target_left,
    text="—",
    text_color=WHITE,
    font=(MONO, 30, "bold"),
    height=44
)
target_label.pack(anchor="w", pady=(2, 0))


def create_metric(col, title):

    box = ctk.CTkFrame(target_inner, fg_color=CARD_2, corner_radius=10)
    box.grid(row=0, column=col, sticky="e", padx=(10, 0))

    small_label(box, title).pack(anchor="w", padx=16, pady=(12, 0))

    value = ctk.CTkLabel(
        box,
        text="0",
        text_color=WHITE,
        font=font(17, "bold"),
        width=110,
        height=26,
        anchor="w"
    )
    value.pack(anchor="w", padx=16, pady=(0, 12))

    return value


rate_value = create_metric(1, "ATTEMPTS / S")
elapsed_value = create_metric(2, "ELAPSED")
hit_rate_value = create_metric(3, "HIT RATE")

progress_row = ctk.CTkFrame(target_inner, fg_color="transparent")
progress_row.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(18, 0))

progress_bar = ctk.CTkProgressBar(
    progress_row,
    height=6,
    corner_radius=3,
    fg_color=FIELD,
    progress_color=RED,
    mode="determinate"
)
progress_bar.pack(fill="x")
progress_bar.set(0)

progress_text_row = ctk.CTkFrame(progress_row, fg_color="transparent")
progress_text_row.pack(fill="x", pady=(8, 0))

progress_caption = ctk.CTkLabel(
    progress_text_row, text="", text_color=MUTED, font=font(11), height=16
)
progress_caption.pack(side="left")

progress_count = ctk.CTkLabel(
    progress_text_row, text="", text_color=MUTED, font=font(11, "bold"), height=16
)
progress_count.pack(side="right")


# ---- Painéis: feed + capturas ----

content = ctk.CTkFrame(main, fg_color="transparent")
content.grid(row=3, column=0, sticky="nsew", pady=(14, 0))
content.grid_columnconfigure(0, weight=1, uniform="panels")
content.grid_columnconfigure(1, weight=1, uniform="panels")
content.grid_rowconfigure(0, weight=1)


def panel_header(parent, title):

    row = ctk.CTkFrame(parent, fg_color="transparent")
    row.pack(fill="x", pady=(0, 12))

    ctk.CTkLabel(
        row, text=title, text_color=WHITE, font=font(14, "bold"), height=22
    ).pack(side="left")

    return row


# Feed ao vivo
feed_panel = card(content)
feed_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 7))

feed_inner = ctk.CTkFrame(feed_panel, fg_color="transparent")
feed_inner.pack(fill="both", expand=True, padx=20, pady=18)

feed_header = panel_header(feed_inner, "Live feed")

ctk.CTkLabel(
    feed_header,
    text=f"LAST {FEED_LIMIT}",
    text_color=DIM,
    font=font(10, "bold"),
    height=22
).pack(side="right")

feed = ctk.CTkTextbox(
    feed_inner,
    fg_color=CARD_2,
    corner_radius=10,
    border_width=0,
    text_color=MUTED,
    font=(MONO, 13),
    scrollbar_button_color="#2A2A31",
    scrollbar_button_hover_color=RED_DARK,
    wrap="none",
    activate_scrollbars=True
)
feed.pack(fill="both", expand=True)

feed.tag_config("time", foreground=DIM)
feed.tag_config("valid", foreground=GREEN)
feed.tag_config("taken", foreground=MUTED)
feed.tag_config("censored", foreground=AMBER)
feed.tag_config("limit", foreground=AMBER)
feed.tag_config("error", foreground=RED)
feed.tag_config("name", foreground=WHITE)
feed.tag_config("placeholder", foreground=DIM)

feed.insert("1.0", "\n  Checks will appear here once you start.", "placeholder")
feed.configure(state="disabled")
feed_count = 0


# Capturas
captures_panel = card(content)
captures_panel.grid(row=0, column=1, sticky="nsew", padx=(7, 0))

captures_inner = ctk.CTkFrame(captures_panel, fg_color="transparent")
captures_inner.pack(fill="both", expand=True, padx=20, pady=18)

captures_header = panel_header(captures_inner, "Captures")

captures_count = ctk.CTkLabel(
    captures_header,
    text=str(len(validos)),
    text_color=GREEN,
    fg_color=GREEN_SOFT,
    corner_radius=10,
    font=font(12, "bold"),
    width=38,
    height=22
)
captures_count.pack(side="left", padx=(10, 0))

ctk.CTkLabel(
    captures_header,
    text="DOUBLE-CLICK TO COPY",
    text_color=DIM,
    font=font(10, "bold"),
    height=22
).pack(side="right")

list_frame = ctk.CTkFrame(captures_inner, fg_color=CARD_2, corner_radius=10)
list_frame.pack(fill="both", expand=True)

captures_list = tk.Listbox(
    list_frame,
    bg=CARD_2,
    fg=GREEN,
    selectbackground=RED_DARK,
    selectforeground=WHITE,
    font=(MONO, 14, "bold"),
    relief="flat",
    bd=0,
    highlightthickness=0,
    activestyle="none"
)

captures_scroll = ctk.CTkScrollbar(
    list_frame,
    orientation="vertical",
    command=captures_list.yview,
    button_color="#2A2A31",
    button_hover_color=RED_DARK
)
captures_list.configure(yscrollcommand=captures_scroll.set)

captures_scroll.pack(side="right", fill="y", padx=(0, 4), pady=6)
captures_list.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)

empty_label = ctk.CTkFrame(list_frame, fg_color="transparent")

ctk.CTkLabel(
    empty_label, text="◈", text_color=RED_DARK, font=font(34), height=44
).pack()
ctk.CTkLabel(
    empty_label, text="No captures yet", text_color=MUTED,
    font=font(14, "bold"), height=22
).pack(pady=(6, 0))
ctk.CTkLabel(
    empty_label, text="Available usernames will show up here",
    text_color=DIM, font=font(12), height=18
).pack()

for name in reversed(validos):
    captures_list.insert("end", "  " + name)

if not validos:
    empty_label.place(relx=0.5, rely=0.5, anchor="center")

copy_row = ctk.CTkFrame(captures_inner, fg_color="transparent")
copy_row.pack(fill="x", pady=(12, 0))
copy_row.grid_columnconfigure((0, 1, 2), weight=1, uniform="copy")

ctk.CTkButton(
    copy_row,
    text="COPY SELECTED",
    height=40,
    width=10,
    corner_radius=10,
    fg_color=FIELD,
    hover_color=FIELD_HOVER,
    border_width=1,
    border_color=BORDER,
    font=font(12, "bold"),
    command=lambda: copy_selected()
).grid(row=0, column=0, sticky="ew", padx=(0, 5))

ctk.CTkButton(
    copy_row,
    text="COPY ALL",
    height=40,
    width=10,
    corner_radius=10,
    fg_color=RED_DARK,
    hover_color=RED,
    font=font(12, "bold"),
    command=lambda: copy_all()
).grid(row=0, column=1, sticky="ew", padx=5)

ctk.CTkButton(
    copy_row,
    text="CLEAR ALL",
    height=40,
    width=10,
    corner_radius=10,
    fg_color="transparent",
    hover_color=RED_SOFT,
    border_width=1,
    border_color=RED_DARK,
    text_color=RED,
    font=font(12, "bold"),
    command=lambda: clear_results()
).grid(row=0, column=2, sticky="ew", padx=(5, 0))


# ---- Rodapé ----

footer = ctk.CTkFrame(main, fg_color="transparent")
footer.grid(row=4, column=0, sticky="ew", pady=(12, 0))

footer_status = ctk.CTkLabel(
    footer, text="Ready", text_color=MUTED, font=font(11), height=18
)
footer_status.pack(side="left")

ctk.CTkLabel(
    footer,
    text="USERNAME SNIPER   •   DESIGNED BY 454S",
    text_color=DIM,
    font=font(10, "bold"),
    height=18
).pack(side="right")


# ================= AÇÕES DA INTERFACE =================

def set_footer(text, color=MUTED):
    footer_status.configure(text=text, text_color=color)


def current_length():
    return int(round(length_slider.get()))


def refresh_preview():
    preview_label.configure(
        text=generate_username(current_length(), charset_var.get())
    )


def refresh_chips():

    selected = charset_var.get()

    for mode, chip in chips.items():
        if mode == selected:
            chip.configure(
                fg_color=RED_SOFT,
                hover_color=RED_SOFT,
                border_color=RED,
                text_color=WHITE
            )
        else:
            chip.configure(
                fg_color=FIELD,
                hover_color=FIELD_HOVER,
                border_color=BORDER,
                text_color=MUTED
            )

    charset_caption.configure(text=selected)
    refresh_preview()


def select_charset(mode):
    if running:
        return
    charset_var.set(mode)
    refresh_chips()


def on_length_change(value):
    length_value_label.configure(text=f"{int(round(value))} chars")
    refresh_preview()


def selected_source():
    return "TXT" if source_switch.get() == "TXT LIST" else "RANDOM"


def on_source_change(_value=None):

    if selected_source() == "TXT":
        random_panel.pack_forget()
        txt_panel.pack(fill="x")
        start_button.configure(text="▶   START TXT CHECK")
    else:
        txt_panel.pack_forget()
        random_panel.pack(fill="x")
        start_button.configure(text="▶   START SEARCH")


def set_config_enabled(enabled):

    state = "normal" if enabled else "disabled"

    source_switch.configure(state=state)
    length_slider.configure(state=state)
    choose_file_button.configure(state=state)

    for chip in chips.values():
        chip.configure(state=state)


def load_txt_file():

    global txt_usernames, txt_file_name

    if running:
        set_footer("Stop the current search before loading a TXT file", AMBER)
        return

    file_path = filedialog.askopenfilename(
        title="Select a TXT file with Roblox usernames",
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
    )

    if not file_path:
        return

    try:
        names = []
        seen = set()

        with open(file_path, "r", encoding="utf-8-sig") as file:
            for line in file:
                name = line.strip()

                if name and name not in seen:
                    names.append(name)
                    seen.add(name)

        if not names:
            set_footer("The selected TXT file is empty", RED)
            return

        txt_usernames = names
        txt_file_name = os.path.basename(file_path)

        file_name_label.configure(text=txt_file_name)
        file_count_label.configure(
            text=f"{len(txt_usernames)} usernames ready", text_color=GREEN
        )
        file_icon.configure(fg_color=GREEN_SOFT, text_color=GREEN)

        set_footer(
            f"Loaded {len(txt_usernames)} usernames from {txt_file_name}", GREEN
        )

    except (OSError, UnicodeError) as error:
        set_footer(f"Could not read TXT file: {error}", RED)


def open_results_file():

    try:
        if not os.path.exists(VALID_FILE):
            open(VALID_FILE, "a", encoding="utf-8").close()
        os.startfile(VALID_FILE)
    except (OSError, AttributeError):
        set_footer(f"Results file: {VALID_FILE}", MUTED)


def copy_selected():

    selection = captures_list.curselection()

    if selection:
        value = captures_list.get(selection[0]).strip()

        app.clipboard_clear()
        app.clipboard_append(value)

        set_footer(f"Copied: {value}", GREEN)


def copy_all():

    if validos:
        app.clipboard_clear()
        app.clipboard_append("\n".join(validos))

        set_footer(f"Copied {len(validos)} usernames", GREEN)


def clear_results():

    if not validos:
        return

    confirmed = messagebox.askyesno(
        "Clear all results",
        f"Delete all {len(validos)} saved usernames?\n"
        "This also empties validos.txt.",
        icon="warning"
    )

    if not confirmed:
        return

    validos.clear()
    validos_set.clear()

    captures_list.delete(0, "end")
    empty_label.place(relx=0.5, rely=0.5, anchor="center")

    with open(VALID_FILE, "w", encoding="utf-8"):
        pass

    set_footer("All results cleared", RED)


def feed_add(status, username):

    global feed_count

    tag = {
        "VALID": "valid",
        "TAKEN": "taken",
        "CENSORED": "censored",
        "RATE LIMIT": "limit",
        "ERROR": "error",
    }[status]

    feed.configure(state="normal")

    if feed_count == 0:
        feed.delete("1.0", "end")

    stamp = time.strftime("%H:%M:%S")
    prefix = f"  {stamp}   "
    label = f"{status:<13}"

    feed.insert("1.0", prefix + label + username + "\n")

    name_start = len(prefix) + len(label)
    feed.tag_add("time", "1.0", f"1.{len(prefix)}")
    feed.tag_add(tag, f"1.{len(prefix)}", f"1.{name_start}")
    feed.tag_add(
        "valid" if status == "VALID" else "name",
        f"1.{name_start}",
        "1.end"
    )

    feed_count += 1

    if feed_count > FEED_LIMIT:
        feed.delete(f"{FEED_LIMIT + 1}.0", "end")

    feed.configure(state="disabled")


status_color = DIM


def set_status(text, color):

    global status_color

    status_color = color
    status_text.configure(text=text)
    status_dot.configure(text_color=color)


# ================= CONTROLES =================

def start_search():

    global running, paused
    global total, taken, censored, errors, rate_limits, session_found
    global started_at, ended_at
    global run_txt_total, run_txt_name

    if running:
        return

    txt_mode = selected_source() == "TXT"

    if txt_mode and not txt_usernames:
        set_footer("Choose a .txt file first", AMBER)
        return

    length = current_length()
    charset_mode = charset_var.get()
    usernames_to_check = list(txt_usernames) if txt_mode else None

    running = True
    paused = False

    total = taken = censored = errors = rate_limits = session_found = 0

    started_at = time.time()
    ended_at = None

    run_txt_total = len(usernames_to_check) if txt_mode else 0
    run_txt_name = txt_file_name if txt_mode else None

    stop_event.clear()
    pause_event.set()

    start_button.configure(state="disabled", fg_color=RED_DARK)
    pause_button.configure(state="normal", text="Ⅱ   PAUSE")
    stop_button.configure(state="normal")
    set_config_enabled(False)

    if txt_mode:
        progress_bar.configure(mode="determinate")
        progress_bar.set(0)
    else:
        progress_bar.configure(mode="indeterminate")
        progress_bar.start()

    set_status("RUNNING", RED)
    set_footer("TXT check running" if txt_mode else "Search running", GREEN)

    threading.Thread(
        target=search_worker,
        args=(length, usernames_to_check, charset_mode),
        daemon=True
    ).start()


def pause_search():

    global paused

    if not running:
        return

    if not paused:

        paused = True
        pause_event.clear()

        pause_button.configure(text="▶   RESUME")
        set_status("PAUSED", AMBER)
        set_footer("Search paused", AMBER)

        if not run_txt_name:
            progress_bar.stop()

    else:

        paused = False
        pause_event.set()

        pause_button.configure(text="Ⅱ   PAUSE")
        set_status("RUNNING", RED)
        set_footer("Search resumed", GREEN)

        if not run_txt_name:
            progress_bar.start()


def stop_search():

    if running:

        stop_event.set()
        pause_event.set()

        pause_button.configure(state="disabled")
        stop_button.configure(state="disabled")

        set_status("STOPPING", AMBER)


# ================= ATUALIZAÇÃO =================

pulse_tick = 0


def update_dashboard():

    global running, paused, ended_at
    global total, taken, censored, errors, rate_limits, session_found
    global pulse_tick

    while not events.empty():

        event = events.get()
        kind = event[0]

        if kind == "target":

            target_label.configure(text=event[1])

        elif kind == "result":

            _, result, username = event

            total += 1
            feed_add(result, username)

            if result == "VALID":

                session_found += 1

                if username not in validos_set:

                    validos_set.add(username)
                    validos.append(username)

                    captures_list.insert(0, "  " + username)

                    if empty_label.winfo_manager():
                        empty_label.place_forget()

                    try:
                        with open(VALID_FILE, "a", encoding="utf-8") as f:
                            f.write(username + "\n")
                    except OSError:
                        set_footer("Could not save results", RED)

                set_footer(f"Available: {username}", GREEN)

            elif result == "TAKEN":
                taken += 1

            elif result == "CENSORED":
                censored += 1

        elif kind == "error":

            errors += 1
            feed_add("ERROR", event[1])

        elif kind == "rate_limit":

            rate_limits += 1
            feed_add("RATE LIMIT", event[1])
            set_footer("Rate limit hit - waiting 30s before retrying", AMBER)

        elif kind == "worker_error":

            set_footer(f"Worker error: {event[1]}", RED)

        elif kind == "finished":

            was_stopped = event[1] if len(event) > 1 else False
            txt_run = run_txt_name is not None

            running = False
            paused = False
            ended_at = time.time()

            start_button.configure(state="normal", fg_color=RED)
            pause_button.configure(state="disabled", text="Ⅱ   PAUSE")
            stop_button.configure(state="disabled")
            set_config_enabled(True)

            progress_bar.stop()
            progress_bar.configure(mode="determinate")
            progress_bar.set(1 if txt_run and not was_stopped else 0)

            set_status("IDLE", DIM)
            target_label.configure(text="—")

            if txt_run and was_stopped:
                set_footer("TXT check stopped", MUTED)
            elif txt_run:
                set_footer("TXT check finished", GREEN)
            else:
                set_footer("Search stopped", MUTED)

    # Estatísticas
    elapsed = 0
    if started_at:
        elapsed = int((ended_at or time.time()) - started_at)

    hours, remainder = divmod(elapsed, 3600)
    minutes, seconds = divmod(remainder, 60)

    available_value.configure(text=str(len(validos)))
    available_caption.configure(text=f"+{session_found} this session")

    checked_value.configure(text=str(total))
    checked_caption.configure(text=f"{total / max(elapsed, 1):.2f} per second")

    taken_value.configure(text=str(taken))
    taken_caption.configure(text=f"{censored} censored")

    errors_value.configure(text=str(errors))
    errors_caption.configure(text=f"{rate_limits} rate limits")

    rate_value.configure(text=f"{total / max(elapsed, 1):.2f}")
    elapsed_value.configure(text=f"{hours:02}:{minutes:02}:{seconds:02}")
    hit_rate_value.configure(
        text=f"{session_found / total * 100:.1f}%" if total else "0.0%"
    )

    captures_count.configure(text=str(len(validos)))

    # Linha de progresso
    if running and run_txt_name:
        processed = total + errors
        progress_bar.set(processed / max(run_txt_total, 1))
        progress_caption.configure(text=f"TXT list  ·  {run_txt_name}")
        progress_count.configure(text=f"{processed} / {run_txt_total}")
    elif running:
        progress_caption.configure(
            text=f"Random  ·  {current_length()} chars  ·  {charset_var.get()}"
        )
        progress_count.configure(text="LIVE" if not paused else "PAUSED")
    elif selected_source() == "TXT":
        progress_caption.configure(
            text=f"TXT list  ·  {txt_file_name}" if txt_file_name
            else "TXT list  ·  no file loaded"
        )
        progress_count.configure(
            text=f"{len(txt_usernames)} names" if txt_usernames else ""
        )
    else:
        progress_caption.configure(
            text=f"Random  ·  {current_length()} chars  ·  {charset_var.get()}"
        )
        progress_count.configure(text="READY")

    # Ponto de status pulsando enquanto roda
    pulse_tick += 1
    if running and not paused:
        status_dot.configure(
            text_color=RED if (pulse_tick // 3) % 2 == 0 else RED_DARK
        )
    else:
        status_dot.configure(text_color=status_color)

    app.after(200, update_dashboard)


# ================= FECHAR =================

def close_app():

    stop_event.set()
    pause_event.set()
    app.destroy()


captures_list.bind("<Double-Button-1>", lambda _event: copy_selected())
app.protocol("WM_DELETE_WINDOW", close_app)

on_source_change()
refresh_chips()

app.after(200, update_dashboard)

if __name__ == "__main__":
    app.mainloop()
