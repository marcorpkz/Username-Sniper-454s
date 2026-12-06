<p align="center">
  <img src="assets/logo.png" width="120" alt="Roblox Sniper 45s logo">
</p>

<h1 align="center">Roblox Sniper 45s</h1>

<p align="center">
  Find available Roblox usernames — random, by pattern, from real words or from your own list.<br>
  <b>by 45s</b> · Roblox: <a href="https://www.roblox.com/search/users?keyword=desnorte">@desnorte</a>
</p>

<p align="center">
  <a href="https://github.com/marcorpkz/Username-Sniper-454s/releases/latest"><b>⬇ Download for Windows</b></a>
  &nbsp;·&nbsp;
  <a href="TUTORIAL.md">📖 Tutorial (PT-BR)</a>
  &nbsp;·&nbsp;
  <a href="#português">🇧🇷 Português</a>
</p>

![Roblox Sniper 45s dashboard](docs/screenshot-dashboard.png)
<sub>Example session — the names shown are sample data.</sub>

## Features

- **Random Mode:** Lowercase usernames from 3 to 20 characters, using letters, numbers, or either with an underscore. Optional **pronounceable** names (`kavo`, `ribu`). Never checks the same name twice.
- **Pattern Mode:** Build names from a pattern — `?` any letter, `#` any number, `*` letter or number, `C` consonant, `V` vowel; anything else stays as typed (`CVCV`, `x?x?`, `CVCV##`).
- **Words Mode:** Real words in English, Portuguese or both, with a length range and variations: just the word, word + numbers, `word_1`, or two words together.
- **TXT Mode:** Check your own list (one name per line). Duplicates and names that break Roblox's rules are skipped automatically.
- **Notifications:** Windows notification and sound when a name is found, plus optional **Discord webhook** messages.
- **Live dashboard:** Live feed of every check (available, taken, censored, blocked with Roblox's reason, rate limits), stats and progress.
- **Settings:** English or Portuguese, delay between checks, sound, notifications and update check — all saved in `config.json`.
- **Results** are saved automatically to `validos.txt`.

![Words mode](docs/screenshot-palavras.png)

## Download

1. Go to [Releases](https://github.com/marcorpkz/Username-Sniper-454s/releases/latest) and download `Roblox Sniper 45s.exe`.
2. Run it. No installation needed.

Step-by-step guide (in Portuguese): **[TUTORIAL.md](TUTORIAL.md)**.

> Windows Defender or SmartScreen may warn about the `.exe` because it is not code-signed — this is common for apps built with PyInstaller. The full source code is in this repository, so you can also run it with Python (below).

## Run from source

```bash
git clone https://github.com/marcorpkz/Username-Sniper-454s.git
cd Username-Sniper-454s
pip install -r requirements.txt
python sniper_dashboard.py
```

To build the `.exe` yourself: `pip install pyinstaller`, then run `build.bat`. The file is created in `dist/`.

## How it works

The app asks Roblox's public username validation endpoint whether a name can be used. It only **checks** availability — it does not create accounts. Checks are spaced out (2 seconds by default) and the app waits automatically when Roblox's rate limit is hit. Please use it responsibly and respect Roblox's Terms of Use.

![Settings](docs/screenshot-settings.png)

## Word Lists

- `words/en.txt`: filtered from [dwyl/english-words](https://github.com/dwyl/english-words) (public domain / Unlicense).
- `words/pt.txt`: Portuguese word list written for this project.

## Built With

Python · [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) · Requests · Pillow

## License

[MIT](LICENSE) © 45s

---

## Português

**Roblox Sniper 45s** procura usernames disponíveis no Roblox — aleatórios, por padrão, a partir de palavras reais ou da sua própria lista.

### Recursos

- **Aleatório:** nomes em minúsculas de 3 a 20 caracteres, com letras, números ou um deles com `_`. Opção de **nomes pronunciáveis** (`kavo`, `ribu`). Nunca repete um nome na mesma busca.
- **Padrão:** monte o nome com símbolos — `?` qualquer letra, `#` qualquer número, `*` letra ou número, `C` consoante, `V` vogal; o resto fica como você digitou (`CVCV`, `x?x?`, `CVCV##`).
- **Palavras:** palavras reais em inglês, português ou as duas, com tamanho mínimo e máximo e variações: só a palavra, palavra + números, `palavra_1` ou duas palavras juntas.
- **Lista TXT:** checa a sua própria lista (um nome por linha). Duplicados e nomes fora das regras do Roblox são pulados.
- **Avisos:** notificação do Windows e som quando acha um nome, e mensagem no **Discord** via webhook (opcional).
- **Painel ao vivo:** feed de cada checagem, estatísticas e progresso.
- **Configurações:** português ou inglês, intervalo entre checagens, som, notificações e aviso de nova versão — tudo salvo em `config.json`.
- Os nomes disponíveis são salvos automaticamente em `validos.txt`.

### Como baixar

1. Entre em [Releases](https://github.com/marcorpkz/Username-Sniper-454s/releases/latest) e baixe o `Roblox Sniper 45s.exe`.
2. Abra o arquivo. Não precisa instalar nada.

📖 **Passo a passo completo de cada modo: [TUTORIAL.md](TUTORIAL.md)**

> O Windows Defender ou o SmartScreen podem avisar sobre o `.exe` porque ele não tem assinatura digital — isso é comum em apps feitos com PyInstaller. O código completo está neste repositório, e você também pode rodar com Python (veja "Run from source" acima).

### Aviso

O app só **consulta** se um nome está livre usando o endpoint público de validação do Roblox — ele não cria contas. As checagens têm intervalo (2 segundos por padrão) e o app espera sozinho quando o Roblox limita as requisições. Use com responsabilidade e respeite os Termos de Uso do Roblox.

---

<p align="center"><i>Roblox Sniper 45s — find your next Roblox username.</i></p>
