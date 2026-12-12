# Rules for working on this site

- Never edit the generated files (`index.html`, `pt/`, `<project>/`, `data/`) by hand. Change `src/` or `assets/` and run `python3 src/build.py`; the workflow does the same on push.
- Anything that changes with a release must be read from the project repository or the GitHub API in `src/build.py`, never typed into a template or a content file. Content files hold only text that stays true across releases.
- Every hand-written text exists in English and Portuguese (`src/content/*.en.md`, `*.pt.md`, and the `T` table in `src/build.py`). Text pulled from a repository (changelog, roadmap) stays in English.
- Only public projects go on the site. Do not mention a project that is not public.
- No em dashes in hand-written text. Public text goes through the BooleOS `de-ai-writing` skill rules: plain, specific, no inflated phrasing.
- If a fetch fails, `build.py` must exit before writing anything, so an outage never publishes a broken site.
