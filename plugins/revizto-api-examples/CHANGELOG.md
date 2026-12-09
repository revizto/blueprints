# Changelog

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
