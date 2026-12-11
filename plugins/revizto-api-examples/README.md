# Revizto API Examples

Small tools that work with your Revizto data from your own computer, using the Revizto REST API. You start one program and
a home page opens in your web browser, with a page for each tool. Nothing is sent anywhere except to Revizto.

> **Experimental, and not a supported Revizto product.** These examples are separate from the Revizto REST API itself. They may
> change or stop working, and you use them at your own risk. Read [TERMS.md](TERMS.md) first. The program asks you to agree to it the first time you run it.

| Page | What it does |
|---|---|
| **Home** | What API Examples is, and the list of tools to choose from. |
| **Settings** | In the **Menu** at the top right. Connect your Revizto accounts (region, Client ID and Client Secret), see who is signed in, and change preferences such as the port, the default unit (meters or feet) and the default CSV separator (comma, semicolon or tab), the default camera height, the coordinate system (EPSG code) for photos and the Pictures and Attachments Folder for CSV files. The first time you run the program they are meters, comma, a camera height of 1, the UTM zone of each photo and no folder. |
| **Object Data Checker** | Checks how complete the properties you choose are across your models (for example before a hand-over or a review): the share of objects that have a value for every property you check, where the gaps are, and the objects behind them. Download them as a CSV, or create a Revizto issue linked to them. Can check several projects (from any connected account) together: you then get a ZIP with one CSV per project, and one issue per project. |
| **Issue Creator from Photos** | Creates one Revizto issue for each photo you add, with the photo attached and the issue placed in the 3D view where the photo was taken (from its GPS data). Works with 360° photos too. Changes data in Revizto, so it needs **Read-only** unticked. Needs two extra add-ons (step 3 below). |
| **Issue Creator from CSV** | Creates Revizto issues from a CSV file you fill in: issues with no position (issue origin **None**), issues placed on a **2D** sheet, or issues placed in the **3D** view. You download a CSV template for the project, fill it in (for example in Excel), check it on the page, and create the issues. Changes data in Revizto, so it needs **Read-only** unticked. |

## Using Issue Creator from CSV

1. **Where to create the issues:** choose the Revizto account and the project.
2. **What is the origin of the issues:** choose **None**, **2D** or **3D**. One file holds one issue origin.
3. **Download the CSV template:** choose the separator your Excel uses (and, for 3D, the coordinate unit, meters by default), then press **Download CSV template**. The CSV template has the columns for that issue origin and project. For 2D it lists every sheet of the project, one row each (fill in the rows you want and leave the others empty).
4. **Fill the CSV file.** Do not rename or remove columns, and keep the first columns marked **(do not edit)**: they tie the file to the project and issue origin, and (for 2D) to the sheet. When you copy a row or add one, copy these cells too. Nothing else is required (a blank title is allowed). A status with no issue type uses the project's **Standard issue** type. A **Stamp** (its abbreviation, capitals and spaces ignored) fills the blank cells with the stamp template's defaults; write `[none]` in a cell to clear one. Separate several values in **Tags**, **Watchers** and **Attachment files** with a vertical bar `|`. 3D coordinates are in the unit you chose in step 3, and the camera sits above each 3D issue by the **Camera height** you set (1 by default, in that unit). 2D positions are 0 to 1 across the sheet, from the bottom left. To add pictures or files, put them in one folder, choose it as the **Pictures and Attachments Folder** and write each path relative to it (for example `photos\door.jpg`); only files inside that folder are read. **What goes in each column** on the page explains every column.
5. **Upload your filled CSV file:** drop it on the page. Every row is checked and nothing is sent yet. Press **Create** to send the rows with no errors; you can **Stop** at any time. Do not close the page or put the computer to sleep while it runs.
6. Download the **Full report**, the **Failed rows** (fix them and upload that file again) or **Needs attention** (rows whose outcome is unknown or that were created with a warning: check these in Revizto before sending them again).
Rows already created from the same file are remembered in `user-data/csv-issue-runs.json` and are skipped if you upload the file again. Only one import runs at a time.

## Get started

You do not need to know how to program. You do this setup once; after that, starting the program takes one double-click.
These steps are written for Windows, where the program has been tested. If your IT team controls what can be installed on
your computer, ask them first.

### 1. Install Python (once)

The tools are written in a language called **Python**, so your computer needs Python to run them. It is free.

1. Go to [python.org/downloads](https://www.python.org/downloads/) and download the latest **Python 3** installer for Windows
   (version 3.10 or newer).
2. Run the installer and keep the default options. If it offers a box such as **Add python.exe to PATH**, tick it.

### 2. Download the program (once)

1. Go to [github.com/revizto/blueprints](https://github.com/revizto/blueprints), click the green **Code** button, then
   **Download ZIP**.
2. Find the downloaded ZIP file, right-click it and choose **Extract All**. Do not run the program from inside the ZIP. (A ZIP
   is a snapshot of the program on the day you download it; see "Updating to a new version" below for newer versions.)
3. Open the extracted folders until you reach `plugins` and then `revizto-api-examples`. This is the program's folder. You can
   move it anywhere you like, for example to your Documents.

### 3. Install the two add-ons for photos (once, only for Issue Creator from Photos)

Object Data Checker needs nothing more. **Issue Creator from Photos** also needs two small add-ons (Pillow and pyproj), and
the command below also installs a third one, pillow-heif, which lets it read iPhone HEIC photos (the tool works without it). If you
will not use the photo tool, skip this step.

1. Open the program's folder (`revizto-api-examples`) in File Explorer.
2. Click the address bar at the top of the window, where the folder path is shown, type `cmd` and press **Enter**. A black
   window (the Command Prompt) opens, already in the right folder.
3. Type this exactly (or copy and paste it) and press **Enter**:

   ```powershell
   py -m pip install -r requirements.txt
   ```

4. Wait until it finishes (it can take a minute) and the cursor returns. You can close the black window.

Nothing is installed automatically. If an add-on is missing, the tool's page tells you.

### 4. Start the program

Double-click **`revizto_api_examples.py`** in the program's folder. A black window opens and stays open while the program
runs, and the home page opens in your web browser (at `http://127.0.0.1:8765/`; a free port is used if that one is taken, and the
address is shown in the black window).

If double-clicking opens the file in a text editor instead, start it like this: open the Command Prompt in the folder as in
step 3, type `py revizto_api_examples.py` and press **Enter**.

To stop the program, choose **Quit** in the **Menu** at the top right of the page, or close the black window.

The first time, you are asked to read and agree to the Terms before anything works. Your name, the time and the version
of the Terms are saved in `user-data/terms-accepted.json`. If the Terms change, you are asked again.

**On a Mac:** this has not been tested there. Install Python from python.org, open **Terminal**, type `python3 ` (with a space
after it), drag the file `revizto_api_examples.py` into the Terminal window and press **Return**. For the add-ons in step 3,
use `python3 -m pip install -r requirements.txt` from the program's folder.

## Updating to a new version

The program does not update itself, and a downloaded ZIP is a snapshot. [CHANGELOG.md](CHANGELOG.md) lists what changed in
each version. To update:

1. Stop the program (**Quit** in the **Menu**).
2. Rename your current program folder, for example to `revizto-api-examples-old`.
3. Download and extract the new ZIP, as in step 2 of "Get started".
4. **Keep your saved accounts:** copy the folder named `user-data` from the old program folder into the new one. Your
   connected accounts, your preferences and your agreement to the Terms live there. If you skip this, you will have to connect your accounts and
   agree to the Terms again, and you will need each account's Client Secret again.
5. Start the program from the new folder. When it works, you can delete the old folder.

The photo add-ons stay installed, so you do not need to repeat step 3 unless the CHANGELOG says so.

### For advanced users: Git and GitHub Desktop

If you already use Git or GitHub Desktop, get the program by cloning `https://github.com/revizto/blueprints` instead of
downloading a ZIP. The program's folder is `plugins/revizto-api-examples` inside the clone. Your saved data in `user-data` is
not part of the repository, so updating never touches it.

- **Git:** clone once with `git clone https://github.com/revizto/blueprints.git`, then update any time with `git pull` in the clone.
- **GitHub Desktop:** choose **File > Clone repository…**, open the **URL** tab, enter `revizto/blueprints` and clone. To update,
  open the repository and click **Fetch origin**, then **Pull origin**.

If you have changed files in your clone, Git may ask you to sort out the differences before it can update.

## Connect a Revizto account

Before the tools can read your Revizto data, you give this program permission once, by creating a small **custom app** for it in
Revizto. A custom app in the Revizto Developer Portal works on **a single Revizto account**, so connect one account per custom app.

1. In Revizto Workspace, open **Tools > Manage account info** and click the **Developer Portal** link, then **Add custom app**.
2. Fill in **App name** (for example `Revizto API Examples`), **Redirect URIs** (`http://127.0.0.1/callback`), **Description** and **API notification contacts**.
3. Copy the **Client ID** and **Client Secret** that the portal shows (the secret is shown once), click **OK**, then **activate** the app.
4. In this program open **Settings**, pick your **region**, paste both, and press **Save and sign in**. A Revizto page opens in a new tab; approve it and come back.

After signing in, Settings shows the **name of the Revizto account** and the **email of the person signed in**. If the secret is later
renewed in the Developer Portal, use **Update Client Secret** on that account. Connected accounts are saved in the `user-data`
folder next to the program, so you do this once. You can connect several, in different regions.

## Creating things in Revizto is off by default

The programs only read data. A tool that can create something in Revizto (for example **Create issue** in Object Data
Checker, Issue Creator from Photos or Issue Creator from CSV) is switched off every time the program starts. Untick **Read-only** in the page header to allow it for this run (you are asked to confirm first);
every creation still asks you to confirm.

## Your data and privacy

- Everything runs on your computer. The pages load no fonts, scripts or analytics from anywhere else, and the program is
  reachable only from your own computer (`127.0.0.1`).
- **Client Secrets are stored in `user-data/connections.json` as plain text.** Keep that folder private, and remove an account in Settings when you no longer need it. **Before you zip, copy or send
  the program's folder to anyone** (a colleague, support, an online service or an AI tool), delete the `user-data` folder from the copy
  first. If it was shared by mistake, create a new Client Secret for that custom app in the Revizto Developer Portal and use **Update Client Secret** in Settings.
  Never upload `user-data` to GitHub; it is excluded from Git.
- Sign-in tokens and the signed-in email are kept in memory only and are gone when you close the program. On a shared computer, remember that saved Client Secrets are available to anyone who can open the program folder.
- CSV files you download contain project data and are saved wherever your browser saves downloads.
- Photos you add to Issue Creator from Photos are copied into a temporary folder on your computer so they can be read and sent to Revizto. They are deleted when you remove them, press **Remove all**, or close the program.
- Issue Creator from CSV reads only the CSV you drop on it and the files inside the Pictures and Attachments Folder you choose, and sends them to Revizto. It keeps a progress record (row numbers and the issue it created for each, no file contents) in `user-data/csv-issue-runs.json` for 90 days.
- To start from scratch, stop the program and delete the `user-data` folder.

## Troubleshooting

- **The black window opens and closes straight away, or nothing happens:** Python is probably not installed, or is too old.
  Install it as in step 1. Then open the Command Prompt in the folder (step 3), type `py --version` and press **Enter**; it
  should say Python 3.10 or newer.
- **"py is not recognized":** Python is not installed, or was installed without its launcher. Install it again from python.org
  (step 1) and try again.
- **The page says an add-on is missing:** do step 3. If it still fails, ask your IT team whether installing Python packages is allowed
  on your computer.
- **The page says the program is not running:** the program was stopped (or its black window was closed) while the page was still
  open. Start it again as in step 4 of "Get started" (double-click `revizto_api_examples.py`), then close the old browser tab and
  use the page that opens. Every run opens a fresh page, so reloading the old one does not work.
- **Sign-in tab shows an error:** check the custom app is **Active**, the redirect URI is exactly `http://127.0.0.1/callback`, and the region matches where your Revizto account lives.
- **"Not authorized for any account":** authorize the custom app on the account in Revizto Workspace.
- **Port in use:** the program picks a free port and prints the address. Choose a port in **Settings > Preferences** (it applies from the next start).
- **Issue Creator from CSV says the file was made for another project or issue origin:** the first column of the CSV template ties it to one project and one issue origin (None, 2D or 3D). Download a new CSV template for the project and issue origin chosen on the page, and copy your rows into it.
- **Issue Creator from CSV says a row names a file but no folder is set, or a file is not inside the folder:** choose the Pictures and Attachments Folder (a full path such as `C:\Migration\Files`) in step 4, and write each file's path relative to it. Files outside that folder, network paths and web addresses are refused.
- **A row is marked "Unknown outcome" after an Issue Creator from CSV run:** the connection to Revizto was lost while the issue was being created, so the program cannot tell whether it exists. Look for it in Revizto before creating it again; the **Needs attention** download lists these rows.
- **Photo add-ons fail to install or the photo tool misbehaves with the newest versions:** install the exact versions the tool
  was tested with: `py -m pip install -r requirements-tested.txt`.

See [LIMITS.md](LIMITS.md) for what these examples do not do, and [CHANGELOG.md](CHANGELOG.md) for versions.

## Licence

Apache 2.0 with the Revizto name and logo excluded: see [LICENSE](LICENSE), [NOTICE](NOTICE) and [TERMS.md](TERMS.md).
