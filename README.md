# Username Sniper by 45s

A modern Roblox username availability checker with a custom dark interface, real-time results, and a clean dashboard.

## Features

- **Random Mode:** Generates lowercase usernames from 3 to 20 characters, using letters, numbers, letters + numbers, or any of those with an underscore (following Roblox's username rules). Never checks the same name twice in a session.
- **Pronounceable Names:** Optional mode that mixes consonants and vowels, like `kavo` or `ribu`.
- **Pattern Mode:** Build names from a pattern: `?` any letter, `#` any number, `*` letter or number, `C` consonant, `V` vowel. Anything else stays as typed (e.g. `CVCV`, `x?x?`, `CVCV##`).
- **TXT Mode:** Checks a list of usernames from a `.txt` file, one per line, with a progress bar. Duplicates and names that break Roblox's rules are skipped before checking.
- **Discord Notifications:** Paste a Discord webhook in Settings to get a message whenever a name is found.
- **Live Feed:** Shows every check as it happens (available, taken, censored, blocked with Roblox's reason, rate limits, errors).
- **Settings:** English or Portuguese, adjustable delay between checks, sound alert on/off. Everything is saved in `config.json`.
- **Pause and Resume:** Control the search whenever you want.
- **Copy Results:** Copy a selected username (or double-click it) or all available usernames.
- **Save Results:** Automatically saves available usernames to `validos.txt`.

## Built With

- Python
- CustomTkinter
- Requests

## Installation

1. Clone this repository:

```bash
git clone https://github.com/marcorpkz/Username-Sniper-454s.git
```

2. Open the project folder:

```bash
cd Username-Sniper-454s
```

3. Install the dependencies:

```bash
pip install -r requirements.txt
```

4. Run the application:

```bash
python sniper_dashboard.py
```

## Disclaimer

This project is intended for educational purposes. It uses Roblox's public username validation endpoint to check username availability.

Please use responsibly and respect Roblox's API limits and terms of service.

## Developer

**45s** — Roblox: [@desnorte](https://www.roblox.com/search/users?keyword=desnorte)

---

*Username Sniper — Find your next Roblox username.*