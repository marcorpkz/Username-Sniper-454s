import sys
import os
import re
import json
import time
import queue
import random
import string
import locale
import threading
import subprocess
import shutil
import webbrowser
import base64
from xml.sax.saxutils import escape as xml_escape
from datetime import datetime, timezone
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
VIOLET = "#A68BF0"

FONT = "Segoe UI"
MONO = "Consolas"


def font(size, weight="normal"):
    return (FONT, size, weight)


# ================= APP =================

APP_NAME = "Username Sniper"
APP_VERSION = "1.0.0"
APP_ID = "45s.UsernameSniper"

# Repositório usado para procurar novas versões (Releases do GitHub)
GITHUB_REPO = "marcorpkz/Username-Sniper-454s"


# ================= ARQUIVOS =================

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

VALID_FILE = os.path.join(BASE_DIR, "validos.txt")
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")

# Arquivos que vão junto com o app (no .exe ficam em sys._MEIPASS)
RESOURCE_DIR = getattr(sys, "_MEIPASS", BASE_DIR)
WORDS_DIR = os.path.join(RESOURCE_DIR, "words")
ICON_ICO = os.path.join(RESOURCE_DIR, "assets", "icon.ico")
ICON_PNG = os.path.join(RESOURCE_DIR, "assets", "icon.png")


# ================= REGRAS E GERADORES =================

# Tipos de caracteres do modo aleatório: (letras, números, "_")
# O Roblox só aceita "_" como caractere especial (no máximo um, fora das pontas).
CHARSET_MODES = {
    "letters": (True, False, False),
    "numbers": (False, True, False),
    "letters_numbers": (True, True, False),
    "letters_us": (True, False, True),
    "numbers_us": (False, True, True),
    "all": (True, True, True),
}
CHARSET_CHIPS = {
    "letters": "a–z",
    "numbers": "0–9",
    "letters_numbers": "a–z 0–9",
    "letters_us": "a–z  _",
    "numbers_us": "0–9  _",
    "all": "a–z 0–9 _",
}
DEFAULT_CHARSET = "letters_numbers"

SOURCES = ("random", "pattern", "words", "txt")

DEFAULT_LENGTH = 4
MIN_LENGTH = 3
MAX_LENGTH = 20

MIN_DELAY = 1.0
MAX_DELAY = 10.0

FEED_LIMIT = 200

# Tentativas para achar um nome ainda não testado antes de considerar
# que todas as combinações das configurações já foram checadas
MAX_UNIQUE_TRIES = 5000

VOWELS = "aeiou"
CONSONANTS = "bcdfghjklmnpqrstvwxyz"

# Símbolos do modo padrão; qualquer outra letra/número/_ fica como está
PATTERN_TOKENS = {
    "?": string.ascii_lowercase,
    "#": string.digits,
    "*": string.ascii_lowercase + string.digits,
    "C": CONSONANTS,
    "V": VOWELS,
}
PATTERN_EXAMPLES = ("CVCV", "CVCVC", "CVCV##", "x?x?")

# Modo palavras
WORD_LANGS = ("en", "pt", "both")
WORD_VARIATIONS = ("plain", "num1", "num2", "us_num", "combo", "combo_us")
WORD_VARIATION_CHIPS = {
    "plain": "abc",
    "num1": "abc1",
    "num2": "abc12",
    "us_num": "abc_1",
    "combo": "abcxyz",
    "combo_us": "abc_xyz",
}
# Quantos caracteres cada variação soma à palavra (sem contar combinações)
WORD_SUFFIX_LENGTH = {"plain": 0, "num1": 1, "num2": 2, "us_num": 2}

USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_]{3,20}")
WEBHOOK_PATTERN = re.compile(
    r"https://(?:(?:canary|ptb)\.)?discord(?:app)?\.com/api/webhooks/\d+/[\w-]+/?"
)


def is_valid_username(name):
    """Regras do Roblox: 3-20 caracteres, a-z/0-9/_ e no máximo um _ fora das pontas."""
    return (
        USERNAME_PATTERN.fullmatch(name) is not None
        and name.count("_") <= 1
        and not name.startswith("_")
        and not name.endswith("_")
    )


def generate_username(length, mode=DEFAULT_CHARSET, pronounceable=False):

    use_letters, use_digits, use_underscore = CHARSET_MODES[mode]

    # O Roblox não diferencia maiúsculas: "AbC" e "abc" são o mesmo nome
    pool = ""
    if use_letters:
        pool += string.ascii_lowercase
    if use_digits:
        pool += string.digits

    while True:
        chars = random.choices(pool, k=length)

        # Roblox: no máximo um "_", e nunca no início ou no fim
        if use_underscore:
            chars[random.randint(1, length - 2)] = "_"

        # Pronunciável: as letras alternam entre consoante e vogal
        if pronounceable and use_letters:
            vowel_next = random.random() < 0.5
            for i, char in enumerate(chars):
                if char.isalpha():
                    chars[i] = random.choice(VOWELS if vowel_next else CONSONANTS)
                    vowel_next = not vowel_next

        # Garante que cada tipo escolhido aparece pelo menos uma vez
        if use_letters and not any(c.isalpha() for c in chars):
            continue
        if use_digits and not any(c.isdigit() for c in chars):
            continue

        return "".join(chars)


def pattern_error(pattern):
    """Retorna (chave_da_mensagem, argumentos) se o padrão for inválido, senão None."""

    if not pattern:
        return ("pat_empty", {})
    if not MIN_LENGTH <= len(pattern) <= MAX_LENGTH:
        return ("pat_length", {})

    for char in pattern:
        if char not in PATTERN_TOKENS and not re.fullmatch(r"[A-Za-z0-9_]", char):
            return ("pat_chars", {"c": char})

    if pattern.count("_") > 1:
        return ("pat_underscore_many", {})
    if pattern.startswith("_") or pattern.endswith("_"):
        return ("pat_underscore_edge", {})

    return None


def pattern_combinations(pattern):

    total_names = 1
    for char in pattern:
        total_names *= len(PATTERN_TOKENS.get(char, "x"))
    return total_names


def generate_from_pattern(pattern):
    return "".join(
        random.choice(PATTERN_TOKENS[char]) if char in PATTERN_TOKENS else char.lower()
        for char in pattern
    )


_word_cache = {}


def load_word_buckets(lang):
    """Palavras agrupadas por tamanho: {tamanho: [palavras]} (carrega uma vez)."""

    if lang in _word_cache:
        return _word_cache[lang]

    if lang == "both":
        buckets = {}
        for part in ("en", "pt"):
            for length, words in load_word_buckets(part).items():
                buckets.setdefault(length, []).extend(words)
        for length in buckets:
            buckets[length] = sorted(set(buckets[length]))
    else:
        buckets = {}
        path = os.path.join(WORDS_DIR, f"{lang}.txt")
        with open(path, "r", encoding="utf-8") as file:
            for line in file:
                word = line.strip().lower()
                if word.isascii() and word.isalpha() and MIN_LENGTH <= len(word) <= MAX_LENGTH:
                    buckets.setdefault(len(word), []).append(word)

    _word_cache[lang] = buckets
    return buckets


def _bucket_range(buckets, low, high):
    """Listas de palavras com tamanho entre low e high (inclusive)."""
    return [
        buckets[length] for length in range(max(low, MIN_LENGTH), high + 1)
        if buckets.get(length)
    ]


def _pick(lists):
    """Escolhe uma palavra aleatória, com chance igual para cada palavra."""
    chosen = random.choices(lists, weights=[len(words) for words in lists])[0]
    return random.choice(chosen)


def make_word_generator(lang, low, high, variation):
    """Retorna (gerador, quantidade de nomes possíveis) ou (None, 0) se nada servir."""

    buckets = load_word_buckets(lang)

    if variation in WORD_SUFFIX_LENGTH:
        extra = WORD_SUFFIX_LENGTH[variation]
        lists = _bucket_range(buckets, low - extra, high - extra)
        if not lists:
            return None, 0

        word_count = sum(len(words) for words in lists)

        if variation == "plain":
            return (lambda: _pick(lists)), word_count
        if variation == "num1":
            return (lambda: _pick(lists) + random.choice(string.digits)), word_count * 10
        if variation == "num2":
            return (lambda: _pick(lists) + f"{random.randint(0, 99):02d}"), word_count * 100
        return (lambda: _pick(lists) + "_" + random.choice(string.digits)), word_count * 10

    # Duas palavras juntas (com ou sem "_") cabendo no tamanho escolhido
    separator = "_" if variation == "combo_us" else ""
    sep_length = len(separator)

    first_options = []
    total_names = 0
    for first_length in range(MIN_LENGTH, high - sep_length - MIN_LENGTH + 1):
        firsts = buckets.get(first_length)
        if not firsts:
            continue
        seconds = _bucket_range(
            buckets,
            low - first_length - sep_length,
            high - first_length - sep_length
        )
        if not seconds:
            continue
        pair_count = len(firsts) * sum(len(words) for words in seconds)
        first_options.append((firsts, seconds, pair_count))
        total_names += pair_count

    if not first_options:
        return None, 0

    weights = [option[2] for option in first_options]

    def combo():
        firsts, seconds, _ = random.choices(first_options, weights=weights)[0]
        return random.choice(firsts) + separator + _pick(seconds)

    return combo, total_names


# ================= NOTIFICAÇÃO DO WINDOWS =================

# Usa o PowerShell para mostrar a notificação (toast) sem dependências extras.
# Se o registro abaixo funcionar, a notificação aparece como "Username Sniper";
# senão, aparece como "Windows PowerShell".
POWERSHELL_APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"
toast_app_id = POWERSHELL_APP_ID


def register_notification_app():
    """Registra nome e ícone do app para as notificações (só no usuário atual)."""

    global toast_app_id

    if sys.platform != "win32":
        return

    try:
        import winreg

        icon_path = ""
        if os.path.exists(ICON_PNG):
            # Copia o ícone para um lugar fixo (no .exe, ICON_PNG fica numa pasta temporária)
            local_dir = os.path.join(
                os.environ.get("LOCALAPPDATA", BASE_DIR), "UsernameSniper"
            )
            os.makedirs(local_dir, exist_ok=True)
            icon_path = os.path.join(local_dir, "icon.png")
            shutil.copyfile(ICON_PNG, icon_path)

        key_path = rf"Software\Classes\AppUserModelId\{APP_ID}"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_NAME)
            if icon_path:
                winreg.SetValueEx(key, "IconUri", 0, winreg.REG_SZ, icon_path)

        toast_app_id = APP_ID

    except (OSError, ImportError):
        toast_app_id = POWERSHELL_APP_ID


def show_windows_notification(title, message):

    if sys.platform != "win32":
        return

    toast_xml = (
        "<toast><visual><binding template='ToastGeneric'>"
        f"<text>{xml_escape(title)}</text><text>{xml_escape(message)}</text>"
        "</binding></visual><audio silent='true'/></toast>"
    )

    script = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, "
        "ContentType = WindowsRuntime] | Out-Null\n"
        "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, "
        "ContentType = WindowsRuntime] | Out-Null\n"
        "$xml = New-Object Windows.Data.Xml.Dom.XmlDocument\n"
        f"$xml.LoadXml(\"{toast_xml}\")\n"
        "$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)\n"
        "[Windows.UI.Notifications.ToastNotificationManager]::"
        f"CreateToastNotifier('{toast_app_id}').Show($toast)\n"
    )

    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")

    try:
        subprocess.Popen(
            ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except OSError:
        pass


# ================= ATUALIZAÇÕES =================

def version_tuple(text):
    return tuple(int(part) for part in re.findall(r"\d+", text)[:3])


def check_for_update():
    """Roda numa thread: avisa pela fila de eventos se houver versão nova no GitHub."""

    try:
        response = requests.get(
            f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest",
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "UsernameSniper",
            },
            timeout=8
        )
        if response.status_code != 200:
            return

        data = response.json()
        tag = str(data.get("tag_name") or "")
        url = str(data.get("html_url") or "")

        if (
            version_tuple(tag)
            and version_tuple(tag) > version_tuple(APP_VERSION)
            and url.startswith("https://github.com/")
        ):
            events.put(("update", tag.lstrip("vV"), url))

    except (requests.RequestException, ValueError, AttributeError):
        pass


# ================= TEXTOS (EN / PT) =================

STRINGS = {
    "en": {
        "dashboard": "Dashboard",
        "subtitle": "Real-time overview of your username hunt",
        "brand_sub": "BY 45s   •   @desnorte",
        "credits": "USERNAME SNIPER v{v}   •   DESIGNED BY 45s   •   ROBLOX: @desnorte",
        "update_available": "⬆   v{v} AVAILABLE",
        "check_updates": "Check for a new version when the app opens",
        "settings": "⚙   SETTINGS",

        "source": "SOURCE",
        "src_random": "RANDOM",
        "src_pattern": "PATTERN",
        "src_words": "WORDS",
        "src_txt": "TXT LIST",

        "word_lang": "WORD LIST",
        "wl_en": "English",
        "wl_pt": "Português",
        "wl_both": "Both",
        "word_length": "LENGTH",
        "word_length_value": "{lo}–{hi} chars",
        "min": "MIN",
        "max": "MAX",
        "variation": "VARIATION",
        "wv_plain": "Just the word",
        "wv_num1": "Word + 1 number",
        "wv_num2": "Word + 2 numbers",
        "wv_us_num": "Word + _ + number",
        "wv_combo": "Two words together",
        "wv_combo_us": "Two words with _",
        "words_none": "No words fit this length",
        "words_missing": "Word list not found (words/{lang}.txt)",
        "prog_words": "Words  ·  {lang}  ·  {lo}–{hi} chars  ·  {var}  ·  {n} possible",
        "fix_words": "No words fit these settings",

        "length": "LENGTH",
        "chars_n": "{n} chars",
        "characters": "CHARACTERS",
        "cs_letters": "Letters only",
        "cs_numbers": "Numbers only",
        "cs_letters_numbers": "Letters + Numbers",
        "cs_letters_us": "Letters + _",
        "cs_numbers_us": "Numbers + _",
        "cs_all": "Letters + Numbers + _",
        "pronounceable": "Pronounceable names",
        "pron_hint": "Mixes consonants and vowels, like kavo or ribu",
        "pron_needs_letters": "Only works with letters",
        "preview": "PREVIEW",

        "pattern": "PATTERN",
        "pattern_placeholder": "e.g. CVCV",
        "tokens": "SYMBOLS",
        "tok_letter": "any letter",
        "tok_digit": "any number",
        "tok_any": "letter or number",
        "tok_cons": "consonant",
        "tok_vowel": "vowel",
        "tok_literal": "stays as typed",
        "examples": "EXAMPLES",
        "n_possible": "{n} possible names",
        "pat_empty": "Type a pattern",
        "pat_length": "Must be 3 to 20 characters",
        "pat_chars": "Invalid character: {c}",
        "pat_underscore_many": "Only one _ is allowed",
        "pat_underscore_edge": "_ can't be at the start or the end",

        "file_none": "No file loaded",
        "file_hint": "One username per line",
        "choose_file": "CHOOSE .TXT FILE",
        "txt_note": "Names are checked in order. Duplicates and names that break Roblox rules are skipped.",
        "file_ready": "{n} ready",
        "skip_invalid": "{n} invalid",
        "skip_dup": "{n} duplicate",
        "skipped": "{items} skipped",
        "rules": "ROBLOX RULES",
        "rule_1": "3 to 20 characters",
        "rule_2": "Letters, numbers and _ only",
        "rule_3": "One _ at most, never at the ends",
        "rule_4": "Not case-sensitive (abc = ABC)",

        "start_search": "▶   START SEARCH",
        "start_txt": "▶   START TXT CHECK",
        "pause": "Ⅱ   PAUSE",
        "resume": "▶   RESUME",
        "stop": "■   STOP",
        "saved_to": "Saved to validos.txt",
        "open_file": "OPEN FILE  ↗",

        "st_idle": "IDLE",
        "st_running": "RUNNING",
        "st_paused": "PAUSED",
        "st_stopping": "STOPPING",

        "available": "AVAILABLE",
        "checked": "CHECKED",
        "taken": "TAKEN",
        "errors": "ERRORS",
        "cap_session": "+{n} this session",
        "cap_rate": "{r} per second",
        "cap_taken": "{c} censored · {b} blocked",
        "cap_errors": "{n} rate limits",

        "target": "CURRENT TARGET",
        "m_rate": "ATTEMPTS / S",
        "m_elapsed": "ELAPSED",
        "m_hit": "HIT RATE",

        "prog_random": "Random  ·  {n} chars  ·  {mode}",
        "prog_pron": "pronounceable",
        "prog_pattern": "Pattern  ·  {p}  ·  {n} possible",
        "prog_pattern_bad": "Pattern  ·  {error}",
        "prog_txt": "TXT list  ·  {f}",
        "prog_txt_none": "TXT list  ·  no file loaded",
        "live": "LIVE",
        "paused": "PAUSED",
        "ready_tag": "READY",
        "names_n": "{n} names",

        "live_feed": "Live feed",
        "last_n": "LAST {n}",
        "feed_placeholder": "Checks will appear here.",
        "fs_VALID": "VALID",
        "fs_TAKEN": "TAKEN",
        "fs_CENSORED": "CENSORED",
        "fs_BLOCKED": "BLOCKED",
        "fs_RATE_LIMIT": "RATE LIMIT",
        "fs_ERROR": "ERROR",

        "captures": "Captures",
        "dbl_click": "DOUBLE-CLICK TO COPY",
        "no_captures": "No captures yet",
        "captures_hint": "Available usernames will show up here",
        "copy_selected": "COPY SELECTED",
        "copy_all": "COPY ALL",
        "clear_all": "CLEAR ALL",

        "ready": "Ready",
        "stop_before_txt": "Stop the current search before loading a TXT file",
        "txt_dialog": "Select a TXT file with Roblox usernames",
        "txt_empty": "The selected TXT file is empty",
        "txt_none_valid": "No valid usernames in that file ({n} broke Roblox rules)",
        "txt_loaded": "Loaded {n} usernames from {f}",
        "txt_read_error": "Could not read TXT file: {e}",
        "results_path": "Results file: {p}",
        "copied": "Copied: {v}",
        "copied_n": "Copied {n} usernames",
        "clear_title": "Clear all results",
        "clear_body": "Delete all {n} saved usernames?\nThis also empties validos.txt.",
        "cleared": "All results cleared",
        "choose_txt_first": "Choose a .txt file first",
        "fix_pattern": "Fix the pattern first",
        "running_txt": "TXT check running",
        "running_search": "Search running",
        "paused_msg": "Search paused",
        "resumed": "Search resumed",
        "available_msg": "Available: {u}",
        "blocked_msg": "Blocked: {u} - {r}",
        "rate_limit_msg": "Rate limit hit - waiting 30s before retrying",
        "exhausted": "Every possible name for these settings was already checked - try another setting",
        "worker_error": "Worker error: {e}",
        "txt_stopped": "TXT check stopped",
        "txt_finished": "TXT check finished",
        "search_stopped": "Search stopped",
        "save_error": "Could not save results",
        "webhook_failed": "Discord notification failed ({e})",
        "settings_saved": "Settings saved",
        "restart_failed": "Could not restart: {e}",

        "settings_title": "Settings",
        "language": "LANGUAGE",
        "delay": "DELAY BETWEEN CHECKS",
        "delay_value": "{s} s",
        "delay_hint": "Lower is faster, but hits Roblox's rate limit more often.",
        "sound": "Play a sound when a name is found",
        "notify": "Windows notification when a name is found",
        "toast_title": "Username available!",
        "toast_body": "{u} is available on Roblox",
        "discord": "DISCORD WEBHOOK",
        "webhook_hint": "Get a message in your server whenever a name is found. Leave empty to turn it off.",
        "send_test": "SEND TEST",
        "test_sending": "Sending...",
        "test_ok": "Test message sent",
        "test_fail": "Failed ({e})",
        "webhook_invalid": "That doesn't look like a Discord webhook URL",
        "cancel": "CANCEL",
        "save": "SAVE",
        "restart_title": "Restart needed",
        "restart_body": "The language changes after a restart. Restart now?",

        "wh_found_title": "Username available!",
        "wh_found_body": "**`{u}`** is available on Roblox.",
        "wh_test_title": "Webhook connected",
        "wh_test_body": "You'll get a message here whenever the sniper finds an available username.",
    },
    "pt": {
        "dashboard": "Painel",
        "subtitle": "Visão geral em tempo real da sua caça de usernames",
        "brand_sub": "BY 45s   •   @desnorte",
        "credits": "USERNAME SNIPER v{v}   •   FEITO POR 45s   •   ROBLOX: @desnorte",
        "update_available": "⬆   v{v} DISPONÍVEL",
        "check_updates": "Procurar nova versão ao abrir o app",
        "settings": "⚙   CONFIGURAÇÕES",

        "source": "ORIGEM",
        "src_random": "ALEATÓRIO",
        "src_pattern": "PADRÃO",
        "src_words": "PALAVRAS",
        "src_txt": "LISTA TXT",

        "word_lang": "LISTA DE PALAVRAS",
        "wl_en": "English",
        "wl_pt": "Português",
        "wl_both": "As duas",
        "word_length": "TAMANHO",
        "word_length_value": "{lo}–{hi} caracteres",
        "min": "MÍN",
        "max": "MÁX",
        "variation": "VARIAÇÃO",
        "wv_plain": "Só a palavra",
        "wv_num1": "Palavra + 1 número",
        "wv_num2": "Palavra + 2 números",
        "wv_us_num": "Palavra + _ + número",
        "wv_combo": "Duas palavras juntas",
        "wv_combo_us": "Duas palavras com _",
        "words_none": "Nenhuma palavra cabe nesse tamanho",
        "words_missing": "Lista de palavras não encontrada (words/{lang}.txt)",
        "prog_words": "Palavras  ·  {lang}  ·  {lo}–{hi} caracteres  ·  {var}  ·  {n} possíveis",
        "fix_words": "Nenhuma palavra serve com essas configurações",

        "length": "TAMANHO",
        "chars_n": "{n} caracteres",
        "characters": "CARACTERES",
        "cs_letters": "Só letras",
        "cs_numbers": "Só números",
        "cs_letters_numbers": "Letras + números",
        "cs_letters_us": "Letras + _",
        "cs_numbers_us": "Números + _",
        "cs_all": "Letras + números + _",
        "pronounceable": "Nomes pronunciáveis",
        "pron_hint": "Alterna consoantes e vogais, tipo kavo ou ribu",
        "pron_needs_letters": "Só funciona com letras",
        "preview": "PRÉVIA",

        "pattern": "PADRÃO",
        "pattern_placeholder": "ex.: CVCV",
        "tokens": "SÍMBOLOS",
        "tok_letter": "qualquer letra",
        "tok_digit": "qualquer número",
        "tok_any": "letra ou número",
        "tok_cons": "consoante",
        "tok_vowel": "vogal",
        "tok_literal": "fica como está",
        "examples": "EXEMPLOS",
        "n_possible": "{n} nomes possíveis",
        "pat_empty": "Digite um padrão",
        "pat_length": "Precisa ter de 3 a 20 caracteres",
        "pat_chars": "Caractere inválido: {c}",
        "pat_underscore_many": "Só um _ é permitido",
        "pat_underscore_edge": "O _ não pode ficar no começo nem no fim",

        "file_none": "Nenhum arquivo carregado",
        "file_hint": "Um username por linha",
        "choose_file": "ESCOLHER ARQUIVO .TXT",
        "txt_note": "Os nomes são checados em ordem. Duplicados e nomes fora das regras do Roblox são pulados.",
        "file_ready": "{n} prontos",
        "skip_invalid": "{n} inválidos",
        "skip_dup": "{n} duplicados",
        "skipped": "{items} pulados",
        "rules": "REGRAS DO ROBLOX",
        "rule_1": "De 3 a 20 caracteres",
        "rule_2": "Só letras, números e _",
        "rule_3": "No máximo um _, nunca nas pontas",
        "rule_4": "Maiúsculas não importam (abc = ABC)",

        "start_search": "▶   INICIAR BUSCA",
        "start_txt": "▶   CHECAR LISTA",
        "pause": "Ⅱ   PAUSAR",
        "resume": "▶   CONTINUAR",
        "stop": "■   PARAR",
        "saved_to": "Salvo em validos.txt",
        "open_file": "ABRIR ARQUIVO  ↗",

        "st_idle": "PARADO",
        "st_running": "RODANDO",
        "st_paused": "PAUSADO",
        "st_stopping": "PARANDO",

        "available": "DISPONÍVEIS",
        "checked": "CHECADOS",
        "taken": "EM USO",
        "errors": "ERROS",
        "cap_session": "+{n} nesta sessão",
        "cap_rate": "{r} por segundo",
        "cap_taken": "{c} censurados · {b} bloq.",
        "cap_errors": "{n} rate limits",

        "target": "ALVO ATUAL",
        "m_rate": "TENTATIVAS / S",
        "m_elapsed": "TEMPO",
        "m_hit": "TAXA DE ACERTO",

        "prog_random": "Aleatório  ·  {n} caracteres  ·  {mode}",
        "prog_pron": "pronunciável",
        "prog_pattern": "Padrão  ·  {p}  ·  {n} possíveis",
        "prog_pattern_bad": "Padrão  ·  {error}",
        "prog_txt": "Lista TXT  ·  {f}",
        "prog_txt_none": "Lista TXT  ·  nenhum arquivo carregado",
        "live": "AO VIVO",
        "paused": "PAUSADO",
        "ready_tag": "PRONTO",
        "names_n": "{n} nomes",

        "live_feed": "Feed ao vivo",
        "last_n": "ÚLTIMOS {n}",
        "feed_placeholder": "As checagens aparecem aqui.",
        "fs_VALID": "LIVRE",
        "fs_TAKEN": "EM USO",
        "fs_CENSORED": "CENSURADO",
        "fs_BLOCKED": "BLOQUEADO",
        "fs_RATE_LIMIT": "RATE LIMIT",
        "fs_ERROR": "ERRO",

        "captures": "Capturas",
        "dbl_click": "DOIS CLIQUES PARA COPIAR",
        "no_captures": "Nenhuma captura ainda",
        "captures_hint": "Os usernames disponíveis vão aparecer aqui",
        "copy_selected": "COPIAR",
        "copy_all": "COPIAR TODOS",
        "clear_all": "LIMPAR TUDO",

        "ready": "Pronto",
        "stop_before_txt": "Pare a busca atual antes de carregar um arquivo TXT",
        "txt_dialog": "Escolha um arquivo TXT com usernames do Roblox",
        "txt_empty": "O arquivo TXT escolhido está vazio",
        "txt_none_valid": "Nenhum username válido nesse arquivo ({n} fora das regras do Roblox)",
        "txt_loaded": "{n} usernames carregados de {f}",
        "txt_read_error": "Não foi possível ler o arquivo TXT: {e}",
        "results_path": "Arquivo de resultados: {p}",
        "copied": "Copiado: {v}",
        "copied_n": "{n} usernames copiados",
        "clear_title": "Limpar resultados",
        "clear_body": "Apagar todos os {n} usernames salvos?\nIsso também esvazia o validos.txt.",
        "cleared": "Todos os resultados foram apagados",
        "choose_txt_first": "Escolha um arquivo .txt primeiro",
        "fix_pattern": "Corrija o padrão primeiro",
        "running_txt": "Checando a lista TXT",
        "running_search": "Busca em andamento",
        "paused_msg": "Busca pausada",
        "resumed": "Busca retomada",
        "available_msg": "Disponível: {u}",
        "blocked_msg": "Bloqueado: {u} - {r}",
        "rate_limit_msg": "Rate limit atingido - esperando 30s para tentar de novo",
        "exhausted": "Todos os nomes possíveis com essas configurações já foram checados - tente outra configuração",
        "worker_error": "Erro na busca: {e}",
        "txt_stopped": "Checagem da lista interrompida",
        "txt_finished": "Checagem da lista concluída",
        "search_stopped": "Busca parada",
        "save_error": "Não foi possível salvar os resultados",
        "webhook_failed": "Falha ao avisar no Discord ({e})",
        "settings_saved": "Configurações salvas",
        "restart_failed": "Não foi possível reiniciar: {e}",

        "settings_title": "Configurações",
        "language": "IDIOMA",
        "delay": "INTERVALO ENTRE CHECAGENS",
        "delay_value": "{s} s",
        "delay_hint": "Menor é mais rápido, mas bate no limite do Roblox com mais frequência.",
        "sound": "Tocar um som quando achar um nome",
        "notify": "Notificação do Windows quando achar um nome",
        "toast_title": "Username disponível!",
        "toast_body": "{u} está disponível no Roblox",
        "discord": "WEBHOOK DO DISCORD",
        "webhook_hint": "Receba uma mensagem no seu servidor sempre que achar um nome. Deixe vazio para desligar.",
        "send_test": "ENVIAR TESTE",
        "test_sending": "Enviando...",
        "test_ok": "Mensagem de teste enviada",
        "test_fail": "Falhou ({e})",
        "webhook_invalid": "Isso não parece uma URL de webhook do Discord",
        "cancel": "CANCELAR",
        "save": "SALVAR",
        "restart_title": "Reiniciar",
        "restart_body": "O idioma muda depois de reiniciar. Reiniciar agora?",

        "wh_found_title": "Username disponível!",
        "wh_found_body": "**`{u}`** está disponível no Roblox.",
        "wh_test_title": "Webhook conectado",
        "wh_test_body": "Você vai receber uma mensagem aqui sempre que o sniper achar um username disponível.",
    },
}

LANGUAGE_NAMES = {"en": "English", "pt": "Português"}


# ================= CONFIGURAÇÃO SALVA =================

def system_language():
    try:
        name = (locale.getlocale()[0] or "").lower()
    except (ValueError, TypeError):
        name = ""
    return "pt" if name.startswith("pt") or "portuguese" in name else "en"


DEFAULT_CONFIG = {
    "language": system_language(),
    "delay": 2.0,
    "sound": True,
    "webhook_url": "",
    "source": "random",
    "length": DEFAULT_LENGTH,
    "charset": DEFAULT_CHARSET,
    "pronounceable": False,
    "pattern": "CVCV",
    "notify": True,
    "check_updates": True,
    "word_lang": "both",
    "word_min": 4,
    "word_max": 8,
    "word_variation": "plain",
}


def load_config():

    loaded = dict(DEFAULT_CONFIG)

    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError):
        data = {}

    if isinstance(data, dict):
        for key, default in DEFAULT_CONFIG.items():
            value = data.get(key)
            if isinstance(default, bool):
                if isinstance(value, bool):
                    loaded[key] = value
            elif isinstance(default, (int, float)):
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    loaded[key] = type(default)(value)
            elif isinstance(value, type(default)):
                loaded[key] = value

    # Corrige valores fora do esperado
    if loaded["language"] not in STRINGS:
        loaded["language"] = "en"
    if loaded["source"] not in SOURCES:
        loaded["source"] = "random"
    if loaded["charset"] not in CHARSET_MODES:
        loaded["charset"] = DEFAULT_CHARSET
    loaded["delay"] = min(max(loaded["delay"], MIN_DELAY), MAX_DELAY)
    loaded["length"] = min(max(loaded["length"], MIN_LENGTH), MAX_LENGTH)
    loaded["pattern"] = loaded["pattern"][:MAX_LENGTH]
    if loaded["word_lang"] not in WORD_LANGS:
        loaded["word_lang"] = "both"
    if loaded["word_variation"] not in WORD_VARIATIONS:
        loaded["word_variation"] = "plain"
    loaded["word_min"] = min(max(loaded["word_min"], MIN_LENGTH), MAX_LENGTH)
    loaded["word_max"] = min(max(loaded["word_max"], loaded["word_min"]), MAX_LENGTH)

    return loaded


def save_config():

    temp_file = CONFIG_FILE + ".tmp"

    try:
        with open(temp_file, "w", encoding="utf-8") as file:
            json.dump(config, file, indent=2, ensure_ascii=False)
        os.replace(temp_file, CONFIG_FILE)
    except OSError:
        pass


config = load_config()
LANG = config["language"]


def tr(key, **kwargs):
    text = STRINGS[LANG].get(key) or STRINGS["en"][key]
    return text.format(**kwargs) if kwargs else text


def fmt_int(number):
    text = f"{number:,}"
    return text.replace(",", ".") if LANG == "pt" else text


# ================= ESTADO =================

events = queue.Queue()
stop_event = threading.Event()
pause_event = threading.Event()
pause_event.set()

running = False
paused = False

total = 0
taken = 0
censored = 0
blocked = 0
errors = 0
rate_limits = 0
session_found = 0
started_at = None
ended_at = None

run_source = None
run_caption = ""
run_txt_total = 0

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

def next_unique_username(name_factory, seen):

    for _ in range(MAX_UNIQUE_TRIES):
        username = name_factory()
        if username not in seen:
            seen.add(username)
            return username

    return None


def play_alert():
    try:
        import winsound
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
    except (ImportError, RuntimeError):
        pass


def search_worker(name_factory=None, usernames_to_check=None, skip_names=()):

    session = requests.Session()
    txt_mode = usernames_to_check is not None
    username_iterator = iter(usernames_to_check) if txt_mode else None
    retry_username = None

    # Nomes já testados nesta sessão (e os já salvos) não são sorteados de novo
    seen = set(skip_names)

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
                username = next_unique_username(name_factory, seen)
                if username is None:
                    events.put(("exhausted", None))
                    break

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
                data = response.json()
                code = data.get("code")

                if code == 0:
                    events.put(("result", "VALID", username))
                    if config["sound"]:
                        play_alert()
                elif code == 1:
                    events.put(("result", "TAKEN", username))
                elif code == 2:
                    events.put(("result", "CENSORED", username))
                elif isinstance(code, int):
                    # Recusado por outra regra (ex.: informação pessoal);
                    # a mensagem do Roblox explica o motivo
                    events.put((
                        "result", "BLOCKED", username,
                        data.get("message") or f"code {code}"
                    ))
                else:
                    events.put(("error", username))

            except (requests.RequestException, ValueError):
                events.put(("error", username))

            # Intervalo entre verificações (ajustável); STOP interrompe a espera.
            if stop_event.wait(config["delay"]):
                break

    except Exception as exc:
        events.put(("worker_error", str(exc)))
    finally:
        session.close()
        events.put(("finished", stop_event.is_set()))


# ================= DISCORD =================

def is_webhook_url(url):
    return WEBHOOK_PATTERN.fullmatch(url) is not None


def send_webhook(url, title, description, event_kind):
    """Roda numa thread; o resultado volta pela fila de eventos."""

    payload = {
        "username": "Username Sniper",
        "embeds": [{
            "title": title,
            "description": description,
            "color": 0xF01830,
            "footer": {"text": "Username Sniper  •  by 45s  •  @desnorte"},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }],
    }

    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code >= 400:
            # Não mostra a URL (ela contém o token do webhook)
            events.put((event_kind, False, f"HTTP {response.status_code}"))
        else:
            events.put((event_kind, True, None))
    except requests.RequestException as error:
        events.put((event_kind, False, type(error).__name__))


def notify_discord(username):

    url = config["webhook_url"]

    if not url:
        return

    threading.Thread(
        target=send_webhook,
        args=(
            url,
            tr("wh_found_title"),
            tr("wh_found_body", u=username),
            "webhook_found"
        ),
        daemon=True
    ).start()


# ================= JANELA =================

if sys.platform == "win32":
    try:
        import ctypes
        # Agrupa a janela com o ícone próprio na barra de tarefas
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except (AttributeError, OSError):
        pass

app = ctk.CTk(fg_color=BG)
app.title(f"{APP_NAME} v{APP_VERSION}  |  by 45s  •  @desnorte")

if os.path.exists(ICON_ICO):
    try:
        app.iconbitmap(ICON_ICO)
    except tk.TclError:
        pass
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


def chip_button(parent, text, command, height=36):
    return ctk.CTkButton(
        parent,
        text=text,
        height=height,
        width=10,
        corner_radius=9,
        border_width=1,
        fg_color=FIELD,
        hover_color=FIELD_HOVER,
        border_color=BORDER,
        text_color=MUTED,
        text_color_disabled=DIM,
        font=font(12, "bold"),
        command=command
    )


def make_preview(parent):

    box = ctk.CTkFrame(parent, fg_color=FIELD, corner_radius=10, height=46)
    box.pack(fill="x", pady=(14, 0))
    box.pack_propagate(False)

    small_label(box, tr("preview")).pack(side="left", padx=(14, 0))

    label = ctk.CTkLabel(
        box,
        text="",
        text_color=WHITE,
        font=(MONO, 15, "bold"),
        cursor="hand2"
    )
    label.pack(side="right", padx=(0, 14))
    label.bind("<Button-1>", lambda _event: refresh_preview())

    return label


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
brand.pack(fill="x", padx=SIDE_PAD, pady=(26, 0))

LOGO_PNG = os.path.join(RESOURCE_DIR, "assets", "logo.png")

try:
    from PIL import Image as PILImage

    logo_image = ctk.CTkImage(
        light_image=PILImage.open(LOGO_PNG), dark_image=PILImage.open(LOGO_PNG),
        size=(50, 50)
    )
    ctk.CTkLabel(brand, text="", image=logo_image).pack(side="left")

except (ImportError, OSError):
    # Sem o Pillow ou sem o arquivo: usa o quadrado vermelho simples
    logo_box = ctk.CTkFrame(
        brand, width=48, height=48, fg_color=RED, corner_radius=12
    )
    logo_box.pack(side="left")
    logo_box.pack_propagate(False)

    ctk.CTkLabel(
        logo_box, text="45s", text_color=WHITE, font=font(15, "bold")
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
    text=tr("brand_sub"),
    text_color=DIM,
    font=font(10, "bold"),
    height=16
).pack(anchor="w")


# Origem dos nomes
small_label(sidebar, tr("source")).pack(anchor="w", padx=SIDE_PAD, pady=(30, 8))

SOURCE_LABELS = {source: tr(f"src_{source}") for source in SOURCES}

source_switch = ctk.CTkSegmentedButton(
    sidebar,
    values=[SOURCE_LABELS[source] for source in SOURCES],
    command=lambda _value: on_source_change(),
    height=40,
    corner_radius=10,
    border_width=3,
    font=font(11, "bold"),
    fg_color=FIELD,
    selected_color=RED_DARK,
    selected_hover_color=RED,
    unselected_color=FIELD,
    unselected_hover_color=FIELD_HOVER,
    text_color=WHITE,
    text_color_disabled=DIM
)
source_switch.pack(fill="x", padx=SIDE_PAD)
source_switch.set(SOURCE_LABELS[config["source"]])

source_body = ctk.CTkFrame(sidebar, fg_color="transparent")
source_body.pack(fill="x", padx=SIDE_PAD, pady=(22, 0))


# ---- Painel do modo aleatório ----

random_panel = ctk.CTkFrame(source_body, fg_color="transparent")

length_header = ctk.CTkFrame(random_panel, fg_color="transparent")
length_header.pack(fill="x")

small_label(length_header, tr("length")).pack(side="left")

length_value_label = ctk.CTkLabel(
    length_header,
    text="",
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
    button_color=RED,
    button_hover_color=RED_HOVER,
    progress_color=RED_DARK,
    fg_color=FIELD
)
length_slider.set(config["length"])
length_slider.pack(fill="x", pady=(10, 2))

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

small_label(random_panel, tr("characters")).pack(anchor="w", pady=(18, 10))

charset_var = tk.StringVar(value=config["charset"])

chip_grid = ctk.CTkFrame(random_panel, fg_color="transparent")
chip_grid.pack(fill="x")
for col in range(3):
    chip_grid.grid_columnconfigure(col, weight=1, uniform="chips")

chips = {}
for index, mode in enumerate(CHARSET_MODES):
    chip = chip_button(
        chip_grid, CHARSET_CHIPS[mode], lambda m=mode: select_charset(m)
    )
    chip.grid(
        row=index // 3, column=index % 3,
        sticky="ew",
        padx=(0 if index % 3 == 0 else 6, 0),
        pady=(0 if index < 3 else 6, 0)
    )
    chips[mode] = chip

charset_caption = ctk.CTkLabel(
    random_panel, text="", text_color=MUTED, font=font(11), height=18
)
charset_caption.pack(anchor="w", pady=(8, 0))

pronounce_var = tk.BooleanVar(value=config["pronounceable"])

pronounce_switch = ctk.CTkSwitch(
    random_panel,
    text=tr("pronounceable"),
    variable=pronounce_var,
    onvalue=True,
    offvalue=False,
    command=lambda: refresh_preview(),
    switch_width=38,
    switch_height=20,
    progress_color=RED,
    button_color=WHITE,
    button_hover_color=WHITE,
    fg_color=FIELD_HOVER,
    text_color=WHITE,
    text_color_disabled=DIM,
    font=font(12, "bold")
)
pronounce_switch.pack(anchor="w", pady=(14, 0))

pronounce_hint = ctk.CTkLabel(
    random_panel, text="", text_color=DIM, font=font(11), height=16
)
pronounce_hint.pack(anchor="w", padx=(48, 0))

random_preview = make_preview(random_panel)


# ---- Painel do modo padrão ----

pattern_panel = ctk.CTkFrame(source_body, fg_color="transparent")

small_label(pattern_panel, tr("pattern")).pack(anchor="w")

pattern_var = tk.StringVar(value=config["pattern"])

pattern_entry = ctk.CTkEntry(
    pattern_panel,
    textvariable=pattern_var,
    height=42,
    corner_radius=10,
    border_width=1,
    fg_color=FIELD,
    border_color=BORDER,
    text_color=WHITE,
    font=(MONO, 17, "bold")
)
pattern_entry.pack(fill="x", pady=(8, 0))

pattern_info = ctk.CTkLabel(
    pattern_panel, text="", text_color=MUTED, font=font(11), height=18
)
pattern_info.pack(anchor="w", pady=(6, 0))

legend = ctk.CTkFrame(
    pattern_panel, fg_color=CARD_2, corner_radius=12,
    border_width=1, border_color=BORDER
)
legend.pack(fill="x", pady=(12, 0))

small_label(legend, tr("tokens")).pack(anchor="w", padx=14, pady=(12, 4))

legend_grid = ctk.CTkFrame(legend, fg_color="transparent")
legend_grid.pack(fill="x", padx=14, pady=(0, 12))
legend_grid.grid_columnconfigure((1, 3), weight=1)

LEGEND = (
    ("?", "tok_letter"), ("#", "tok_digit"),
    ("*", "tok_any"), ("C", "tok_cons"),
    ("V", "tok_vowel"), ("x_1", "tok_literal"),
)

for index, (token, key) in enumerate(LEGEND):
    row, col = index // 2, (index % 2) * 2
    ctk.CTkLabel(
        legend_grid, text=token, text_color=RED, font=(MONO, 13, "bold"),
        width=28, height=20, anchor="w"
    ).grid(row=row, column=col, sticky="w")
    ctk.CTkLabel(
        legend_grid, text=tr(key), text_color=MUTED, font=font(11),
        height=20, anchor="w"
    ).grid(row=row, column=col + 1, sticky="w", padx=(4, 8))

small_label(pattern_panel, tr("examples")).pack(anchor="w", pady=(14, 8))

examples_row = ctk.CTkFrame(pattern_panel, fg_color="transparent")
examples_row.pack(fill="x")
examples_row.grid_columnconfigure(
    tuple(range(len(PATTERN_EXAMPLES))), weight=1, uniform="examples"
)

example_chips = []
for index, example in enumerate(PATTERN_EXAMPLES):
    example_chip = chip_button(
        examples_row, example, lambda e=example: pattern_var.set(e), height=32
    )
    example_chip.configure(font=(MONO, 12, "bold"))
    example_chip.grid(
        row=0, column=index, sticky="ew", padx=(0 if index == 0 else 6, 0)
    )
    example_chips.append(example_chip)

pattern_preview = make_preview(pattern_panel)


# ---- Painel do modo palavras ----

words_panel = ctk.CTkFrame(source_body, fg_color="transparent")

small_label(words_panel, tr("word_lang")).pack(anchor="w")

word_lang_var = tk.StringVar(value=config["word_lang"])

word_lang_row = ctk.CTkFrame(words_panel, fg_color="transparent")
word_lang_row.pack(fill="x", pady=(8, 0))
word_lang_row.grid_columnconfigure((0, 1, 2), weight=1, uniform="wordlang")

word_lang_chips = {}
for index, lang in enumerate(WORD_LANGS):
    lang_chip = chip_button(
        word_lang_row, tr(f"wl_{lang}"), lambda l=lang: select_word_lang(l), height=34
    )
    lang_chip.grid(row=0, column=index, sticky="ew", padx=(0 if index == 0 else 6, 0))
    word_lang_chips[lang] = lang_chip

word_length_header = ctk.CTkFrame(words_panel, fg_color="transparent")
word_length_header.pack(fill="x", pady=(18, 0))

small_label(word_length_header, tr("word_length")).pack(side="left")

word_length_label = ctk.CTkLabel(
    word_length_header, text="", text_color=RED, font=font(12, "bold"), height=18
)
word_length_label.pack(side="right")


def make_range_slider(label_key, value, command):

    row = ctk.CTkFrame(words_panel, fg_color="transparent")
    row.pack(fill="x", pady=(8, 0))

    ctk.CTkLabel(
        row, text=tr(label_key), text_color=DIM, font=font(10, "bold"),
        width=34, height=16, anchor="w"
    ).pack(side="left")

    slider = ctk.CTkSlider(
        row,
        from_=MIN_LENGTH,
        to=MAX_LENGTH,
        number_of_steps=MAX_LENGTH - MIN_LENGTH,
        command=command,
        height=16,
        button_color=RED,
        button_hover_color=RED_HOVER,
        progress_color=RED_DARK,
        fg_color=FIELD
    )
    slider.set(value)
    slider.pack(side="left", fill="x", expand=True)

    return slider


word_min_slider = make_range_slider(
    "min", config["word_min"], lambda value: on_word_length_change("min")
)
word_max_slider = make_range_slider(
    "max", config["word_max"], lambda value: on_word_length_change("max")
)

small_label(words_panel, tr("variation")).pack(anchor="w", pady=(18, 8))

word_variation_var = tk.StringVar(value=config["word_variation"])

variation_grid = ctk.CTkFrame(words_panel, fg_color="transparent")
variation_grid.pack(fill="x")
variation_grid.grid_columnconfigure((0, 1, 2), weight=1, uniform="variation")

variation_chips = {}
for index, variation in enumerate(WORD_VARIATIONS):
    variation_chip = chip_button(
        variation_grid, WORD_VARIATION_CHIPS[variation],
        lambda v=variation: select_word_variation(v), height=32
    )
    variation_chip.configure(font=(MONO, 12, "bold"))
    variation_chip.grid(
        row=index // 3, column=index % 3, sticky="ew",
        padx=(0 if index % 3 == 0 else 6, 0),
        pady=(0 if index < 3 else 6, 0)
    )
    variation_chips[variation] = variation_chip

words_info = ctk.CTkLabel(
    words_panel, text="", text_color=MUTED, font=font(11), height=18
)
words_info.pack(anchor="w", pady=(8, 0))

words_preview = make_preview(words_panel)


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
    text=tr("file_none"),
    text_color=WHITE,
    font=font(13, "bold"),
    height=20,
    anchor="w"
)
file_name_label.pack(fill="x")

file_count_label = ctk.CTkLabel(
    file_text,
    text=tr("file_hint"),
    text_color=MUTED,
    font=font(11),
    height=18,
    anchor="w"
)
file_count_label.pack(fill="x")

choose_file_button = ctk.CTkButton(
    txt_panel,
    text=tr("choose_file"),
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
    text=tr("txt_note"),
    text_color=DIM,
    font=font(11),
    wraplength=280,
    justify="left",
    anchor="w"
).pack(fill="x", pady=(10, 0))

rules_card = ctk.CTkFrame(
    txt_panel, fg_color=CARD_2, corner_radius=12,
    border_width=1, border_color=BORDER
)
rules_card.pack(fill="x", pady=(18, 0))

small_label(rules_card, tr("rules")).pack(anchor="w", padx=16, pady=(14, 6))

RULE_KEYS = ("rule_1", "rule_2", "rule_3", "rule_4")

for index, rule_key in enumerate(RULE_KEYS):
    rule_row = ctk.CTkFrame(rules_card, fg_color="transparent")
    rule_row.pack(
        fill="x", padx=16,
        pady=(0, 14 if index == len(RULE_KEYS) - 1 else 0)
    )
    ctk.CTkLabel(
        rule_row, text="✓", text_color=GREEN, font=font(11, "bold"),
        width=14, height=20
    ).pack(side="left")
    ctk.CTkLabel(
        rule_row, text=tr(rule_key), text_color=MUTED, font=font(11), height=20
    ).pack(side="left", padx=(6, 0))


# ---- Controles (rodapé da barra lateral) ----

side_footer = ctk.CTkFrame(sidebar, fg_color="transparent")
side_footer.pack(side="bottom", fill="x", padx=SIDE_PAD, pady=(0, 22))

start_button = ctk.CTkButton(
    side_footer,
    text=tr("start_search"),
    height=52,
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
    text=tr("pause"),
    height=42,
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
    text=tr("stop"),
    height=42,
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
results_row.pack(fill="x", pady=(14, 0))

ctk.CTkLabel(
    results_row,
    text=tr("saved_to"),
    text_color=DIM,
    font=font(11),
    height=18
).pack(side="left")

ctk.CTkButton(
    results_row,
    text=tr("open_file"),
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
).pack(fill="x", pady=(0, 20), before=start_button)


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
    text=tr("dashboard"),
    text_color=WHITE,
    font=font(28, "bold"),
    height=36
).grid(row=0, column=0, sticky="w")

ctk.CTkLabel(
    header,
    text=tr("subtitle"),
    text_color=MUTED,
    font=font(12),
    height=18
).grid(row=1, column=0, sticky="w")

update_button = ctk.CTkButton(
    header,
    text="",
    width=10,
    height=40,
    corner_radius=20,
    fg_color=GREEN_SOFT,
    hover_color="#164031",
    border_width=1,
    border_color=GREEN,
    text_color=GREEN,
    font=font(12, "bold")
)
update_url = None

ctk.CTkButton(
    header,
    text=tr("settings"),
    width=10,
    height=40,
    corner_radius=20,
    fg_color=CARD,
    hover_color=FIELD_HOVER,
    border_width=1,
    border_color=BORDER,
    text_color=WHITE,
    font=font(12, "bold"),
    command=lambda: open_settings()
).grid(row=0, column=2, rowspan=2, sticky="e", padx=(0, 10))

status_pill = ctk.CTkFrame(
    header,
    fg_color=CARD,
    corner_radius=20,
    border_width=1,
    border_color=BORDER
)
status_pill.grid(row=0, column=3, rowspan=2, sticky="e")

status_dot = ctk.CTkLabel(
    status_pill, text="●", text_color=DIM, font=font(15), width=12, height=22
)
status_dot.pack(side="left", padx=(16, 8), pady=8)

status_text = ctk.CTkLabel(
    status_pill, text=tr("st_idle"), text_color=WHITE,
    font=font(12, "bold"), height=22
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


available_value, available_caption = create_stat(tr("available"), GREEN, 0, highlight=True)
checked_value, checked_caption = create_stat(tr("checked"), RED, 1)
taken_value, taken_caption = create_stat(tr("taken"), MUTED, 2)
errors_value, errors_caption = create_stat(tr("errors"), AMBER, 3)


# ---- Alvo atual ----

target_card = card(main)
target_card.grid(row=2, column=0, sticky="ew", pady=(14, 0))

target_inner = ctk.CTkFrame(target_card, fg_color="transparent")
target_inner.pack(fill="x", padx=22, pady=(18, 18))
target_inner.grid_columnconfigure(0, weight=1)

target_left = ctk.CTkFrame(target_inner, fg_color="transparent")
target_left.grid(row=0, column=0, sticky="w")

small_label(target_left, tr("target")).pack(anchor="w")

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


rate_value = create_metric(1, tr("m_rate"))
elapsed_value = create_metric(2, tr("m_elapsed"))
hit_rate_value = create_metric(3, tr("m_hit"))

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

feed_header = panel_header(feed_inner, tr("live_feed"))

ctk.CTkLabel(
    feed_header,
    text=tr("last_n", n=FEED_LIMIT),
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
feed.tag_config("blocked", foreground=VIOLET)
feed.tag_config("reason", foreground=DIM)
feed.tag_config("name", foreground=WHITE)
feed.tag_config("placeholder", foreground=DIM)

feed.insert("1.0", "\n  " + tr("feed_placeholder"), "placeholder")
feed.configure(state="disabled")
feed_count = 0


# Capturas
captures_panel = card(content)
captures_panel.grid(row=0, column=1, sticky="nsew", padx=(7, 0))

captures_inner = ctk.CTkFrame(captures_panel, fg_color="transparent")
captures_inner.pack(fill="both", expand=True, padx=20, pady=18)

captures_header = panel_header(captures_inner, tr("captures"))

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
    text=tr("dbl_click"),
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
    empty_label, text=tr("no_captures"), text_color=MUTED,
    font=font(14, "bold"), height=22
).pack(pady=(6, 0))
ctk.CTkLabel(
    empty_label, text=tr("captures_hint"),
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
    text=tr("copy_selected"),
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
    text=tr("copy_all"),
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
    text=tr("clear_all"),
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
    footer, text=tr("ready"), text_color=MUTED, font=font(11), height=18
)
footer_status.pack(side="left")

ctk.CTkLabel(
    footer,
    text=tr("credits", v=APP_VERSION),
    text_color=DIM,
    font=font(10, "bold"),
    height=18
).pack(side="right")


# ================= AÇÕES DA INTERFACE =================

def set_footer(text, color=MUTED):
    footer_status.configure(text=text, text_color=color)


def current_length():
    return int(round(length_slider.get()))


def selected_source():
    label = source_switch.get()
    for source, source_label in SOURCE_LABELS.items():
        if source_label == label:
            return source
    return "random"


def current_pattern():
    return pattern_var.get().strip()


def word_settings():
    lo = int(round(word_min_slider.get()))
    hi = int(round(word_max_slider.get()))
    return word_lang_var.get(), lo, hi, word_variation_var.get()


def current_word_generator():
    """(gerador, quantidade, mensagem de erro) para o modo palavras."""

    lang, lo, hi, variation = word_settings()

    try:
        generator, count = make_word_generator(lang, lo, hi, variation)
    except OSError:
        missing = "en" if lang == "both" else lang
        return None, 0, tr("words_missing", lang=missing)

    if generator is None:
        return None, 0, tr("words_none")

    return generator, count, None


def words_caption():

    _generator, count, error = current_word_generator()
    if error:
        return error

    lang, lo, hi, variation = word_settings()
    return tr(
        "prog_words",
        lang=tr(f"wl_{lang}"),
        lo=lo, hi=hi,
        var=tr(f"wv_{variation}"),
        n=fmt_int(count)
    )


def name_factory_from_ui():
    """Função que gera nomes com as configurações atuais."""

    if selected_source() == "words":
        return current_word_generator()[0]

    if selected_source() == "pattern":
        pattern = current_pattern()
        return lambda: generate_from_pattern(pattern)

    length = current_length()
    mode = charset_var.get()
    pronounceable = pronounce_var.get()
    return lambda: generate_username(length, mode, pronounceable)


def random_caption():

    text = tr(
        "prog_random",
        n=current_length(),
        mode=tr(f"cs_{charset_var.get()}")
    )
    if pronounce_var.get() and CHARSET_MODES[charset_var.get()][0]:
        text += f"  ·  {tr('prog_pron')}"
    return text


def pattern_caption():

    error = pattern_error(current_pattern())
    if error:
        return tr("prog_pattern_bad", error=tr(error[0], **error[1]))

    return tr(
        "prog_pattern",
        p=current_pattern(),
        n=fmt_int(pattern_combinations(current_pattern()))
    )


def refresh_preview():

    source = selected_source()

    if source == "random":
        random_preview.configure(text=name_factory_from_ui()())

    elif source == "pattern":
        if pattern_error(current_pattern()):
            pattern_preview.configure(text="—")
        else:
            pattern_preview.configure(text=name_factory_from_ui()())

    elif source == "words":
        generator = name_factory_from_ui()
        words_preview.configure(text=generator() if generator else "—")


def highlight_chips(chip_map, selected):

    for key, chip in chip_map.items():
        chip.configure(
            fg_color=RED_SOFT if key == selected else FIELD,
            hover_color=RED_SOFT if key == selected else FIELD_HOVER,
            border_color=RED if key == selected else BORDER,
            text_color=WHITE if key == selected else MUTED
        )


def refresh_words():

    lang, lo, hi, variation = word_settings()

    highlight_chips(word_lang_chips, lang)
    highlight_chips(variation_chips, variation)
    word_length_label.configure(text=tr("word_length_value", lo=lo, hi=hi))

    _generator, count, error = current_word_generator()

    if error:
        words_info.configure(text=error, text_color=RED)
    else:
        words_info.configure(
            text=f"{tr('wv_' + variation)}  ·  {tr('n_possible', n=fmt_int(count))}",
            text_color=MUTED
        )

    refresh_preview()


def select_word_lang(lang):
    if running:
        return
    word_lang_var.set(lang)
    refresh_words()


def select_word_variation(variation):
    if running:
        return
    word_variation_var.set(variation)
    refresh_words()


def on_word_length_change(changed):

    lo = int(round(word_min_slider.get()))
    hi = int(round(word_max_slider.get()))

    # Mantém MÍN <= MÁX empurrando o outro controle
    if lo > hi:
        if changed == "min":
            word_max_slider.set(lo)
        else:
            word_min_slider.set(hi)

    refresh_words()


def refresh_pronounce_state():

    has_letters = CHARSET_MODES[charset_var.get()][0]

    pronounce_switch.configure(
        state="normal" if has_letters and not running else "disabled"
    )
    pronounce_hint.configure(
        text=tr("pron_hint") if has_letters else tr("pron_needs_letters")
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

    charset_caption.configure(text=tr(f"cs_{selected}"))
    refresh_pronounce_state()
    refresh_preview()


def select_charset(mode):
    if running:
        return
    charset_var.set(mode)
    refresh_chips()


def on_length_change(value):
    length_value_label.configure(text=tr("chars_n", n=int(round(value))))
    refresh_preview()


def on_pattern_change(*_args):

    pattern = current_pattern()
    error = pattern_error(pattern)

    if error:
        pattern_info.configure(text=tr(error[0], **error[1]), text_color=RED)
        pattern_entry.configure(border_color=RED_DARK)
    else:
        pattern_info.configure(
            text=tr("n_possible", n=fmt_int(pattern_combinations(pattern))),
            text_color=MUTED
        )
        pattern_entry.configure(border_color=BORDER)

    for chip, example in zip(example_chips, PATTERN_EXAMPLES):
        selected = example == pattern
        chip.configure(
            fg_color=RED_SOFT if selected else FIELD,
            border_color=RED if selected else BORDER,
            text_color=WHITE if selected else MUTED
        )

    refresh_preview()


def on_source_change():

    source = selected_source()

    panels = {
        "random": random_panel,
        "pattern": pattern_panel,
        "words": words_panel,
        "txt": txt_panel,
    }

    for panel in panels.values():
        panel.pack_forget()

    panels[source].pack(fill="x")
    start_button.configure(
        text=tr("start_txt") if source == "txt" else tr("start_search")
    )
    refresh_preview()


def set_config_enabled(enabled):

    state = "normal" if enabled else "disabled"

    source_switch.configure(state=state)
    length_slider.configure(state=state)
    choose_file_button.configure(state=state)
    pattern_entry.configure(state=state)

    word_min_slider.configure(state=state)
    word_max_slider.configure(state=state)

    all_chips = (
        list(chips.values()) + example_chips
        + list(word_lang_chips.values()) + list(variation_chips.values())
    )
    for chip in all_chips:
        chip.configure(state=state)

    refresh_pronounce_state()


def load_txt_file():

    global txt_usernames, txt_file_name

    if running:
        set_footer(tr("stop_before_txt"), AMBER)
        return

    file_path = filedialog.askopenfilename(
        title=tr("txt_dialog"),
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
    )

    if not file_path:
        return

    try:
        names = []
        seen = set()
        invalid = 0
        duplicates = 0

        with open(file_path, "r", encoding="utf-8-sig") as file:
            for line in file:
                name = line.strip()

                if not name:
                    continue

                if not is_valid_username(name):
                    invalid += 1
                    continue

                if name.lower() in seen:
                    duplicates += 1
                    continue

                names.append(name)
                seen.add(name.lower())

        if not names:
            set_footer(
                tr("txt_none_valid", n=invalid) if invalid else tr("txt_empty"),
                RED
            )
            return

        txt_usernames = names
        txt_file_name = os.path.basename(file_path)

        file_name_label.configure(text=txt_file_name)

        skipped = []
        if invalid:
            skipped.append(tr("skip_invalid", n=invalid))
        if duplicates:
            skipped.append(tr("skip_dup", n=duplicates))
        skipped_text = (
            "  ·  " + tr("skipped", items=", ".join(skipped)) if skipped else ""
        )

        file_count_label.configure(
            text=tr("file_ready", n=len(txt_usernames)) + skipped_text,
            text_color=GREEN
        )
        file_icon.configure(fg_color=GREEN_SOFT, text_color=GREEN)

        set_footer(
            tr("txt_loaded", n=len(txt_usernames), f=txt_file_name) + skipped_text,
            AMBER if skipped else GREEN
        )

    except (OSError, UnicodeError) as error:
        set_footer(tr("txt_read_error", e=error), RED)


def open_results_file():

    try:
        if not os.path.exists(VALID_FILE):
            open(VALID_FILE, "a", encoding="utf-8").close()
        os.startfile(VALID_FILE)
    except (OSError, AttributeError):
        set_footer(tr("results_path", p=VALID_FILE), MUTED)


def copy_selected():

    selection = captures_list.curselection()

    if selection:
        value = captures_list.get(selection[0]).strip()

        app.clipboard_clear()
        app.clipboard_append(value)

        set_footer(tr("copied", v=value), GREEN)


def copy_all():

    if validos:
        app.clipboard_clear()
        app.clipboard_append("\n".join(validos))

        set_footer(tr("copied_n", n=len(validos)), GREEN)


def clear_results():

    if not validos:
        return

    confirmed = messagebox.askyesno(
        tr("clear_title"),
        tr("clear_body", n=len(validos)),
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

    set_footer(tr("cleared"), RED)


FEED_TAGS = {
    "VALID": "valid",
    "TAKEN": "taken",
    "CENSORED": "censored",
    "BLOCKED": "blocked",
    "RATE_LIMIT": "limit",
    "ERROR": "error",
}


def feed_add(status, username, reason=None):

    global feed_count

    feed.configure(state="normal")

    if feed_count == 0:
        feed.delete("1.0", "end")

    stamp = time.strftime("%H:%M:%S")
    prefix = f"  {stamp}   "
    label = f"{tr('fs_' + status):<13}"
    suffix = f"   {reason}" if reason else ""

    feed.insert("1.0", prefix + label + username + suffix + "\n")

    name_start = len(prefix) + len(label)
    name_end = name_start + len(username)
    feed.tag_add("time", "1.0", f"1.{len(prefix)}")
    feed.tag_add(FEED_TAGS[status], f"1.{len(prefix)}", f"1.{name_start}")
    feed.tag_add(
        "valid" if status == "VALID" else "name",
        f"1.{name_start}",
        f"1.{name_end}"
    )
    if suffix:
        feed.tag_add("reason", f"1.{name_end}", "1.end")

    feed_count += 1

    if feed_count > FEED_LIMIT:
        feed.delete(f"{FEED_LIMIT + 1}.0", "end")

    feed.configure(state="disabled")


status_color = DIM


def set_status(key, color):

    global status_color

    status_color = color
    status_text.configure(text=tr(key))
    status_dot.configure(text_color=color)


# ================= CONFIGURAÇÕES (JANELA) =================

settings_window = None
settings_status = None


def open_settings():

    global settings_window, settings_status

    if settings_window is not None and settings_window.winfo_exists():
        settings_window.focus()
        return

    win = ctk.CTkToplevel(app, fg_color=SIDEBAR)
    win.title(tr("settings_title"))
    win.resizable(False, False)
    win.transient(app)

    width, height = 500, 670
    app.update_idletasks()
    x = app.winfo_rootx() + max((app.winfo_width() - width) // 2, 0)
    y = app.winfo_rooty() + max((app.winfo_height() - height) // 2, 0)
    win.geometry(f"{width}x{height}+{x}+{y}")

    settings_window = win

    body = ctk.CTkFrame(win, fg_color="transparent")
    body.pack(fill="both", expand=True, padx=30, pady=26)

    ctk.CTkLabel(
        body, text=tr("settings_title"), text_color=WHITE,
        font=font(22, "bold"), height=30
    ).pack(anchor="w")

    # Idioma
    small_label(body, tr("language")).pack(anchor="w", pady=(22, 8))

    language_switch = ctk.CTkSegmentedButton(
        body,
        values=list(LANGUAGE_NAMES.values()),
        height=38,
        corner_radius=10,
        border_width=3,
        font=font(12, "bold"),
        fg_color=FIELD,
        selected_color=RED_DARK,
        selected_hover_color=RED,
        unselected_color=FIELD,
        unselected_hover_color=FIELD_HOVER,
        text_color=WHITE
    )
    language_switch.pack(fill="x")
    language_switch.set(LANGUAGE_NAMES[config["language"]])

    # Intervalo
    delay_header = ctk.CTkFrame(body, fg_color="transparent")
    delay_header.pack(fill="x", pady=(22, 0))

    small_label(delay_header, tr("delay")).pack(side="left")

    delay_value = ctk.CTkLabel(
        delay_header, text="", text_color=RED, font=font(12, "bold"), height=18
    )
    delay_value.pack(side="right")

    def on_delay(value):
        delay_value.configure(text=tr("delay_value", s=f"{value:.1f}"))

    delay_slider = ctk.CTkSlider(
        body,
        from_=MIN_DELAY,
        to=MAX_DELAY,
        number_of_steps=int((MAX_DELAY - MIN_DELAY) * 2),
        command=on_delay,
        height=18,
        button_color=RED,
        button_hover_color=RED_HOVER,
        progress_color=RED_DARK,
        fg_color=FIELD
    )
    delay_slider.set(config["delay"])
    delay_slider.pack(fill="x", pady=(10, 4))
    on_delay(config["delay"])

    ctk.CTkLabel(
        body, text=tr("delay_hint"), text_color=DIM, font=font(11),
        height=16, anchor="w"
    ).pack(fill="x")

    # Som
    sound_var = tk.BooleanVar(value=config["sound"])

    ctk.CTkSwitch(
        body,
        text=tr("sound"),
        variable=sound_var,
        onvalue=True,
        offvalue=False,
        switch_width=38,
        switch_height=20,
        progress_color=RED,
        button_color=WHITE,
        button_hover_color=WHITE,
        fg_color=FIELD_HOVER,
        text_color=WHITE,
        font=font(12, "bold")
    ).pack(anchor="w", pady=(22, 0))

    notify_var = tk.BooleanVar(value=config["notify"])

    ctk.CTkSwitch(
        body,
        text=tr("notify"),
        variable=notify_var,
        onvalue=True,
        offvalue=False,
        switch_width=38,
        switch_height=20,
        progress_color=RED,
        button_color=WHITE,
        button_hover_color=WHITE,
        fg_color=FIELD_HOVER,
        text_color=WHITE,
        font=font(12, "bold")
    ).pack(anchor="w", pady=(12, 0))

    updates_var = tk.BooleanVar(value=config["check_updates"])

    ctk.CTkSwitch(
        body,
        text=tr("check_updates"),
        variable=updates_var,
        onvalue=True,
        offvalue=False,
        switch_width=38,
        switch_height=20,
        progress_color=RED,
        button_color=WHITE,
        button_hover_color=WHITE,
        fg_color=FIELD_HOVER,
        text_color=WHITE,
        font=font(12, "bold")
    ).pack(anchor="w", pady=(12, 0))

    # Discord
    small_label(body, tr("discord")).pack(anchor="w", pady=(24, 8))

    # Sem textvariable para o texto de exemplo (placeholder) aparecer
    webhook_entry = ctk.CTkEntry(
        body,
        height=40,
        corner_radius=10,
        border_width=1,
        fg_color=FIELD,
        border_color=BORDER,
        text_color=WHITE,
        placeholder_text="https://discord.com/api/webhooks/...",
        placeholder_text_color=DIM,
        font=font(12)
    )
    webhook_entry.pack(fill="x")
    if config["webhook_url"]:
        webhook_entry.insert(0, config["webhook_url"])

    ctk.CTkLabel(
        body, text=tr("webhook_hint"), text_color=DIM, font=font(11),
        wraplength=430, justify="left", anchor="w"
    ).pack(fill="x", pady=(6, 0))

    test_row = ctk.CTkFrame(body, fg_color="transparent")
    test_row.pack(fill="x", pady=(10, 0))

    settings_status = ctk.CTkLabel(
        test_row, text="", text_color=MUTED, font=font(11), height=18
    )

    def send_test():
        url = webhook_entry.get().strip()
        if not is_webhook_url(url):
            settings_status.configure(text=tr("webhook_invalid"), text_color=RED)
            return
        settings_status.configure(text=tr("test_sending"), text_color=MUTED)
        threading.Thread(
            target=send_webhook,
            args=(url, tr("wh_test_title"), tr("wh_test_body"), "webhook_test"),
            daemon=True
        ).start()

    ctk.CTkButton(
        test_row,
        text=tr("send_test"),
        width=130,
        height=34,
        corner_radius=9,
        fg_color="#2A2F66",
        hover_color="#3A40A0",
        text_color=WHITE,
        font=font(11, "bold"),
        command=send_test
    ).pack(side="left")

    settings_status.pack(side="left", padx=(12, 0))

    # Botões
    buttons = ctk.CTkFrame(body, fg_color="transparent")
    buttons.pack(side="bottom", fill="x")
    buttons.grid_columnconfigure((0, 1), weight=1, uniform="settings")

    def close_settings():
        global settings_window, settings_status
        settings_window = None
        settings_status = None
        win.destroy()

    def save_settings():

        url = webhook_entry.get().strip()

        if url and not is_webhook_url(url):
            settings_status.configure(text=tr("webhook_invalid"), text_color=RED)
            return

        new_language = next(
            code for code, name in LANGUAGE_NAMES.items()
            if name == language_switch.get()
        )
        language_changed = new_language != config["language"]

        config["language"] = new_language
        config["delay"] = round(delay_slider.get() * 2) / 2
        config["sound"] = bool(sound_var.get())
        config["notify"] = bool(notify_var.get())
        config["check_updates"] = bool(updates_var.get())
        config["webhook_url"] = url
        save_ui_config()

        close_settings()
        set_footer(tr("settings_saved"), GREEN)

        if language_changed and messagebox.askyesno(
            STRINGS[new_language]["restart_title"],
            STRINGS[new_language]["restart_body"]
        ):
            restart_app()

    ctk.CTkButton(
        buttons,
        text=tr("cancel"),
        height=44,
        width=10,
        corner_radius=10,
        fg_color=FIELD,
        hover_color=FIELD_HOVER,
        border_width=1,
        border_color=BORDER,
        font=font(12, "bold"),
        command=close_settings
    ).grid(row=0, column=0, sticky="ew", padx=(0, 5))

    ctk.CTkButton(
        buttons,
        text=tr("save"),
        height=44,
        width=10,
        corner_radius=10,
        fg_color=RED,
        hover_color=RED_HOVER,
        font=font(12, "bold"),
        command=save_settings
    ).grid(row=0, column=1, sticky="ew", padx=(5, 0))

    win.protocol("WM_DELETE_WINDOW", close_settings)
    win.after(150, win.grab_set)
    win.after(150, win.focus)


def save_ui_config():

    config["source"] = selected_source()
    config["length"] = current_length()
    config["charset"] = charset_var.get()
    config["pronounceable"] = bool(pronounce_var.get())
    config["pattern"] = current_pattern()[:MAX_LENGTH]
    config["word_lang"], config["word_min"], config["word_max"], \
        config["word_variation"] = word_settings()
    save_config()


def restart_app():

    save_ui_config()

    if getattr(sys, "frozen", False):
        command = [sys.executable]
    else:
        command = [sys.executable, os.path.abspath(__file__)]

    try:
        subprocess.Popen(command, cwd=BASE_DIR)
    except OSError as error:
        set_footer(tr("restart_failed", e=error), RED)
        return

    close_app()


# ================= CONTROLES =================

def start_search():

    global running, paused
    global total, taken, censored, blocked, errors, rate_limits, session_found
    global started_at, ended_at
    global run_source, run_caption, run_txt_total

    if running:
        return

    source = selected_source()

    if source == "txt" and not txt_usernames:
        set_footer(tr("choose_txt_first"), AMBER)
        return

    if source == "pattern" and pattern_error(current_pattern()):
        set_footer(tr("fix_pattern"), AMBER)
        return

    if source == "words" and current_word_generator()[0] is None:
        set_footer(tr("fix_words"), AMBER)
        return

    if source == "txt":
        name_factory = None
        usernames_to_check = list(txt_usernames)
        run_caption = tr("prog_txt", f=txt_file_name)
    else:
        name_factory = name_factory_from_ui()
        usernames_to_check = None
        run_caption = {
            "pattern": pattern_caption,
            "words": words_caption,
        }.get(source, random_caption)()

    run_source = source
    run_txt_total = len(usernames_to_check) if usernames_to_check else 0

    running = True
    paused = False

    total = taken = censored = blocked = errors = rate_limits = session_found = 0

    started_at = time.time()
    ended_at = None

    stop_event.clear()
    pause_event.set()

    start_button.configure(state="disabled", fg_color=RED_DARK)
    pause_button.configure(state="normal", text=tr("pause"))
    stop_button.configure(state="normal")
    set_config_enabled(False)

    if source == "txt":
        progress_bar.configure(mode="determinate")
        progress_bar.set(0)
    else:
        progress_bar.configure(mode="indeterminate")
        progress_bar.start()

    set_status("st_running", RED)
    set_footer(tr("running_txt" if source == "txt" else "running_search"), GREEN)
    save_ui_config()

    threading.Thread(
        target=search_worker,
        args=(
            name_factory,
            usernames_to_check,
            {name.lower() for name in validos}
        ),
        daemon=True
    ).start()


def pause_search():

    global paused

    if not running:
        return

    if not paused:

        paused = True
        pause_event.clear()

        pause_button.configure(text=tr("resume"))
        set_status("st_paused", AMBER)
        set_footer(tr("paused_msg"), AMBER)

        if run_source != "txt":
            progress_bar.stop()

    else:

        paused = False
        pause_event.set()

        pause_button.configure(text=tr("pause"))
        set_status("st_running", RED)
        set_footer(tr("resumed"), GREEN)

        if run_source != "txt":
            progress_bar.start()


def stop_search():

    if running:

        stop_event.set()
        pause_event.set()

        pause_button.configure(state="disabled")
        stop_button.configure(state="disabled")

        set_status("st_stopping", AMBER)


# ================= ATUALIZAÇÃO =================

pulse_tick = 0
exhausted = False


def update_dashboard():

    global running, paused, ended_at
    global total, taken, censored, blocked, errors, rate_limits, session_found
    global pulse_tick, exhausted

    while not events.empty():

        event = events.get()
        kind = event[0]

        if kind == "target":

            target_label.configure(text=event[1])

        elif kind == "result":

            result, username = event[1], event[2]
            reason = event[3] if len(event) > 3 else None

            total += 1
            feed_add(result, username, reason)

            if result == "VALID":

                session_found += 1
                notify_discord(username)

                if config["notify"]:
                    show_windows_notification(
                        tr("toast_title"), tr("toast_body", u=username)
                    )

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
                        set_footer(tr("save_error"), RED)

                set_footer(tr("available_msg", u=username), GREEN)

            elif result == "TAKEN":
                taken += 1

            elif result == "CENSORED":
                censored += 1

            elif result == "BLOCKED":
                blocked += 1
                set_footer(tr("blocked_msg", u=username, r=reason), VIOLET)

        elif kind == "error":

            errors += 1
            feed_add("ERROR", event[1])

        elif kind == "rate_limit":

            rate_limits += 1
            feed_add("RATE_LIMIT", event[1])
            set_footer(tr("rate_limit_msg"), AMBER)

        elif kind == "exhausted":

            exhausted = True

        elif kind == "webhook_found":

            if not event[1]:
                set_footer(tr("webhook_failed", e=event[2]), RED)

        elif kind == "webhook_test":

            if settings_status is not None and settings_status.winfo_exists():
                if event[1]:
                    settings_status.configure(text=tr("test_ok"), text_color=GREEN)
                else:
                    settings_status.configure(
                        text=tr("test_fail", e=event[2]), text_color=RED
                    )

        elif kind == "update":

            show_update(event[1], event[2])

        elif kind == "worker_error":

            set_footer(tr("worker_error", e=event[1]), RED)

        elif kind == "finished":

            was_stopped = event[1] if len(event) > 1 else False
            txt_run = run_source == "txt"

            running = False
            paused = False
            ended_at = time.time()

            start_button.configure(state="normal", fg_color=RED)
            pause_button.configure(state="disabled", text=tr("pause"))
            stop_button.configure(state="disabled")
            set_config_enabled(True)

            progress_bar.stop()
            progress_bar.configure(mode="determinate")
            progress_bar.set(1 if txt_run and not was_stopped else 0)

            set_status("st_idle", DIM)
            target_label.configure(text="—")

            if exhausted:
                set_footer(tr("exhausted"), AMBER)
                exhausted = False
            elif txt_run and was_stopped:
                set_footer(tr("txt_stopped"), MUTED)
            elif txt_run:
                set_footer(tr("txt_finished"), GREEN)
            else:
                set_footer(tr("search_stopped"), MUTED)

    # Estatísticas
    elapsed = 0
    if started_at:
        elapsed = int((ended_at or time.time()) - started_at)

    hours, remainder = divmod(elapsed, 3600)
    minutes, seconds = divmod(remainder, 60)
    per_second = f"{total / max(elapsed, 1):.2f}"

    available_value.configure(text=str(len(validos)))
    available_caption.configure(text=tr("cap_session", n=session_found))

    checked_value.configure(text=str(total))
    checked_caption.configure(text=tr("cap_rate", r=per_second))

    taken_value.configure(text=str(taken))
    taken_caption.configure(text=tr("cap_taken", c=censored, b=blocked))

    errors_value.configure(text=str(errors))
    errors_caption.configure(text=tr("cap_errors", n=rate_limits))

    rate_value.configure(text=per_second)
    elapsed_value.configure(text=f"{hours:02}:{minutes:02}:{seconds:02}")
    hit_rate_value.configure(
        text=f"{session_found / total * 100:.1f}%" if total else "0.0%"
    )

    captures_count.configure(text=str(len(validos)))

    # Linha de progresso
    if running and run_source == "txt":
        processed = total + errors
        progress_bar.set(processed / max(run_txt_total, 1))
        progress_caption.configure(text=run_caption)
        progress_count.configure(text=f"{processed} / {run_txt_total}")
    elif running:
        progress_caption.configure(text=run_caption)
        progress_count.configure(text=tr("paused") if paused else tr("live"))
    else:
        source = selected_source()
        if source == "txt":
            progress_caption.configure(
                text=tr("prog_txt", f=txt_file_name) if txt_file_name
                else tr("prog_txt_none")
            )
            progress_count.configure(
                text=tr("names_n", n=len(txt_usernames)) if txt_usernames else ""
            )
        else:
            progress_caption.configure(
                text={
                    "pattern": pattern_caption,
                    "words": words_caption,
                }.get(source, random_caption)()
            )
            progress_count.configure(text=tr("ready_tag"))

    # Ponto de status pulsando enquanto roda
    pulse_tick += 1
    if running and not paused:
        status_dot.configure(
            text_color=RED if (pulse_tick // 3) % 2 == 0 else RED_DARK
        )
    else:
        status_dot.configure(text_color=status_color)

    app.after(200, update_dashboard)


def show_update(version, url):

    global update_url

    update_url = url
    update_button.configure(
        text=tr("update_available", v=version),
        command=lambda: webbrowser.open(update_url)
    )
    update_button.grid(row=0, column=1, rowspan=2, sticky="e", padx=(0, 10))


# ================= FECHAR =================

def close_app():

    save_ui_config()
    stop_event.set()
    pause_event.set()
    app.destroy()


captures_list.bind("<Double-Button-1>", lambda _event: copy_selected())
pattern_var.trace_add("write", on_pattern_change)
app.protocol("WM_DELETE_WINDOW", close_app)

on_length_change(config["length"])
on_source_change()
refresh_chips()
on_pattern_change()
refresh_words()

register_notification_app()

if config["check_updates"]:
    threading.Thread(target=check_for_update, daemon=True).start()

app.after(200, update_dashboard)

if __name__ == "__main__":
    app.mainloop()
