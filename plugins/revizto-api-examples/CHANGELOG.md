# Changelog

## 0.2.0 — 11 December 2026

- New tool, Issue Creator from CSV: creates issues from a filled-in CSV template (issue origin None, 2D on a sheet, or 3D), with stamp defaults, issue type, status, priority,
  assignee, reporter, deadline, tags, watchers, a comment, a picture and file attachments from a chosen folder. Every row is checked before anything is sent;
  progress is saved so a file can be run again without duplicates, and reports list failed rows and rows to check. A title is optional, and a status with no
  issue type uses the project's "Standard issue" type.
- Settings: choose the default unit (meters or feet; meters at first) and the default CSV separator (comma at first). Issue Creator from Photos uses the unit for its position adjustment and camera height, and Issue Creator from CSV uses both. Also default camera height (both tools), coordinate system (EPSG code) for photos, and the Pictures and Attachments Folder for CSV files.
- Your data is no longer kept inside the program folder, so sending or zipping the program never sends it. Preferences and the Terms record are always saved in your standard folder
  (`%APPDATA%\Revizto API Examples` on Windows). Client data (connected accounts, CSV progress, last Object Data Checker session, the Pictures and Attachments Folder default) is saved only if you say yes the
  first time (asked after the Terms), in the standard folder or in a folder you choose outside the program folder. On Windows the Client Secret is encrypted for your Windows user. On a Mac or Linux nothing
  is saved. Settings has a new "Where your accounts are saved" section: Change location, Stop saving accounts, Forget saved accounts.
- Issue Creator from CSV: a row whose outcome was unknown (for example the connection was lost) is no longer created again when the same file is uploaded again; the saved progress is read again when a run starts and before every row, so two open pages cannot create duplicates; an import is never allowed to start while another one is still sending a row; and the reports include the issue numbers of rows created in earlier runs.
- Safer handling of saved data and imports: a change of save location copies everything first and only then switches (a failure changes nothing), reads and writes wait while it runs, deletion problems are reported, and a plaintext Client Secret found in a saved file is encrypted. An unreadable import-progress file stops the import instead of being treated as empty. Attachments are checked again just before upload (same place inside the chosen folder, no link or junction on the way, same size and modification time). The CSV page no longer lets you start twice, switch account, drop a new file or change choices during a run, ignores out-of-date previews, offers the report downloads as soon as a file is checked, and sign-in no longer resets your choices. A camera height of 0 works, and a failed-rows file can be uploaded again without a duplicate Error column.
- Only one copy of the program uses your saved data at a time: a second copy started while the first is running keeps accounts and import progress in memory only (it says so in the black window and in Settings), so two copies cannot create the same issues twice or overwrite each other's progress. Import progress updates also wait for a change of save location.
- More safeguards: saved accounts that cannot be opened by the current Windows user are kept untouched when other accounts are saved or moved; a CSV row with more cells than the header (for example an unquoted decimal comma) is refused instead of being cut short; import progress is kept for the full 90 days whatever the number of files; a Revizto reply without a usable result counts as an unknown outcome; saved progress cannot be forgotten while that file is being imported; and saving client data is offered on Windows only.
- The program is now downloaded as a ready-to-run ZIP from the GitHub Releases page (one folder, no need to download the whole repository).
- Issue Creator from Photos now places issues with Revizto's own X, Y, Z coordinates in feet (no axis swap), with the camera above the issue.

## 0.1.0 — 2 December 2026

- First release of Revizto API Examples: a local Python program (standard library only, except Pillow and pyproj for the photo tool) that opens a home page with a page per tool.
- Terms gate: the Terms must be accepted before anything works; acceptance is recorded with the Terms version.
- Home page that explains the examples and lists the tools. Each tool has a Revizto Account dropdown, grouped by region.
- Settings page: connect Revizto accounts (region, Client ID and Client Secret, saved in `user-data/`), see the account name and the signed-in
  email, update a Client Secret, and set the port and whether the browser opens at start.
- Object Data Checker page: completeness of chosen properties per model, category, family and type (optionally within
  Search Sets), the objects behind each number, CSV download in Revizto's own export layout, create-issue with a stamp
  template, and refresh with Revizto's processing status.
- Object Data Checker can check up to 10 projects together, from any connected account: add each project with its models, Search Sets and an optional stamp; one
  target and one overall score (weighted by objects); results by Project > Model > Category > Family > Type; the properties offered are those that exist, with the same
  type, in every project. Download CSV gives one file per project in a ZIP; Create issue makes one issue per project with that project's stamp. The list starts empty
  each run, with a button to load the previous run's projects (saved in `user-data/object-data-checker-last-session.json`: names and ids only).
- Issue Creator from Photos page: one Revizto issue per photo, with the photo as the issue's picture and as a comment, placed in the
  3D view from the photo's GPS data (UTM zone or an EPSG code of your choice, position adjustment, camera height). Photos with no GPS
  data still get an issue. Needs Pillow and pyproj (and optionally pillow-heif for HEIC): see `requirements.txt`.
- The Menu's Tools list opens beside the item instead of below it.
- Creating things in Revizto is off at the start of every run.
