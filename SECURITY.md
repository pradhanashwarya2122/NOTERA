# Security

Notera is a local app. Its server listens on `127.0.0.1` only and is meant to be used by the Notera window on the same computer.

## What protects you
- **Local only.** Requests with a host name other than `127.0.0.1`, `localhost` or `notera.localhost` are refused, which blocks DNS-rebinding pages.
- **No cross-site requests.** A request from any other website (checked with `Origin` and `Sec-Fetch-Site`) is refused, so a page you visit cannot reach your notes or the **Run** button.
- **Pasted and imported content is cleaned.** Scripts, event handlers and unsafe links are removed. Pages a friend shares with you are cleaned the same way before they are shown.
- **Interactive components run in a sandboxed iframe** with no access to your notes, the network or storage.
- **Private sync only.** GitHub sync refuses to push notes to a public repository.

## Things to know
- **Run** executes Python on your computer with a 15 second limit. It is not a sandbox: only run code you trust.
- Your AI key is saved in `ai_config.json` in your Notera data folder, readable by your Windows user account. It is never sent to the page.
- The share relay (`relay.py`) is optional. If you host one, put it behind HTTPS.

## Reporting a problem
Please open a GitHub issue titled "Security" without exploit details, and we will arrange a private channel.
