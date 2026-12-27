# Rules for working on this site

- Never edit the generated files (`index.html`, `pt/`, `<project>/`, `data/`) by hand. Change `src/` or `assets/` and run `python3 src/build.py`; the workflow does the same on push.
- Anything that changes with a release must be read from the project repository or the GitHub API in `src/build.py`, never typed into a template or a content file. Content files hold only text that stays true across releases.
- Every hand-written text exists in English, Portuguese, Spanish, Simplified Chinese, Hindi and French: `src/content/*.<lang>.md`, the `T` table in `src/build.py` (en, pt), `src/i18n/ui.<lang>.json` (es, zh, hi, fr), `src/i18n/site.<lang>.json` for the strings of `src/site.json`, and `src/i18n/phases.<lang>.json` for roadmap phase descriptions.
- **Translate before pushing**: every change to an English text is translated into all the other languages before the push.
- Text pulled from a repository is shown translated when the repository has a matching `translations/<NAME>.<lang>.md`, and in English otherwise (the app guide is always English). The changelog is matched entry by entry: `translations/CHANGELOG.<lang>.md` marks each translated entry with the hash of its English text (`entry_key` in `build.py`), and an entry without a match is shown in English. `src/i18n/<slug>/sections.<lang>.md` only covers releases published before a repository had translations.
- Only public projects go on the site. Do not mention a project that is not public.
- No em dashes in hand-written text. Public text goes through the BooleOS `de-ai-writing` skill rules: plain, specific, no inflated phrasing.
- If a fetch fails, `build.py` must exit before writing anything, so an outage never publishes a broken site.
