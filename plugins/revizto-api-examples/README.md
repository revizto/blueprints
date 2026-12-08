# Revizto API Examples

Small tools that call the Revizto REST API from your own computer. Run one Python file and a home page opens in your
browser, with a page for each tool. Nothing is sent anywhere except to Revizto.

> **Experimental, and not a supported Revizto API or product.** These examples may change or stop working, and you use
> them at your own risk. Read [TERMS.md](TERMS.md) first. The program asks you to agree to it the first time you run it.

| Page | What it does |
|---|---|
| **Home** | What API Examples is, and the list of tools to choose from. |
| **Settings** | In the page header. Connect your Revizto accounts (region, Client ID and Client Secret), see who is signed in, and change preferences such as the port. |
| **Object Data Checker** | Checks how complete the properties you choose are across your models (for example before a hand-over or a review): the share of objects that have a value for every property you check, where the gaps are, and the objects behind them. Download them as a CSV, or create a Revizto issue linked to them. Can check several projects (from any connected account) together. |

| **Issue Creator from Photos** | Creates one Revizto issue for each photo you add, with the photo attached and the issue placed in the 3D view where the photo was taken (from its GPS data). Changes data in Revizto, so it needs **Read-only** unticked. Needs Pillow and pyproj. |

More tools will be added to the Home page. Each tool has a **Revizto Account** dropdown (your connected accounts, grouped by region) and a
**Connect another Revizto account…** option that opens Settings. The first time you run a tool, that is the only option (worded **Connect a Revizto account…** until you have one).

## Install and check

You need **Python 3.10 or newer**. Most of the program uses only Python's standard library. The **Issue Creator from Photos** tool also needs
Pillow and pyproj (and optionally pillow-heif for iPhone HEIC photos). Install them once, in the same Python you run the program with:

```powershell
python -m pip install -r requirements.txt
```

`requirements-tested.txt` lists the exact versions the tool was tested with. Nothing is installed automatically: if a package is missing, the tool's page shows
the command above. Download or clone this folder, then in a terminal in the folder:

```powershell
python check_bundle.py
```

It checks that no file is missing or changed and runs the tests. It does not talk to Revizto and does not touch your saved connections.

## Run it

```powershell
python revizto_api_examples.py
```

On Windows you can use `py revizto_api_examples.py`. The home page opens in your browser at `http://127.0.0.1:8765/`
(a free port is used if that one is taken; the address is printed in the terminal). Stop the program with **Quit** in the
page header or Ctrl+C in the terminal.

The first time, you are asked to read and agree to the Terms before anything works. Your name, the time and the version
of the Terms are saved in `user-data/terms-accepted.json`. If the Terms change, you are asked again.

## Connect a Revizto account

A custom app in the Revizto Developer Portal works on **a single Revizto account**, so connect one account per custom app.

1. In Revizto Workspace, open **Tools > Manage account info** and click the **Developer Portal** link, then **Add custom app**.
2. Fill in **App name** (for example `Revizto API Examples`), **Redirect URIs** (`http://127.0.0.1/callback`), **Description** and **API notification contacts**.
3. Copy the **Client ID** and **Client Secret** that the portal shows (the secret is shown once), click **OK**, then **activate** the app.
4. In this program open **Settings**, pick your **region**, paste both, and press **Save and sign in**. A Revizto page opens in a new tab; approve it and come back.

After signing in, Settings shows the **name of the Revizto account** and the **email of the person signed in**. If the secret is later
renewed in the Developer Portal, use **Update Client Secret** on that account. Connected accounts are saved in the `user-data`
folder next to the program, so you do this once. You can connect several, in different regions.

## Creating things in Revizto is off by default

The programs only read data. A tool that can create something in Revizto (for example **Create issue** in Object Data
Checker, or Issue Creator from Photos) is switched off every time the program starts. Untick **Read-only** in the page header to allow it for this run (you are asked to confirm first);
every creation still asks you to confirm.

## Your data and privacy

- Everything runs on your computer. The pages load no fonts, scripts or analytics from anywhere else, and the program is
  reachable only from your own computer (`127.0.0.1`).
- **Client Secrets are stored in `user-data/connections.json` as plain text.** Keep that folder private, do not share or
  commit it (it is in `.gitignore`), and remove an account in Settings when you no longer need it.
- Sign-in tokens and the signed-in email are kept in memory only and are gone when you close the program. On a shared computer, remember that saved Client Secrets are available to anyone who can open the program folder.
- CSV files you download contain project data and are saved wherever your browser saves downloads.
- Photos you add to Issue Creator from Photos are copied into a temporary folder on your computer so they can be read and sent to Revizto. They are deleted when you remove them, press **Remove all**, or close the program.
- To start from scratch, stop the program and delete the `user-data` folder.

`REVIZTO_API_EXAMPLES_DATA` can point the program at a different data folder.

## Troubleshooting

- **"Python was not found" / wrong version:** install Python 3.10 or newer from python.org, then run `python --version`.
- **The page says the program is not running:** start it again and reload the page. Every run uses a new session key.
- **Sign-in tab shows an error:** check the custom app is **Active**, the redirect URI is exactly `http://127.0.0.1/callback`, and the region matches where your Revizto account lives.
- **"Not authorized for any account":** authorize the custom app on the account in Revizto Workspace.
- **Port in use:** the program picks a free port and prints the address. Choose a port in **Settings > Preferences** (it applies from the next start).

See [LIMITS.md](LIMITS.md) for what these examples do not do, and [CHANGELOG.md](CHANGELOG.md) for versions.

## Adding a tool (for contributors)

A tool is a module in `tools/` that registers its API calls and a card for the home page, plus a page in `web/`. See the
comment at the top of [`tools/__init__.py`](tools/__init__.py). After changing any file run `python make_manifest.py` and then `python check_bundle.py`.

## Licence

Apache 2.0 with the Revizto name and logo excluded: see [LICENSE](LICENSE), [NOTICE](NOTICE) and [TERMS.md](TERMS.md).
