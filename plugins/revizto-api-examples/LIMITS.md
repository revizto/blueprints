# Limits

- Experimental examples, not a supported Revizto API or product. They can break when the Revizto API changes.
- Needs Python 3.10 or newer and a browser. Tested on Windows; the code should run elsewhere. Everything uses only the standard library except Issue Creator from Photos, which needs Pillow and pyproj (`requirements.txt`; the program never installs them for you).
- Issue Creator from Photos: up to 200 photos at a time, each up to 38 MB (Revizto's attachment limit). Positions assume the model uses the same coordinate system as the one you choose (UTM zone by default) with feet as the Revizto unit, as the original script did, plus the adjustment you enter. It creates issues one at a time and stops at the first error. A photo that already got an issue is marked and skipped if you run again, but photos are not matched against issues that already exist in Revizto.
- One custom app works on one Revizto account, so there is one connection per account.
- Client Secrets are saved as plain text in `user-data/connections.json`. Sign-in tokens are memory-only.
- Object Data Checker reads every object of the models you select, so very large models take a while. At most 8 properties, 8 Search Sets per project and 10 projects can be checked at once. Up to two projects are read at the same time. When several projects are checked, only properties that exist, with the same type, in every project can be chosen, and Create issue needs a stamp chosen for each project.
- A new issue can be linked to at most 5,000 objects; a CSV download holds at most 100,000 objects.
- Revizto limits how fast the API may be called. The program backs off when asked to, and never retries a write after a server error.
- Figures are read live from Revizto and counted by the tool's own rules (an empty value counts as missing). Before sharing them, spot-check a few objects in Revizto and make sure the project's data status says up to date.
