<div align="center">

<img src="static/icon-192.png" width="88" alt="Notera icon">

# Notera

**Notes that study with you.**
A calm, fast notebook for students and developers: paste an AI answer and it stays beautiful, run your code in the note, turn it into flashcards, and plan your week, all on your own computer.

[**Download for Windows**](https://github.com/pradhanashwarya2122/NOTERA/releases/latest) · [**Watch the video**](https://www.youtube.com/watch?v=BhFQsY_wBUc) · [Features](#what-you-get) · [Full guide](docs/GUIDE.md) · [Build from source](#run-from-source)

<a href="https://www.youtube.com/watch?v=BhFQsY_wBUc"><img src="docs/screenshots/video.jpg" alt="Watch the 43-second Notera video on YouTube" width="900"></a>

<sub>See Notera in 43 seconds (opens YouTube)</sub>

<img src="docs/screenshots/editor.png" alt="A Notera page with a callout and a runnable Python block" width="900">

</div>

## Why Notera

Most of us learn from ChatGPT, Claude, YouTube and LeetCode now, then lose it all in a dozen tabs. Paste an AI answer into a normal notes app and the headings, code and tables fall apart. Flashcards live in one app, the timer in another, the calendar in a third.

Notera puts the whole loop in one quiet window:

1. **Capture.** Paste an answer from any AI chat and it keeps its headings, code, tables and maths.
2. **Understand.** Run the Python right inside the note. Ask the AI to explain a block line by line.
3. **Remember.** One click turns an answer into flashcards. Spaced repetition brings them back when they are due.
4. **Do the work.** Plan it on the calendar, focus with the Pomodoro timer and lofi music, and watch your week add up.

It is **free, has no account, and keeps every note on your computer.** Nothing is uploaded unless you turn on sync.

## What you get

<table>
<tr>
<td width="50%"><img src="docs/screenshots/paste-prompt.png" alt="Pasted AI answer"><br><b>Paste an AI answer, keep its shape.</b> Then turn it into Flashcards, Revise it later, or schedule Practise.</td>
<td width="50%"><img src="docs/screenshots/home.png" alt="Home with Today card"><br><b>A calm Home.</b> Today's events, tasks and focus time, plus a quote over your own wallpaper.</td>
</tr>
<tr>
<td><img src="docs/screenshots/insights.png" alt="Insights"><br><b>Insights.</b> Focus this week, streaks, and a coding dashboard for LeetCode practice.</td>
<td><img src="docs/screenshots/calendar.png" alt="Calendar"><br><b>Calendar.</b> Drag to reschedule, repeat weekly, get a reminder even when the window is closed.</td>
</tr>
<tr>
<td><img src="docs/screenshots/focus-timer.png" alt="Focus timer"><br><b>Focus timer.</b> Pomodoro with long breaks, and lofi or any YouTube link playing in the corner.</td>
<td><img src="docs/screenshots/command-bar.png" alt="Command bar"><br><b>Command bar.</b> <code>Ctrl K</code> finds any page, or type <code>&gt;</code> to run any action.</td>
</tr>
<tr>
<td><img src="docs/screenshots/dark.png" alt="Dark mode"><br><b>Light and dark,</b> following your system if you like, with themes you can tune.</td>
<td><img src="docs/screenshots/settings.png" alt="Settings"><br><b>Make it yours.</b> Mechanical-keyboard sounds for every action, or upload your own.</td>
</tr>
</table>

**Also inside**

- Pages in folders, tags, backlinks with `[[`, and fast search with filters (`code:`, `tag:dp`, `is:due`).
- Code blocks for 17 languages with highlighting; **Run** for Python, with input.
- LeetCode tracker, Blind 75 and NeetCode 150 roadmaps, and 37 DSA pattern templates.
- Freeform canvas mode on any page, plus interactive components (quiz, algorithm stepper, tabs, Mermaid).
- Optional AI helper (bring your own Anthropic, OpenAI, Gemini or Groq key): explain, summarise, make quizzes.
- Undo and redo for everything (`Ctrl Z` / `Ctrl Y`), `Ctrl S` saves a snapshot, quick capture from anywhere with `Ctrl Alt N`.
- Export to Markdown, PDF and CSV. Automatic snapshots for 90 days, and a trash you can restore from.
- Optional private GitHub sync between your laptops, and sharing single pages with a friend using a 6-digit key.

## Install (Windows)

1. Download **`Notera-Setup.exe`** from the [latest release](https://github.com/pradhanashwarya2122/NOTERA/releases/latest).
2. Run it. Windows may show "Windows protected your PC" because the app is new and not yet code-signed: click **More info**, then **Run anyway**.
3. Notera opens in its own window. Your notes are saved in `%LOCALAPPDATA%\Notera`. Uninstalling keeps them.

Prefer no installer? Download **`Notera.exe`** (portable) and double-click it.

Python is **not** required. If you have Python installed, the Run button uses it so your own packages work.

## Run from source

Works on Windows, macOS and Linux with Python 3.10+.

```bash
git clone https://github.com/pradhanashwarya2122/NOTERA.git
cd NOTERA
pip install -r requirements.txt
python app.py --open
```

Or double-click `start.bat` (Windows) or `start.command` (Mac). It opens at http://127.0.0.1:5151.

Build the Windows app yourself: `python packaging/build_windows.py` (portable exe) or `--installer` (needs [Inno Setup 6](https://jrsoftware.org/isinfo.php)).

## Privacy and security

- Your notes never leave your computer unless you switch on sync or share a page.
- The local server only answers the Notera window: other websites and other computers are refused.
- Pasted, imported and shared content is cleaned of scripts. See [SECURITY.md](SECURITY.md).

## Tests

```bash
python tests/run_all.py
```

Twelve test suites cover merging, sync, sharing, the AI backend, exports, security checks and a real-browser run of the interface (Playwright).

## Roadmap

- Signed installer (no SmartScreen warning) and auto-update
- Mac app
- Phone app with sync (a web version already works, see [PHONE.md](PHONE.md))
- End-to-end encryption for shared pages

Ideas and bug reports are welcome in [Issues](https://github.com/pradhanashwarya2122/NOTERA/issues).

## License

[MIT](LICENSE)
