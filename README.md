# BooleSystems.github.io

The website of the [BooleSystems](https://github.com/BooleSystems) organization: https://boolesystems.github.io

It is a static site in English, Portuguese (`/pt/`), Spanish (`/es/`), Simplified Chinese (`/zh/`), Hindi (`/hi/`) and French (`/fr/`), built by a small Python script, with one page per public project. Today those are [BooleOS](https://github.com/BooleSystems/BooleOS) and [Balun](https://github.com/BooleSystems/balun).

## Nothing here is edited by hand after a release

Versions, downloads, the changelog, the roadmap, the run command and the screenshots all come from the project repositories at build time:

| On the site | Comes from |
|---|---|
| Version badge, downloads, release list | GitHub Releases API (latest published release) |
| Changelog page | `CHANGELOG.md` at the latest release tag, each entry translated from `translations/CHANGELOG.<lang>.md` |
| Roadmap page, "what it can do", progress bar | the phase table in `ROADMAP.md` at the latest release tag |
| "Run it" command | `tools/release_readme.txt` at the latest release tag |
| "In development" line | `kernel/version.h` on the `nightly` branch |
| Screenshots | the release zip, booted headless in QEMU by `src/screens.py` |
| "Try it" page | the ISO and blank disk from the latest release zip, gzipped into `assets/try/<project>/` |

The workflow `.github/workflows/update.yml` runs `src/build.py` every hour, on every change under `src/`, and on demand, and commits the generated HTML to `main` when something changed. GitHub Pages serves `main` as is (`.nojekyll`). Screenshots do not follow every release. `"screens": {"tag": "vX.Y.Z"}` in `site.json` pins them to one release, and they are retaken only when that tag differs from `assets/screens/<project>/TAG` and the release exists (`"screens": true` follows the latest release). Change the tag when a release looks different enough to be worth new pictures. A new set replaces the old one only when every shot worked.

`"try": {...}` in `site.json` gives a project a "Try it" page that boots its latest release in the browser with [v86](https://github.com/copy/v86), a PC emulator compiled to WebAssembly, kept in `assets/v86/` (versions and licenses in `assets/v86/README.md`). The build copies the ISO and the blank disk from the latest release zip into `assets/try/<project>/`, gzipped, and writes the tag to `TAG`; a new release replaces them on the next build. They are hosted here because GitHub serves release downloads without CORS headers, so a page on another domain can't fetch them. `ready` is a regular expression matched against the serial output; when it matches, the page says the system is up. Nothing is downloaded until the visitor presses Start. Before booting, `assets/try.js` runs a short speed check and, on a slow device, says so and offers to go ahead anyway. The page text is `src/content/<slug>-try.*.md`.

## Layout

```
src/build.py          the generator (Python 3, needs the `markdown` package)
src/screens.py        boots a release ISO in QEMU and saves PNG screenshots
src/site.json         the organization and the list of projects
src/content/*.md      hand-written text: the organization intro, each project's overview, in all six languages
src/i18n/             translated UI text, site.json strings and roadmap phase descriptions
assets/               CSS, JS, favicon, social preview, screenshots
assets/try.js         the "Try it" page script
assets/v86/           the v86 emulator and BIOS files (third-party, see its README)
assets/try/           release images for the "Try it" page, written by the build
index.html, pt/, booleos/, data/   generated, do not edit
```

## Adding a project

1. Add an entry to `projects` in `src/site.json` (`slug`, `name`, `repo`, taglines, license text; `public: false` keeps it off the site).
2. Write `src/content/<slug>.<lang>.md` for `en`, `pt`, `es`, `zh`, `hi` and `fr` (and optionally `<slug>-process.*.md`), and add the new `src/site.json` strings to `src/i18n/site.<lang>.json`. The build stops if one is missing.
3. Push. The workflow builds the new pages.

A project gets a changelog page if its repository has `CHANGELOG.md`, and a roadmap page if it has `ROADMAP.md`. A project with no published release yet gets only its overview page, marked as not released; its first release adds the download, changelog and roadmap pages on the next build. Until then, `repo_version` (`file` and `define`) reads a version string from a header on the default branch and shows it as "in the repository, no release yet", and `readme_sections` copies those `## ` sections of the repository's README onto the page (at the release tag once there is one). `download_note` replaces the text under the download button, which by default describes the BooleOS zip. The changelog, roadmap and docs links show up only when the repository has those files. A license comes from `license` in `site.json` if set, otherwise from what GitHub detects in the repository.

## Translations

Text written in this repository is kept in all six languages (see `CLAUDE.md`). Text that comes from a project repository is shown translated when that repository has `translations/<NAME>.<suffix>.md` (`pt-BR`, `es`, `zh-CN`, `hi`, `fr`) whose first line, `<!-- translation-source-sha256: ... -->`, matches the English file the site is showing. Otherwise the page shows the English text and says so. `src/i18n/balun/sections.*.md` covers the Balun releases published before the repository had translations.

## Build locally

```
python3 -m pip install markdown
python3 src/build.py              # also retakes screenshots if QEMU is installed
python3 src/build.py --no-screens
python3 src/build.py --no-screens --no-try   # no release downloads at all
```

## License

The site's own code (`src/`, `assets/*.css`, `assets/*.js`) is MIT. Project content shown on the site keeps the license of its repository.
