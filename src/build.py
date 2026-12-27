#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build the BooleSystems site from src/ and the project repositories.

Everything that changes with a release (versions, downloads, changelog,
roadmap, run command, screenshots) is read from GitHub at build time, so the
site never needs a hand edit when a project ships. The GitHub Actions
workflow in .github/workflows/update.yml runs this every hour, on every push
to src/, and on demand.

  python3 src/build.py                 build the site into the repo root
  python3 src/build.py --need-screens  print true/false: are the screenshots
                                       older than the latest release?
  python3 src/build.py --no-screens    build without touching screenshots
  python3 src/build.py --no-try        build without updating the try-it image

If any fetch fails the script exits non-zero before writing anything, so a
GitHub outage never publishes a half-empty site.
"""

import datetime
import gzip
import hashlib
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

import markdown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"
LANGS = ("en", "pt", "es", "zh", "hi", "fr")
HTML_LANG = {"en": "en", "pt": "pt-BR", "es": "es", "zh": "zh-CN", "hi": "hi", "fr": "fr"}
# Translated repository files are translations/<NAME>.<suffix>.md.
SUFFIX = {"pt": "pt-BR", "es": "es", "zh": "zh-CN", "hi": "hi", "fr": "fr"}
I18N = os.path.join(SRC, "i18n")

# --------------------------------------------------------------------------
# Text
# --------------------------------------------------------------------------

T = {
    "en": {
        "phase": "Phase %s: %s",
        "lang_name": "English", "lang_menu": "Language",
        "org_tagline": "Open-source software written entirely by AI.",
        "how": "How we work", "projects": "Projects", "links": "Links",
        "only_public": "More projects will show up here as they go public.",
        "latest": "Latest release", "in_dev": "In development",
        "released": "released", "overview": "Overview", "screens": "Screenshots",
        "done": "What it can do today", "download": "Download",
        "run": "Run it", "process": "How it is built and released",
        "roadmap": "Roadmap", "changelog": "Changelog", "releases": "All releases",
        "source": "Source code", "devlog": "Devlog", "home": "Home",
        "phases_done": "{done} of {total} phases done on the way to 1.0",
        "run_intro": "Download the zip, extract it, and run this in the extracted folder. You need QEMU (qemu.org/download).",
        "run_after": "A GRUB menu appears, then the boot log and the shell prompt (<code>&gt;</code>). Type <code>help</code> to see the commands.",
        "zip_has": "The zip holds the bootable ISO (BIOS and UEFI), a blank 32 MB FAT16 disk and a README with the same instructions.",
        "stable": "Stable", "next": "Next",
        "dev_note": "{version}{desc} is in development on the <code>{branch}</code> branch. The download above is the stable release.",
        "dev_closed": "{version}{desc} is done on the <code>{branch}</code> branch and is going through the release tests. Until it passes, the stable release is the one to download.",
        "all_releases": "See all releases",
        "full_changelog": "Full changelog", "full_roadmap": "Full roadmap",
        "partial_note": "",
        "repo_text_note": "",
        "date": "Date", "version": "Version", "files": "Files",
        "planned": "Planned", "status_done": "Done",
        "license": "License", "updated": "Built from {repo} at {ref} on {date}.",
        "unreleased": "Not released yet",
        "unreleased_note": "There is no release yet. Downloads, the changelog and the roadmap show up here on their own once the first version is published.",
        "in_repo_ver": "in the repository, no release yet",
        "in_repo_note": "Version {version} is in the repository but has no published release yet, so there is nothing to download here. To try it, build it from source as the repository's README explains. Downloads, the changelog and the roadmap show up here on their own once the first release is published.",
        "build_howto": "How to build it", "state_now": "Where it stands",
        "state_note": "",
        "no_license": "No license chosen yet.",
        "license_is": "License:",
        "shots": {
            "boot": "Boot log and the shell prompt",
            "shell": "fetch, ls and ps in the shell",
            "hardware": "PCI devices and ping over the e1000 network card",
            "selftest": "The built-in selftest: every test passes",
            "grub": "GRUB menu: normal boot, debug, Safe Mode and the previous release",
            "safemode": "Safe Mode, entered from GRUB",
            "raster": "Raster, the graphical launcher BooleOS boots into, with the selftest tile picked",
            "raster_run": "The selftest started from Raster, on the framebuffer console",
            "menu": "GRUB menu: the GUI, text mode, Safe Mode and the previous release",
            "balun_raster": "Raster from BooleOS 0.32.0 in a Linux window, run by Balun 0.5.2",
        },
        "shots_note": "Taken automatically in QEMU from the {tag} release.",
        "see_full_md": "Rendered from {file} at {ref}.",
        "nav_project": "Overview",
        "tab_changelog": "Changelog", "tab_roadmap": "Roadmap",
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "date_fmt": "{m} {d}, {y}",
        "size_mb": "{:.1f} MB",
        "soon": "Coming soon", "pick_distro": "Pick your distro:",
        "try": "Try it", "try_title": "Try {name}",
        "try_lead": "Run the latest stable release right in this page, in an x86 emulator that works inside the browser. Nothing is installed.",
        "try_section_text": "You can run {name} {tag} in this browser without installing anything. Nothing loads until you press Start on the next page.",
        "try_open": "Try it in the browser",
        "try_start": "Start {name}", "try_about": "about {mb} to download",
        "try_stop": "Turn off", "try_full": "Full screen", "try_send": "Type",
        "try_type_label": "Text to type into {name} (Enter is added)",
        "try_checking": "Checking how fast this device is...",
        "try_slow": "This device looks slow for an emulator. {name} may take a minute or more to start and will react slowly. You can still try it.",
        "try_anyway": "Try anyway", "try_cancel": "Cancel",
        "try_loading": "Downloading: {done} of {total}",
        "try_booting": "Starting the emulator...",
        "try_running": "Running. Your keys go to {name} while it runs; the buttons under the screen do the same.",
        "try_off": "Turned off. Press Start to run it again.",
        "try_nosupport": "This browser can't run the emulator: it needs WebAssembly and DecompressionStream. A current Chrome, Firefox, Edge or Safari has both.",
        "try_error": "Loading failed: {msg}. Reload the page to try again.",
        "try_note": "It all runs in your browser. The disk is a blank copy that is thrown away when you leave the page.",
        "try_image": "Image: the ISO and blank disk from the {tag} release zip.",
        "try_credit": "Emulator: {v86} by the v86 contributors, BSD-2-Clause ({license}). BIOS: SeaBIOS and SeaVGABIOS, LGPL-3.0 ({source}).",
        "try_license": "license", "try_source": "source",
        "try_mouse_free": "Click the screen to use the mouse in {name}. Esc gives the mouse back to the page.",
        "try_mouse_held": "The mouse is in {name}. Press Esc to get it back; the Esc button under the screen still sends Esc to {name}.",
        "rc": "Release candidate",
        "try_lead_demo": "Run {name} {tag} with DOOM right in this page, in an x86 emulator that works inside the browser. Nothing is installed.",
        "try_demo_text": "To play: pick the DOOM tile, then Phase 1 or Phase 2 of Freedoom (a free game for the DOOM engine, shown here in a censored version). The game file is downloaded as it is read, up to {mb} more.",
        "try_demo_note": "It all runs in your browser. Changes to the disk are thrown away when you leave the page.",
        "try_demo_image": "Image: the demo files of release {tag}.",
        "nav_guide": "App guide", "guide_title": "Writing a {name} app",
        "guide_note": "From the repository, at {tag}.",
    },
    "pt": {
        "phase": "Fase %s: %s",
        "lang_name": "Português", "lang_menu": "Idioma",
        "org_tagline": "Software de código aberto escrito inteiramente por IA.",
        "how": "Como a gente trabalha", "projects": "Projetos", "links": "Links",
        "only_public": "Outros projetos aparecem aqui quando ficarem públicos.",
        "latest": "Última versão", "in_dev": "Em desenvolvimento",
        "released": "lançada em", "overview": "Visão geral", "screens": "Prints",
        "done": "O que ele já faz", "download": "Download",
        "run": "Como rodar", "process": "Como ele é feito e lançado",
        "roadmap": "Roadmap", "changelog": "Changelog", "releases": "Todas as versões",
        "source": "Código-fonte", "devlog": "Devlog", "home": "Início",
        "phases_done": "{done} de {total} fases prontas no caminho pra 1.0",
        "run_intro": "Baixe o zip, extraia e rode isto na pasta extraída. Você precisa do QEMU (qemu.org/download).",
        "run_after": "Aparece o menu do GRUB, depois o log de boot e o prompt do shell (<code>&gt;</code>). Digite <code>help</code> pra ver os comandos.",
        "zip_has": "O zip tem a ISO bootável (BIOS e UEFI), um disco FAT16 vazio de 32 MB e um README com as mesmas instruções.",
        "stable": "Estável", "next": "Próxima",
        "dev_note": "A {version}{desc} está em desenvolvimento na branch <code>{branch}</code>. O download acima é a versão estável.",
        "dev_closed": "A {version}{desc} está pronta na branch <code>{branch}</code> e passando pelos testes de release. Até passar, a versão pra baixar é a estável.",
        "all_releases": "Ver todas as versões",
        "full_changelog": "Changelog completo", "full_roadmap": "Roadmap completo",
        "partial_note": "Algumas versões ainda não foram traduzidas e aparecem em inglês.",
        "repo_text_note": "Esta lista vem direto do repositório, que é escrito em inglês.",
        "date": "Data", "version": "Versão", "files": "Arquivos",
        "planned": "Planejada", "status_done": "Pronta",
        "license": "Licença", "updated": "Gerado a partir de {repo} em {ref}, {date}.",
        "unreleased": "Ainda sem versão",
        "unreleased_note": "Ainda não tem nenhuma versão lançada. Downloads, changelog e roadmap aparecem aqui sozinhos quando a primeira versão sair.",
        "in_repo_ver": "no repositório, ainda sem release",
        "in_repo_note": "A versão {version} já está no repositório, mas ainda não tem release publicada, então não tem nada pra baixar aqui. Pra testar, compile a partir do código, como o README do repositório explica. Downloads, changelog e roadmap aparecem aqui sozinhos quando a primeira release sair.",
        "build_howto": "Como compilar", "state_now": "Como está agora",
        "state_note": "Este trecho vem direto do README do repositório, que é escrito em inglês.",
        "no_license": "Ainda sem licença definida.",
        "license_is": "Licença:",
        "shots": {
            "boot": "Log de boot e o prompt do shell",
            "shell": "fetch, ls e ps no shell",
            "hardware": "Dispositivos PCI e ping pela placa de rede e1000",
            "selftest": "O selftest embutido: todos os testes passam",
            "grub": "Menu do GRUB: boot normal, debug, Safe Mode e a versão anterior",
            "safemode": "Safe Mode, aberto pelo GRUB",
            "raster": "Raster, o lançador gráfico onde o BooleOS liga, com o selftest escolhido",
            "raster_run": "O selftest aberto pelo Raster, no console em framebuffer",
            "menu": "Menu do GRUB: a GUI, modo texto, Safe Mode e a versão anterior",
            "balun_raster": "O Raster do BooleOS 0.32.0 numa janela do Linux, rodando no Balun 0.5.2",
        },
        "shots_note": "Tirados automaticamente no QEMU a partir da versão {tag}.",
        "see_full_md": "Gerado a partir de {file} em {ref}.",
        "nav_project": "Visão geral",
        "tab_changelog": "Changelog", "tab_roadmap": "Roadmap",
        "months": ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"],
        "date_fmt": "{d} {m} {y}",
        "size_mb": "{:.1f} MB",
        "soon": "Em breve", "pick_distro": "Escolha sua distro:",
        "try": "Testar", "try_title": "Testar o {name}",
        "try_lead": "Rode a última versão estável aqui mesmo nesta página, num emulador x86 que funciona dentro do navegador. Não precisa instalar nada.",
        "try_section_text": "Dá pra rodar o {name} {tag} neste navegador sem instalar nada. Nada é baixado até você apertar Ligar na próxima página.",
        "try_open": "Testar no navegador",
        "try_start": "Ligar o {name}", "try_about": "uns {mb} pra baixar",
        "try_stop": "Desligar", "try_full": "Tela cheia", "try_send": "Digitar",
        "try_type_label": "Texto pra digitar no {name} (o Enter vai junto)",
        "try_checking": "Vendo se este aparelho é rápido o bastante...",
        "try_slow": "Este aparelho parece lento pra um emulador. O {name} pode levar um minuto ou mais pra ligar e vai responder devagar. Dá pra testar mesmo assim.",
        "try_anyway": "Testar mesmo assim", "try_cancel": "Cancelar",
        "try_loading": "Baixando: {done} de {total}",
        "try_booting": "Ligando o emulador...",
        "try_running": "Rodando. Enquanto ele roda, suas teclas vão pro {name}; os botões embaixo da tela fazem o mesmo.",
        "try_off": "Desligado. Aperte Ligar pra rodar de novo.",
        "try_nosupport": "Este navegador não consegue rodar o emulador: ele precisa de WebAssembly e DecompressionStream. Chrome, Firefox, Edge e Safari atualizados têm os dois.",
        "try_error": "Deu erro ao carregar: {msg}. Recarregue a página pra tentar de novo.",
        "try_note": "Tudo roda no seu navegador. O disco é uma cópia vazia que some quando você sai da página.",
        "try_image": "Imagem: a ISO e o disco vazio do zip da versão {tag}.",
        "try_credit": "Emulador: {v86}, dos contribuidores do v86, BSD-2-Clause ({license}). BIOS: SeaBIOS e SeaVGABIOS, LGPL-3.0 ({source}).",
        "try_license": "licença", "try_source": "código",
        "try_mouse_free": "Clique na tela pra usar o mouse no {name}. O Esc devolve o mouse pra página.",
        "try_mouse_held": "O mouse está no {name}. Aperte Esc pra soltar; o botão Esc embaixo da tela continua mandando Esc pro {name}.",
        "rc": "Versão candidata",
        "try_lead_demo": "Rode o {name} {tag} com DOOM aqui mesmo nesta página, num emulador x86 que funciona dentro do navegador. Não precisa instalar nada.",
        "try_demo_text": "Pra jogar: escolha o bloco DOOM e depois a Fase 1 ou a Fase 2 do Freedoom (um jogo livre pro motor do DOOM, aqui numa versão censurada). O arquivo do jogo é baixado conforme é lido, até mais {mb}.",
        "try_demo_note": "Tudo roda no seu navegador. O que mudar no disco some quando você sai da página.",
        "try_demo_image": "Imagem: os arquivos de demo da versão {tag}.",
        "nav_guide": "Guia de apps", "guide_title": "Como escrever um app pro {name}",
        "guide_note": "Texto em inglês, tirado do repositório na {tag}.",
    },
}

def load_json(name):
    with open(os.path.join(I18N, name), encoding="utf-8") as f:
        return json.load(f)


# English and Portuguese are in the T table above; every other language has the
# same keys in src/i18n/ui.<lang>.json. The build stops on a missing key.
for _l in LANGS:
    if _l not in T:
        T[_l] = load_json("ui.%s.json" % _l)
        missing = set(T["en"]) ^ set(T[_l])
        missing |= set(T["en"]["shots"]) ^ set(T[_l].get("shots", {}))
        if missing or len(T[_l]["months"]) != 12:
            raise SystemExit("src/i18n/ui.%s.json: keys differ from en: %s" % (_l, sorted(missing)))

# Text in site.json carries en and pt; the other languages are looked up by the
# English string in src/i18n/site.<lang>.json.
SITE_TR = {l: load_json("site.%s.json" % l) for l in LANGS if l not in ("en", "pt")}

# Phase descriptions from the roadmap table, by their English text. One that is
# not listed is shown in English.
PHASES = {l: load_json("phases.%s.json" % l) for l in LANGS if l != "en"}


def loc(texts, lang):
    """A {"en": ..., "pt": ...} entry of site.json in the given language."""
    if lang in texts:
        return texts[lang]
    if texts["en"] not in SITE_TR[lang]:
        raise SystemExit("src/i18n/site.%s.json lacks: %r" % (lang, texts["en"]))
    return SITE_TR[lang][texts["en"]]


def phase_desc(desc, lang):
    return PHASES.get(lang, {}).get(desc, desc)


# The 0.28.0+ set (Raster at boot) and the older text-mode set use different
# names where the picture means something different, so a caption never
# describes a shot from another set.
SHOT_ORDER = ["raster", "raster_run", "boot", "shell", "hardware", "selftest",
              "menu", "grub", "safemode", "balun_raster"]

# --------------------------------------------------------------------------
# Fetching
# --------------------------------------------------------------------------


def http_get(url, binary=False, accept=None):
    headers = {"User-Agent": "boolesystems-site-builder"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith(API):
        headers["Authorization"] = "Bearer " + token
    if accept:
        headers["Accept"] = accept
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data if binary else data.decode("utf-8")


def api(path):
    return json.loads(http_get(API + path, accept="application/vnd.github+json"))


def raw(repo, ref, path, optional=False):
    try:
        return http_get("%s/%s/%s/%s" % (RAW, repo, ref, path))
    except urllib.error.HTTPError as e:
        if optional and e.code == 404:
            return None
        raise


def fetch_project(p):
    repo = p["repo"]
    info = api("/repos/%s" % repo)
    published = [r for r in api("/repos/%s/releases?per_page=100" % repo) if not r.get("draft")]
    releases = [r for r in published if not r.get("prerelease")]
    if not releases:
        # A project that has not shipped yet gets an overview page only. Its
        # first release brings the download, changelog and roadmap pages
        # without any change here.
        d = {"releases": [], "latest": None, "tag": None, "changelog": None,
             "roadmap": None, "run_readme": None, "dev": None,
             "license": (info.get("license") or {}).get("spdx_id"),
             "repo_version": None, "readme_sections": []}
        # A version that is already in the source (but not released) and the
        # README's own status text, both read from the default branch, so the
        # page follows the repository without anyone editing it here.
        branch = info.get("default_branch") or "main"
        d["branch"] = branch
        rv = p.get("repo_version")
        if rv:
            text = raw(repo, branch, rv["file"], optional=True)
            m = re.search(r'#define\s+%s\s+"([^"]+)"' % re.escape(rv["define"]), text or "")
            if m:
                d["repo_version"] = m.group(1)
        d["readme_sections"] = fetch_readme_sections(p, branch)
        fetch_translations(p, d, [branch])
        return d
    latest = api("/repos/%s/releases/latest" % repo)
    tag = latest["tag_name"]
    d = {
        "releases": releases,
        "latest": latest,
        "tag": tag,
        "changelog": raw(repo, tag, "CHANGELOG.md", optional=True),
        "roadmap": raw(repo, tag, "ROADMAP.md", optional=True),
        "run_readme": raw(repo, tag, p["run_readme"], optional=True) if p.get("run_readme") else None,
        "dev": None,
        "license": (info.get("license") or {}).get("spdx_id"),
        "branch": tag,
        "readme_sections": fetch_readme_sections(p, tag),
        "has_docs": any(e["path"] == "docs" and e["type"] == "tree"
                        for e in api("/repos/%s/git/trees/%s" % (repo, tag)).get("tree", [])),
    }
    # The newest release, a release candidate included, when it is newer than
    # the stable one: the try-it demo and the app guide come from it.
    newest = published[0] if published[0]["published_at"] > latest["published_at"] else latest
    d["demo"] = newest if demo_asset(newest) else (latest if demo_asset(latest) else None)
    d["guide_tag"] = newest["tag_name"]
    d["guide"] = raw(repo, newest["tag_name"], p["guide"], optional=True) if p.get("guide") else None
    if p.get("dev_branch") and p.get("version_file"):
        vh = raw(repo, p["dev_branch"], p["version_file"], optional=True)
        if vh:
            d["dev"] = parse_version_h(vh)
    refs = [r for r in (tag, p.get("dev_branch"), info.get("default_branch")) if r]
    fetch_translations(p, d, list(dict.fromkeys(refs)))
    return d


# A translated file starts with the hash of the English text it was made from,
# so the site never shows a translation next to a different version.
STAMP = re.compile(r"\A<!-- translation-source-sha256: ([0-9a-f]{16}) -->\n")


def source_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def stamped(text, english):
    """The body of a translation if it matches the English text, else None."""
    m = STAMP.match(text or "")
    if m and m.group(1) == source_hash(english):
        return text[m.end():]
    return None


def find_translation(repo, name, lang, english, refs):
    """(body, path, ref) of translations/<NAME>.<lang>.md, looked for at each
    ref in turn, or None."""
    path = "translations/%s.%s.md" % (name[:-3], SUFFIX[lang])
    for ref in refs:
        body = stamped(raw(repo, ref, path, optional=True), english)
        if body is not None:
            return body, path, ref
    return None


def h2_sections(text):
    """The '## ' sections of a Markdown file, in order, as (heading, body)."""
    parts = re.split(r"^##[ \t]+(.+?)[ \t]*$", text, flags=re.M)
    return [(parts[i], parts[i + 1].strip()) for i in range(1, len(parts), 2)]


def translate_sections(p, lang, readme, refs):
    """The "readme_sections" of a README in one language: from the repository's
    translated README, or else from src/i18n/<slug>/sections.<lang>.md, which
    covers releases published before the repository had translations."""
    english = [h for h, _ in h2_sections(readme)]
    wanted = [n for n in p["readme_sections"] if n in english]
    found = find_translation(p["repo"], "README.md", lang, readme, refs)
    if found:
        secs = h2_sections(found[0])
        if len(secs) == len(english):
            return [secs[english.index(n)] for n in wanted]
    path = os.path.join(I18N, p["slug"], "sections.%s.md" % SUFFIX[lang])
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            body = stamped(f.read(), readme)
        if body is not None and len(h2_sections(body)) == len(wanted):
            return h2_sections(body)
    return None


# translations/CHANGELOG.<lang>.md carries one hash per entry, not one for the
# file: the changelog page shows the file at a release tag, and every release
# adds an entry to it.
ENTRY_STAMP = re.compile(r"(?m)^<!-- entry-sha256: ([0-9a-f]{16}) -->\n")
# Added to a heading when a maintenance release is copied into another branch.
RELEASE_MARK = re.compile(r"[ \t]*\[release-[0-9.]+\]")


def entry_key(section):
    """The hash that names a changelog entry, its release mark left out."""
    head, _, body = section.partition("\n")
    return source_hash((RELEASE_MARK.sub("", head) + "\n" + body).strip())


def translate_changelog(p, lang, english, refs):
    """(text, path, ref, complete) of the changelog in one language, or None.
    Each translated entry is matched to the English entry it was made from, at
    any of the refs, so a tag can use a translation committed after it. An
    entry without one stays in English."""
    path = "translations/CHANGELOG.%s.md" % SUFFIX[lang]
    found, source = {}, None
    for ref in refs:
        parts = ENTRY_STAMP.split(raw(p["repo"], ref, path, optional=True) or "")
        for key, body in zip(parts[1::2], parts[2::2]):
            found.setdefault(key, (body.strip(), ref))
    out, complete = [], True
    for entry in re.split(r"(?m)^(?=## )", english):
        translated = found.get(entry_key(entry))
        head, _, body = entry.partition("\n")
        if translated is None:
            # An empty "## [Unreleased]" has nothing to translate.
            complete = complete and not body.strip()
            out.append(entry.strip())
            continue
        source = source or translated[1]
        thead, _, tbody = translated[0].partition("\n")
        mark = RELEASE_MARK.search(head)
        out.append(RELEASE_MARK.sub("", thead) + (mark.group(0) if mark else "") + "\n" + tbody)
    if source is None:
        return None
    return "\n\n".join(out) + "\n", path, source, complete


def fetch_translations(p, d, refs):
    d["roadmap_tr"], d["sections_tr"], d["changelog_tr"] = {}, {}, {}
    readme = None
    if p.get("readme_sections"):
        readme = raw(p["repo"], d["branch"], "README.md", optional=True)
    for lang in LANGS[1:]:
        if d["changelog"]:
            d["changelog_tr"][lang] = translate_changelog(p, lang, d["changelog"], refs)
        if d["roadmap"]:
            d["roadmap_tr"][lang] = find_translation(p["repo"], "ROADMAP.md", lang, d["roadmap"], refs)
        if readme:
            d["sections_tr"][lang] = translate_sections(p, lang, readme, refs)


def fetch_readme_sections(p, ref):
    """The README sections named in site.json ("readme_sections"), at ref."""
    if not p.get("readme_sections"):
        return []
    readme = raw(p["repo"], ref, "README.md", optional=True) or ""
    out = []
    for name in p["readme_sections"]:
        sec = readme_section(readme, name)
        if sec:
            out.append((name, sec))
    return out


def readme_state(p, d, lang):
    t = T[lang]
    if not d.get("readme_sections"):
        return ""
    translated = d.get("sections_tr", {}).get(lang)
    parts = "".join("<h3>%s</h3>%s" % (esc(name), md(sec, p["repo"], d["branch"]))
                    for name, sec in translated or d["readme_sections"])
    snote = ""
    if not translated and t["state_note"]:
        snote = '<p class="muted small">%s</p>' % esc(t["state_note"])
    return '<section><h2>%s</h2>%s%s</section>' % (esc(t["state_now"]), snote, parts)


def readme_section(text, name):
    """The body of the '## name' section of a README, or None."""
    m = re.search(r"^##\s+%s\s*$(.*?)(?=^##\s|\Z)" % re.escape(name), text, re.M | re.S)
    return m.group(1).strip() if m else None


def parse_version_h(text):
    def get(name):
        m = re.search(r'#define\s+%s\s+"([^"]*)"' % name, text)
        return m.group(1) if m else ""
    return {"version": get("BOOLEOS_VERSION"), "phase": get("BOOLEOS_PHASE"),
            "desc": get("BOOLEOS_PHASE_DESC")}


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def esc(s):
    return html.escape(s, quote=True)


def fmt_date(iso, lang):
    d = datetime.datetime.strptime(iso[:10], "%Y-%m-%d")
    t = T[lang]
    return t["date_fmt"].format(m=t["months"][d.month - 1], d=d.day, y=d.year)


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def escape_raw_html(text):
    """Repository Markdown is text, not trusted HTML: escape '<' outside code
    (fenced blocks and inline spans) so a placeholder like v<version> shows up
    as written. Autolinks (<https://...>) are kept."""
    out = []
    for i, block in enumerate(re.split(r"(^```.*?^```[ \t]*$)", text, flags=re.S | re.M)):
        if i % 2:
            out.append(block)
            continue
        parts = re.split(r"(`+[^`]*?`+)", block)
        for j, part in enumerate(parts):
            if j % 2 == 0:
                part = re.sub(r"<(?!https?://)", "&lt;", part)
            out.append(part)
    return "".join(out)


def md(text, repo=None, ref=None):
    text = escape_raw_html(text)
    out = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    if repo:
        def fix(m):
            attr, url = m.group(1), m.group(2)
            if re.match(r"^(https?:|mailto:|#)", url):
                return m.group(0)
            return '%s="https://github.com/%s/blob/%s/%s"' % (attr, repo, ref, url.lstrip("./"))
        out = re.sub(r'(href)="([^"]*)"', fix, out)
    return out


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def add_heading_ids(htmltext):
    seen = {}

    def rep(m):
        level, inner = m.group(1), m.group(2)
        base = slugify(re.sub(r"<[^>]+>", "", inner)) or "s"
        n = seen.get(base, 0)
        seen[base] = n + 1
        hid = base if n == 0 else "%s-%d" % (base, n)
        return '<h%s id="%s"><a class="anchor" href="#%s">%s</a></h%s>' % (level, hid, hid, inner, level)
    return re.sub(r"<h([2-4])>(.*?)</h\1>", rep, htmltext)


def parse_roadmap_table(text):
    """Top-level phase rows of the granular table: (number, desc, done)."""
    rows = []
    for line in (text or "").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        if len(cells) < 3:
            continue
        m = re.match(r"^\*\*(\d+)\*\*$", cells[0])
        if m:
            rows.append((int(m.group(1)), cells[1], "Done" in cells[2]))
    return rows


def inline_md(s):
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    return s.replace("\\|", "|")


def run_command(readme):
    if not readme:
        return None
    for line in readme.splitlines():
        if line.strip().startswith("qemu-system"):
            return line.strip()
    return None


def demo_asset(release):
    """The try-it demo of a release (BooleOS tools/make_demo.sh): a zip with
    the demo ISO and a game disk cut in zstd parts."""
    for a in release.get("assets", []):
        if "-demo-" in a["name"] and a["name"].endswith(".zip"):
            return a
    return None


def zip_asset(release):
    for a in release.get("assets", []):
        if a["name"].endswith(".zip") and "docs" not in a["name"] and "-demo-" not in a["name"]:
            return a
    return (release.get("assets") or [None])[0]


def read_content(name, lang):
    path = os.path.join(SRC, "content", "%s.%s.md" % (name, lang))
    if not os.path.exists(path):
        if os.path.exists(os.path.join(SRC, "content", "%s.en.md" % name)):
            raise SystemExit("missing translation: src/content/%s.%s.md" % (name, lang))
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


# --------------------------------------------------------------------------
# Page frame
# --------------------------------------------------------------------------

def prefix(lang):
    return "" if lang == "en" else "/" + lang


PROJECTS = []


def global_nav(lang, current):
    """The same header on every page: one link per public project, or a
    single Projects link once there are more than two."""
    t = T[lang]
    if len(PROJECTS) <= 2:
        items = [(prefix(lang) + "/" + p["slug"] + "/", p["name"], current == p["slug"]) for p in PROJECTS]
    else:
        items = [(prefix(lang) + "/#projects", t["projects"], current not in (None, ""))]
    return "".join('<a href="%s"%s>%s</a>' % (h, ' aria-current="true"' if cur else "", esc(label))
                   for h, label, cur in items)


def asset_version(rel):
    """Short content hash for an asset URL, so a phone that cached the old
    file loads the new one as soon as it changes."""
    with open(os.path.join(ROOT, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:10]


def page(lang, path, title, desc, body, current=None):
    """path is the language-neutral path, e.g. '/booleos/changelog/'.
    current is the slug of the project the page belongs to, if any."""
    t = T[lang]
    menu = "".join('<li><a href="%s%s" hreflang="%s" lang="%s"%s>%s</a></li>'
                   % (prefix(l), path, HTML_LANG[l], HTML_LANG[l],
                      ' aria-current="true"' if l == lang else "", esc(T[l]["lang_name"])) for l in LANGS)
    canon = "https://boolesystems.github.io" + prefix(lang) + path
    alt_links = "".join('<link rel="alternate" hreflang="%s" href="https://boolesystems.github.io%s%s">'
                        % (HTML_LANG[l], prefix(l), path) for l in LANGS)
    navhtml = global_nav(lang, current)
    return """<!doctype html>
<html lang="%(lang)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<link rel="canonical" href="%(canon)s">
%(alt)s
<meta property="og:type" content="website">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:image" content="https://boolesystems.github.io/assets/social-preview.png">
<meta property="og:url" content="%(canon)s">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/style.css?v=%(css_v)s">
<noscript><style>.dl-menu[hidden] { display: block; } .dl-open { display: none; }</style></noscript>
</head>
<body>
<div class="bg-glow" aria-hidden="true"></div>
<header class="top">
  <a class="brand" href="%(home)s/"><span class="brand-mark">B</span>BooleSystems</a>
  <nav class="tabs">%(nav)s</nav>
  <details class="lang"><summary title="%(menu_label)s" aria-label="%(menu_label)s">%(code)s</summary><ul>%(menu)s</ul></details>
</header>
<main>
%(body)s
</main>
<footer>
  BooleSystems &middot; <a href="https://github.com/BooleSystems">github.com/BooleSystems</a>
</footer>
<script src="/assets/site.js?v=%(js_v)s" defer></script>
</body>
</html>
""" % {"lang": HTML_LANG[lang], "title": esc(title), "desc": esc(desc),
       "canon": canon, "alt": alt_links, "home": prefix(lang), "nav": navhtml,
       "menu": menu, "menu_label": esc(t["lang_menu"]), "code": lang.upper(), "body": body,
       "css_v": asset_version("assets/style.css"), "js_v": asset_version("assets/site.js")}


def project_nav(lang, p, current):
    """Section tabs of a project, shown under the global header."""
    t = T[lang]
    base = prefix(lang) + "/" + p["slug"] + "/"
    items = [("", t["nav_project"]), ("download/", t["download"])]
    if p.get("_has_changelog", True):
        items.append(("changelog/", t["tab_changelog"]))
    if p.get("_has_roadmap", True):
        items.append(("roadmap/", t["tab_roadmap"]))
    if try_tag(p):
        items.append(("try/", t["try"]))
    if p.get("_has_guide"):
        items.append(("app-guide/", t["nav_guide"]))
    if not p.get("_released"):
        return ""
    links = "".join('<a href="%s%s"%s>%s</a>' % (base, sub, ' aria-current="page"' if sub == current else "", esc(label))
                    for sub, label in items)
    return '<nav class="subnav" aria-label="%s"><span class="subnav-name">%s</span><div class="subnav-tabs">%s</div></nav>' % (
        esc(p["name"]), esc(p["name"]), links)


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------

def version_badge(p, d, lang):
    t = T[lang]
    tag = d["tag"]
    if not tag:
        if d.get("repo_version"):
            return ('<span class="version next"><span class="vlabel">%s</span> %s</span>'
                    % (esc(d["repo_version"]), esc(t["in_repo_ver"])))
        return '<span class="version next"><span class="vlabel">%s</span></span>' % esc(t["unreleased"])
    return ('<span class="version" data-repo="%s" data-tag="%s"><span class="vlabel">%s</span> %s <span class="vdate">%s</span></span>'
            % (esc(p["repo"]), esc(tag), esc(t["stable"]), esc(tag), fmt_date(d["latest"]["published_at"], lang)))


def dev_line(p, d, lang):
    t = T[lang]
    dev = d.get("dev")
    if not dev or not dev["version"]:
        return ""
    v = dev["version"]
    desc = (" (%s)" % esc(t["phase"] % (dev["phase"], phase_desc(dev["desc"], lang)))) if dev["desc"] else ""
    if v.endswith("-nightly"):
        key = "dev_note"
    elif vtuple(v) > vtuple(d["tag"]):
        key = "dev_closed"
    else:
        return ""
    shown = "v" + v.replace("-nightly", "")
    chip = '<span class="version next"><span class="vlabel">%s</span> %s</span>' % (esc(t["next"]), esc(shown))
    text = t[key].format(branch=esc(p["dev_branch"]), version=esc(shown), desc=desc)
    return '<div class="versions-dev">%s<p class="dev">%s</p></div>' % (chip, text)


def org_index(lang, site, data):
    t = T[lang]
    cards = []
    for p in site["projects"]:
        d = data[p["slug"]]
        rows = parse_roadmap_table(d["roadmap"])
        progress = ""
        if rows:
            done = sum(1 for r in rows if r[2])
            progress = '<div class="bar" role="img" aria-label="%s"><span style="width:%.1f%%"></span></div><p class="muted small">%s</p>' % (
                esc(t["phases_done"].format(done=done, total=len(rows))), 100.0 * done / len(rows),
                esc(t["phases_done"].format(done=done, total=len(rows))))
        tags = "".join("<li>%s</li>" % esc(x) for x in p.get("tags", []))
        cards.append("""<a class="project" href="%s/%s/">
  <div class="project-head"><h3>%s</h3>%s</div>
  <p>%s</p>
  %s
  <ul class="tags">%s</ul>
</a>""" % (prefix(lang), p["slug"], esc(p["name"]), version_badge(p, d, lang), esc(loc(p["tagline"], lang)), progress, tags))
    body = """<section class="hero">
  <h1>BooleSystems</h1>
  <p class="tagline">%s</p>
</section>
<section>
  <h2>%s</h2>
  %s
</section>
<section id="projects">
  <h2>%s</h2>
  <div class="projects">%s</div>
  <p class="muted small">%s</p>
</section>
<section>
  <h2>%s</h2>
  <div class="links">
    <a class="card" href="%s"><span class="label">GitHub</span><span class="sub">github.com/BooleSystems</span></a>
    <a class="card" href="%s"><span class="label">%s</span><span class="sub">dev.to/shannondev</span></a>
  </div>
</section>""" % (esc(t["org_tagline"]), esc(t["how"]), md(read_content("org", lang)),
                 esc(t["projects"]), "\n".join(cards), esc(t["only_public"]),
                 esc(t["links"]), site["org"]["github"], site["org"]["devlog"], esc(t["devlog"]))
    return page(lang, "/", "BooleSystems", t["org_tagline"], body)


def shots_html(p, d, lang):
    t = T[lang]
    sdir = os.path.join(ROOT, "assets", "screens", p["slug"])
    if not os.path.isdir(sdir):
        return ""
    figs = []
    for name in SHOT_ORDER:
        if os.path.exists(os.path.join(sdir, name + ".png")):
            cap = t["shots"].get(name, name)
            figs.append('<figure><a href="/assets/screens/%s/%s.png"><img src="/assets/screens/%s/%s.png" alt="%s" width="720" height="400" loading="lazy"></a><figcaption>%s</figcaption></figure>'
                        % (p["slug"], name, p["slug"], name, esc(cap), esc(cap)))
    if not figs:
        return ""
    tag_file = os.path.join(sdir, "TAG")
    note = ""
    if os.path.exists(tag_file):
        with open(tag_file) as f:
            note = '<p class="muted small">%s</p>' % esc(t["shots_note"].format(tag=f.read().strip()))
    cls = "shots one" if len(figs) == 1 else "shots"
    return '<section><h2>%s</h2><div class="%s">%s</div>%s</section>' % (esc(t["screens"]), cls, "".join(figs), note)


def find_assets(rel, patterns):
    """The release assets whose names match each pattern, in order, or None
    if any pattern matches nothing (that choice is then left off the page)."""
    found = []
    for pat in patterns:
        a = next((a for a in rel.get("assets", []) if re.search(pat, a["name"])), None)
        if not a:
            return None
        found.append(a)
    return found


def asset_button(a, label=None, cls="button"):
    if a["size"] < 100e3:
        t_size = "%d KB" % max(1, round(a["size"] / 1e3))
    else:
        t_size = "{:.1f} MB".format(a["size"] / 1e6)
    return '<a class="%s" href="%s">%s <span>%s</span></a>' % (
        cls, esc(a["browser_download_url"]), esc(label or a["name"]), t_size)


def install_cmd(cmd, assets):
    names = {"file": assets[0]["name"]}
    for i, a in enumerate(assets):
        names["file%d" % i] = a["name"]
    return '<pre class="cmd"><code>%s</code></pre>' % esc(cmd.format(**names))


def platform_box(p, d, lang):
    """Per-system downloads ("platforms" in site.json): a button per system,
    a system with "options" opens a menu with one entry per distro, and a
    system marked "soon" is shown greyed out. Every file name and size comes
    from the latest release's assets, matched by the patterns in site.json."""
    t = T[lang]
    rel = d["latest"]
    row, notes, menus = [], [], []
    for i, pl in enumerate(p["platforms"]):
        label = loc(pl["label"], lang)
        if pl.get("soon"):
            row.append('<span class="button off" aria-disabled="true">%s <span>%s</span></span>' % (
                esc(label), esc(t["soon"])))
        elif pl.get("options"):
            items = []
            for o in pl["options"]:
                found = find_assets(rel, o.get("assets") or [o["asset"]])
                if not found:
                    continue
                items.append('<div class="dl-item"><h4>%s</h4>%s<p class="small">%s</p>%s</div>' % (
                    esc(loc(o["label"], lang)), "".join(asset_button(a, cls="button small-button") for a in found),
                    esc(loc(o["note"], lang)), install_cmd(o["command"], found) if o.get("command") else ""))
            if not items:
                continue
            mid = "dl-%s-%s-%d" % (p["slug"], lang, i)
            row.append('<button type="button" class="button dl-open" aria-expanded="false" aria-controls="%s">%s <span>&#9662;</span></button>' % (
                mid, esc(label)))
            menus.append('<div class="dl-menu" id="%s" hidden><p class="small muted">%s</p>%s</div>' % (
                mid, esc(t["pick_distro"]), "".join(items)))
        else:
            found = find_assets(rel, [pl["asset"]])
            if not found:
                continue
            row.append(asset_button(found[0], label))
            notes.append('<p class="small"><strong>%s:</strong> %s</p>%s' % (
                esc(label), esc(loc(pl["note"], lang)), install_cmd(pl["command"], found) if pl.get("command") else ""))
    extra = loc(p["download_note"], lang) if p.get("download_note") else ""
    return """<div class="download">
  <p><strong>%s:</strong> <a href="%s">%s</a> (%s)</p>
  <div class="dl-row">%s</div>
  %s
  %s
  %s
</div>""" % (esc(t["latest"]), esc(rel["html_url"]), esc(rel.get("name") or rel["tag_name"]),
             fmt_date(rel["published_at"], lang), "".join(row), "".join(menus), "".join(notes),
             '<p class="muted small">%s</p>' % esc(extra) if extra else "")


def download_box(p, d, lang, compact=False):
    t = T[lang]
    rel = d["latest"]
    if p.get("platforms"):
        return platform_box(p, d, lang)
    a = zip_asset(rel)
    btn = ""
    if a:
        btn = '<a class="button" href="%s">%s <span>%s</span></a>' % (
            esc(a["browser_download_url"]), esc(a["name"]), t["size_mb"].format(a["size"] / 1e6))
    cmd = run_command(d["run_readme"])
    run = ""
    if cmd:
        run = """<h3>%s</h3><p>%s</p><pre class="cmd"><code>%s</code></pre><p>%s</p>""" % (
            esc(t["run"]), esc(t["run_intro"]), esc(cmd), t["run_after"])
    return """<div class="download">
  <p><strong>%s:</strong> <a href="%s">%s</a> (%s)</p>
  %s
  <p class="muted small">%s</p>
  %s
</div>""" % (esc(t["latest"]), esc(rel["html_url"]), esc(rel.get("name") or rel["tag_name"]),
             fmt_date(rel["published_at"], lang), btn,
             esc(loc(p["download_note"], lang) if p.get("download_note") else t["zip_has"]), run)


def license_line(p, d, lang):
    t = T[lang]
    repo_url = "https://github.com/" + p["repo"]
    if p.get("license"):
        return '%s <a href="%s/blob/%s/LICENSE">LICENSE</a>' % (esc(loc(p["license"], lang)), repo_url, esc(d["tag"] or "HEAD"))
    if d.get("license") and d["license"] != "NOASSERTION":
        return '%s <a href="%s/blob/HEAD/LICENSE">%s</a>' % (esc(t["license_is"]), repo_url, esc(d["license"]))
    return esc(t["no_license"])


def project_index_unreleased(lang, p, d):
    t = T[lang]
    repo_url = "https://github.com/" + p["repo"]
    process = read_content(p["slug"] + "-process", lang)
    if d.get("repo_version"):
        note = t["in_repo_note"].format(version=d["repo_version"])
        build_card = ('<a class="card" href="%s#building"><span class="label">%s</span><span class="sub">README</span></a>'
                      % (repo_url, esc(t["build_howto"])))
    else:
        note, build_card = t["unreleased_note"], ""
    state = readme_state(p, d, lang)
    body = """<section class="hero">
  <h1>%s</h1>
  <p class="tagline">%s</p>
  %s
</section>
<section>
  <h2>%s</h2>
  %s
  <p class="muted small">%s</p>
</section>
%s
%s
<section>
  <h2>%s</h2>
  <div class="links">
    <a class="card" href="%s"><span class="label">%s</span><span class="sub">github.com/%s</span></a>
    %s
  </div>
  <p class="muted small">%s</p>
</section>""" % (
        esc(p["name"]), esc(loc(p["tagline"], lang)), version_badge(p, d, lang),
        esc(t["overview"]), md(read_content(p["slug"], lang)), esc(note),
        state,
        ("<section><h2>%s</h2>%s</section>" % (esc(t["process"]), md(process))) if process else "",
        esc(t["links"]), repo_url, esc(t["source"]), esc(p["repo"]), build_card, license_line(p, d, lang))
    return page(lang, "/%s/" % p["slug"], p["name"], loc(p["tagline"], lang), body, p["slug"])


def project_index(lang, p, d):
    t = T[lang]
    if not d["tag"]:
        return project_index_unreleased(lang, p, d)
    rows = parse_roadmap_table(d["roadmap"])
    done_rows = [r for r in rows if r[2]]
    feats = ""
    if done_rows:
        items = "".join('<li><span class="num">%d</span><span>%s</span></li>' % (n, inline_md(phase_desc(desc, lang)))
                        for n, desc, _ in done_rows)
        nxt = [r for r in rows if not r[2]]
        nxt_html = ""
        if nxt:
            nxt_html = '<p class="muted">%s: %s. <a href="%s/%s/roadmap/">%s &rarr;</a></p>' % (
                esc(t["roadmap"]), ", ".join("%d. %s" % (n, inline_md(phase_desc(desc, lang))) for n, desc, _ in nxt[:3]),
                prefix(lang), p["slug"], esc(t["full_roadmap"]))
        english = lang != "en" and any(desc not in PHASES[lang] for _, desc, _ in done_rows)
        note = ('<p class="muted small">%s</p>' % esc(t["repo_text_note"])) if english else ""
        feats = '<section><h2>%s</h2>%s<ol class="phases">%s</ol>%s</section>' % (esc(t["done"]), note, items, nxt_html)
    repo_url = "https://github.com/" + p["repo"]
    process = read_content(p["slug"] + "-process", lang)
    cards = []
    if d["changelog"]:
        cards.append('<a class="card" href="%s/%s/changelog/"><span class="label">%s</span><span class="sub">CHANGELOG.md</span></a>'
                     % (prefix(lang), p["slug"], esc(t["changelog"])))
    if d["roadmap"]:
        cards.append('<a class="card" href="%s/%s/roadmap/"><span class="label">%s</span><span class="sub">ROADMAP.md</span></a>'
                     % (prefix(lang), p["slug"], esc(t["roadmap"])))
    if d.get("has_docs"):
        cards.append('<a class="card" href="%s/tree/%s/docs"><span class="label">Docs</span><span class="sub">docs/*.md</span></a>'
                     % (repo_url, esc(d["tag"])))
    body = """<section class="hero">
  <h1>%s</h1>
  <p class="tagline">%s</p>
  %s
  %s
</section>
<section>
  <h2>%s</h2>
  %s
</section>
%s
%s
<section id="download">
  <h2>%s</h2>
  %s
  <p><a href="%s/%s/download/">%s &rarr;</a></p>
</section>
%s
%s
%s
<section>
  <h2>%s</h2>
  <div class="links">
    <a class="card" href="%s"><span class="label">%s</span><span class="sub">github.com/%s</span></a>
    %s
  </div>
  <p class="muted small">%s</p>
</section>""" % (
        esc(p["name"]), esc(loc(p["tagline"], lang)), version_badge(p, d, lang), dev_line(p, d, lang),
        esc(t["overview"]), md(read_content(p["slug"], lang)),
        shots_html(p, d, lang), try_section(p, d, lang),
        esc(t["download"]), download_box(p, d, lang), prefix(lang), p["slug"], esc(t["all_releases"]),
        feats, readme_state(p, d, lang),
        ("<section><h2>%s</h2>%s</section>" % (esc(t["process"]), md(process))) if process else "",
        esc(t["links"]), repo_url, esc(t["source"]), esc(p["repo"]), "\n    ".join(cards),
        license_line(p, d, lang))
    return page(lang, "/%s/" % p["slug"], p["name"], loc(p["tagline"], lang), project_nav(lang, p, "") + body, p["slug"])


def project_download(lang, p, d):
    t = T[lang]
    rows = []
    for r in d["releases"]:
        files = " ".join('<a href="%s">%s</a>' % (esc(a["browser_download_url"]), esc(a["name"]))
                         for a in r.get("assets", []))
        rows.append("<tr><td><a href=\"%s\">%s</a></td><td>%s</td><td>%s</td><td class=\"files\">%s</td></tr>" % (
            esc(r["html_url"]), esc(r["tag_name"]), esc(re.sub(r"^\S+\s+\S+\s+-\s+", "", r.get("name") or "")),
            fmt_date(r["published_at"], lang), files))
    body = """<section class="hero small-hero"><h1>%s %s</h1>%s</section>
<section>%s</section>
<section><h2>%s</h2>
<div class="table-wrap"><table><thead><tr><th>%s</th><th></th><th>%s</th><th>%s</th></tr></thead><tbody>%s</tbody></table></div>
</section>""" % (esc(p["name"]), esc(t["download"]), version_badge(p, d, lang), download_box(p, d, lang),
                 esc(t["releases"]), esc(t["version"]), esc(t["date"]), esc(t["files"]), "".join(rows))
    return page(lang, "/%s/download/" % p["slug"], "%s %s" % (p["name"], t["download"]),
                loc(p["tagline"], lang), project_nav(lang, p, "download/") + body, p["slug"])


def project_doc(lang, p, d, kind):
    t = T[lang]
    text = d[kind]
    fname, ref = {"changelog": "CHANGELOG.md", "roadmap": "ROADMAP.md"}[kind], d["tag"]
    shown = text
    translated = d["%s_tr" % kind].get(lang)
    complete = True
    if translated:
        shown, fname, ref = translated[:3]
        complete = kind == "roadmap" or translated[3]
    rendered = add_heading_ids(md(shown, p["repo"], ref))
    # Drop the file's own H1; the page has one.
    rendered = re.sub(r"^<h1>.*?</h1>\s*", "", rendered, count=1)
    extra = ""
    if kind == "roadmap":
        rows = parse_roadmap_table(text)
        if rows:
            done = sum(1 for r in rows if r[2])
            items = "".join('<li class="%s"><span class="num">%d</span><span>%s</span><span class="st">%s</span></li>'
                            % ("ok" if ok else "todo", n, inline_md(phase_desc(desc, lang)), esc(t["status_done"] if ok else t["planned"]))
                            for n, desc, ok in rows)
            extra = """<section><div class="bar"><span style="width:%.1f%%"></span></div>
<p class="muted small">%s</p>%s<ol class="phases roadmap">%s</ol></section>
<details class="full"><summary>%s</summary>""" % (
                100.0 * done / len(rows), esc(t["phases_done"].format(done=done, total=len(rows))),
                dev_line(p, d, lang), items, esc(t["full_roadmap"]))
    note = ""
    if not translated and t["repo_text_note"]:
        note = '<p class="muted small">%s</p>' % esc(t["repo_text_note"])
    elif not complete:
        note = '<p class="muted small">%s</p>' % esc(t["partial_note"])
    src = '<p class="muted small">%s</p>' % esc(t["see_full_md"].format(file=fname, ref=ref))
    body = '<section class="hero small-hero"><h1>%s %s</h1>%s</section>%s<section class="doc">%s%s%s</section>%s' % (
        esc(p["name"]), esc(t[kind]), version_badge(p, d, lang), extra, note, src, rendered,
        "</details>" if extra else "")
    return page(lang, "/%s/%s/" % (p["slug"], kind), "%s %s" % (p["name"], t[kind]),
                loc(p["tagline"], lang), project_nav(lang, p, kind + "/") + body, p["slug"])


# --------------------------------------------------------------------------
# Screenshots
# --------------------------------------------------------------------------

def screens_tag(p):
    f = os.path.join(ROOT, "assets", "screens", p["slug"], "TAG")
    if os.path.exists(f):
        with open(f) as fh:
            return fh.read().strip()
    return None


def screens_target(p, d):
    """The release the screenshots should come from, or None.

    Screenshots do not follow every release: they stay on the tag named in
    site.json ("screens": {"tag": ...}) until someone changes it there, since
    most releases barely change what the screen looks like. A pinned tag
    that has no published release yet keeps the current shots. "screens":
    true follows the latest release, as before."""
    conf = p.get("screens")
    if not conf or not d["tag"]:
        return None
    if isinstance(conf, dict) and conf.get("tag"):
        rel = next((r for r in d["releases"] if r["tag_name"] == conf["tag"]), None)
        return rel
    return d["latest"]


def need_screens(p, d):
    rel = screens_target(p, d)
    return bool(rel) and screens_tag(p) != rel["tag_name"]


ZIPS = {}


def release_images(rel, work):
    """Write the ISO and the disk image from a release's zip into work and
    return their paths, or (None, None) when the zip lacks either. The zip
    is downloaded once per run, even when screenshots and the try page both
    want it."""
    a = zip_asset(rel)
    if not a:
        return None, None
    url = a["browser_download_url"]
    if url not in ZIPS:
        ZIPS[url] = http_get(url, binary=True)
    z = zipfile.ZipFile(io.BytesIO(ZIPS[url]))
    iso = disk = None
    for n in z.namelist():
        base = os.path.basename(n)
        if base.endswith(".iso") or base.endswith(".img"):
            out = os.path.join(work, base)
            with open(out, "wb") as f:
                f.write(z.read(n))
            if base.endswith(".iso"):
                iso = out
            else:
                disk = out
    return iso, disk


def update_screens(p, d):
    if not need_screens(p, d):
        return
    rel = screens_target(p, d)
    if not shutil.which(os.environ.get("QEMU", "qemu-system-x86_64")):
        print("screens: QEMU not installed, keeping the old screenshots", file=sys.stderr)
        return
    work = tempfile.mkdtemp(prefix="bos-zip-")
    try:
        iso, disk = release_images(rel, work)
        if not iso or not disk:
            print("screens: zip has no ISO and disk image", file=sys.stderr)
            return
        # Shots go to a scratch directory first; the published set is only
        # replaced, whole, when every shot worked.
        newdir = os.path.join(work, "shots")
        r = subprocess.run([sys.executable, "-I", os.path.join(SRC, "screens.py"), iso, disk, newdir])
        if r.returncode != 0:
            print("screens: some shots failed; keeping the old set, next run retries", file=sys.stderr)
            return
        outdir = os.path.join(ROOT, "assets", "screens", p["slug"])
        os.makedirs(outdir, exist_ok=True)
        for name in os.listdir(outdir):
            if name.endswith(".png"):
                os.remove(os.path.join(outdir, name))
        for name in os.listdir(newdir):
            if name.endswith(".png"):
                shutil.copyfile(os.path.join(newdir, name), os.path.join(outdir, name))
        with open(os.path.join(outdir, "TAG"), "w") as f:
            f.write(rel["tag_name"] + "\n")
    finally:
        shutil.rmtree(work, ignore_errors=True)


# --------------------------------------------------------------------------
# Try it in the browser
# --------------------------------------------------------------------------
#
# A project with "try": true in site.json gets a page that boots its latest
# release in v86 (assets/v86/), a PC emulator that runs in the browser. The
# release zip's ISO and blank disk are copied, gzipped, to assets/try/<slug>/
# with a TAG file; they follow every new release, since the page promises the
# latest one. GitHub serves release downloads without CORS headers, so the
# browser can't fetch them from the release itself.

V86_VERSION = "0.5.494"
PART_SIZE = 1 << 20
DEMO_PART = re.compile(r"^parts/(freedoom-disk-(\d+)-(\d+)\.img\.zst)$")


def try_dir(p):
    return os.path.join(ROOT, "assets", "try", p["slug"])


def demo_parts(p, tag):
    """The disk parts of a demo, or [] for a plain release image. The folder
    carries the tag: v86 builds the part names from the URL, so the usual
    ?v= cannot be used to get past a cache."""
    d = os.path.join(try_dir(p), tag)
    if not os.path.isdir(d):
        return []
    return sorted(n for n in os.listdir(d) if n.endswith(".img.zst"))


def try_tag(p):
    f = os.path.join(try_dir(p), "TAG")
    if not (p.get("try") and os.path.exists(f) and os.path.exists(os.path.join(try_dir(p), "image.iso.gz"))):
        return None
    with open(f) as fh:
        tag = fh.read().strip()
    if demo_parts(p, tag) or os.path.exists(os.path.join(try_dir(p), "disk.img.gz")):
        return tag
    return None


def try_release(d):
    return d.get("demo") or d["latest"]


def need_try(p, d):
    return bool(p.get("try")) and bool(d["latest"]) and try_tag(p) != try_release(d)["tag_name"]


def gzip_to(src, dst):
    # mtime=0 and no file name in the header: the same release always gives
    # the same bytes, so a rebuild never makes a new commit.
    with open(src, "rb") as fin, open(dst, "wb") as raw_out:
        with gzip.GzipFile(filename="", fileobj=raw_out, mode="wb", compresslevel=9, mtime=0) as gz:
            shutil.copyfileobj(fin, gz)


def update_try(p, d):
    if not need_try(p, d):
        return
    rel = try_release(d)
    tag = rel["tag_name"]
    if not re.fullmatch(r"v[0-9A-Za-z.-]+", tag):
        raise RuntimeError("unexpected release tag %r" % tag)
    work = tempfile.mkdtemp(prefix="bos-try-")
    try:
        new = os.path.join(work, "try")
        os.makedirs(new)
        if d.get("demo"):
            data = http_get(demo_asset(rel)["browser_download_url"], binary=True)
            z = zipfile.ZipFile(io.BytesIO(data))
            iso = os.path.join(work, "demo.iso")
            with open(iso, "wb") as f:
                f.write(z.read("booleos-demo.iso"))
            os.makedirs(os.path.join(new, tag))
            count = 0
            for n in z.namelist():
                m = DEMO_PART.match(n)
                if m:
                    with open(os.path.join(new, tag, m.group(1)), "wb") as f:
                        f.write(z.read(n))
                    count += 1
            if not count:
                raise RuntimeError("the %s demo zip has no disk parts" % tag)
        else:
            iso, disk = release_images(rel, work)
            if not iso or not disk:
                print("try: the %s zip has no ISO and disk image, keeping the old image" % tag, file=sys.stderr)
                return
            gzip_to(disk, os.path.join(new, "disk.img.gz"))
        gzip_to(iso, os.path.join(new, "image.iso.gz"))
        with open(os.path.join(new, "TAG"), "w") as f:
            f.write(tag + "\n")
        # The whole folder is replaced, so an old release's files do not stay.
        outdir = try_dir(p)
        shutil.rmtree(outdir, ignore_errors=True)
        shutil.copytree(new, outdir)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def try_bytes(p):
    """What Start downloads before booting. Disk parts come later, on demand."""
    names = ["image.iso.gz"] + ([] if demo_parts(p, try_tag(p)) else ["disk.img.gz"])
    return sum(os.path.getsize(os.path.join(try_dir(p), n)) for n in names)


def try_section(p, d, lang):
    t = T[lang]
    tag = try_tag(p)
    if not tag:
        return ""
    return """<section id="try-it">
  <h2>%s</h2>
  <p>%s</p>
  <a class="button" href="%s/%s/try/">%s <span>%s</span></a>
</section>""" % (esc(t["try_title"].format(name=p["name"])),
                 esc(t["try_section_text"].format(name=p["name"], tag=tag)),
                 prefix(lang), p["slug"], esc(t["try_open"]),
                 esc(t["try_about"].format(mb=t["size_mb"].format(try_bytes(p) / 1e6))))


def project_try(lang, p, d):
    t = T[lang]
    tag = try_tag(p)
    name = p["name"]
    slug = p["slug"]
    parts = demo_parts(p, tag)
    keys = [("esc", "Esc"), ("left", "\u2190"), ("up", "\u2191"), ("down", "\u2193"), ("right", "\u2192"), ("enter", "Enter")]
    key_html = "".join('<button type="button" class="key" data-key="%s">%s</button>' % (k, esc(label)) for k, label in keys)
    config = {
        "lib": "/assets/v86/libv86.js?v=" + asset_version("assets/v86/libv86.js"),
        "wasm": "/assets/v86/v86.wasm?v=" + asset_version("assets/v86/v86.wasm"),
        "bios": "/assets/v86/seabios.bin?v=" + asset_version("assets/v86/seabios.bin"),
        "vgabios": "/assets/v86/vgabios.bin?v=" + asset_version("assets/v86/vgabios.bin"),
        "iso": "/assets/try/%s/image.iso.gz?v=%s" % (slug, tag),
        "disk": None if parts else "/assets/try/%s/disk.img.gz?v=%s" % (slug, tag),
        "bytes": try_bytes(p),
        "ready": p["try"].get("ready") if isinstance(p["try"], dict) else None,
        "text": {k[4:]: t[k].format(name=name) for k in
                 ("try_checking", "try_slow", "try_booting", "try_running", "try_off", "try_nosupport",
                  "try_mouse_free", "try_mouse_held")},
    }
    intro = md(read_content(slug + "-try", lang))
    lead, note, image_key, badge = t["try_lead"], t["try_note"], "try_image", version_badge(p, d, lang)
    if parts:
        config["parts"] = {"url": "/assets/try/%s/%s/freedoom-disk.img.zst" % (slug, tag),
                           "size": len(parts) * PART_SIZE, "chunk": PART_SIZE}
        config["memory"] = 256 << 20
        extra = sum(os.path.getsize(os.path.join(try_dir(p), tag, n)) for n in parts)
        lead = t["try_lead_demo"].format(name=name, tag=tag)
        intro += "<p>%s</p>" % esc(t["try_demo_text"].format(mb=t["size_mb"].format(extra / 1e6)))
        note, image_key = t["try_demo_note"], "try_demo_image"
        if "-rc" in tag:
            badge = '<span class="version next"><span class="vlabel">%s</span> %s</span>' % (esc(t["rc"]), esc(tag))
    # Keep "{done}", "{total}" and "{msg}" for the script to fill in.
    config["text"]["loading"] = t["try_loading"]
    config["text"]["error"] = t["try_error"]
    cfg_json = json.dumps(config, ensure_ascii=False).replace("</", "<\\/")
    credit = t["try_credit"].format(
        v86='<a href="https://github.com/copy/v86">v86</a> %s' % V86_VERSION,
        license='<a href="/assets/v86/LICENSE">%s</a>' % esc(t["try_license"]),
        source='<a href="https://www.seabios.org">%s</a>' % esc(t["try_source"]))
    image = esc(t[image_key].format(tag=tag))
    image = image.replace(esc(tag), '<a href="https://github.com/%s/releases/tag/%s">%s</a>' % (esc(p["repo"]), esc(tag), esc(tag)), 1)
    body = """<section class="hero small-hero"><h1>%(title)s</h1>%(badge)s<p class="tagline">%(lead)s</p></section>
<section class="try" id="try">
  <div class="try-intro">%(intro)s</div>
  <div class="try-panel">
    <p class="try-msg" role="status" aria-live="polite"></p>
    <div class="try-start"><button type="button" class="button" data-act="start">%(start)s <span>%(about)s</span></button></div>
    <div class="try-slow" hidden><button type="button" class="button" data-act="anyway">%(anyway)s</button> <button type="button" class="button quiet" data-act="cancel">%(cancel)s</button></div>
    <div class="try-bar" hidden><span></span></div>
  </div>
  <div class="try-screen" hidden><div class="try-vm"><div class="try-text"></div><canvas></canvas></div></div>
  <p class="try-mouse muted small" hidden></p>
  <div class="try-controls" hidden>
    <div class="try-keys">%(keys)s</div>
    <form class="try-type"><input type="text" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="%(type_label)s" placeholder="%(type_label)s"><button type="submit" class="key">%(send)s</button></form>
    <div class="try-power"><button type="button" class="key" data-act="full">%(full)s</button><button type="button" class="key" data-act="stop">%(stop)s</button></div>
  </div>
  <p class="muted small">%(note)s</p>
  <p class="muted small">%(image)s %(credit)s</p>
</section>
<script type="application/json" id="try-config">%(cfg)s</script>
<script src="/assets/try.js?v=%(js_v)s" defer></script>""" % {
        "title": esc(t["try_title"].format(name=name)), "badge": badge,
        "lead": esc(lead), "intro": intro,
        "start": esc(t["try_start"].format(name=name)),
        "about": esc(t["try_about"].format(mb=t["size_mb"].format(try_bytes(p) / 1e6))),
        "anyway": esc(t["try_anyway"]), "cancel": esc(t["try_cancel"]), "keys": key_html,
        "type_label": esc(t["try_type_label"].format(name=name)), "send": esc(t["try_send"]),
        "full": esc(t["try_full"]), "stop": esc(t["try_stop"]), "note": esc(note),
        "image": image, "credit": credit, "cfg": cfg_json, "js_v": asset_version("assets/try.js")}
    return page(lang, "/%s/try/" % slug, t["try_title"].format(name=name), lead,
                project_nav(lang, p, "try/") + body, slug)


def project_guide(lang, p, d):
    t = T[lang]
    tag = d["guide_tag"]
    title = t["guide_title"].format(name=p["name"])
    folder = os.path.dirname(p["guide"])
    # Relative links in the file point next to it in the repository.
    text = re.sub(r"\]\((?!https?:|mailto:|#)", "](%s/" % folder, d["guide"])
    text = re.sub(r"^# .*\n", "", text, count=1)
    body = """<section class="hero small-hero"><h1>%s</h1><p class="muted small">%s</p></section>
<section class="doc">%s</section>""" % (
        esc(title), esc(t["guide_note"].format(tag=tag)), add_heading_ids(md(text, p["repo"], tag)))
    return page(lang, "/%s/app-guide/" % p["slug"], title, title, project_nav(lang, p, "app-guide/") + body, p["slug"])


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def write(path, text):
    full = os.path.join(ROOT, path.lstrip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    with open(os.path.join(SRC, "site.json"), encoding="utf-8") as f:
        site = json.load(f)
    projects = [p for p in site["projects"] if p.get("public", True)]
    site["projects"] = projects
    PROJECTS[:] = projects
    data = {p["slug"]: fetch_project(p) for p in projects}
    for p in projects:
        p["_released"] = bool(data[p["slug"]]["tag"])
        p["_has_changelog"] = bool(data[p["slug"]]["changelog"])
        p["_has_roadmap"] = bool(data[p["slug"]]["roadmap"])
        p["_has_guide"] = bool(data[p["slug"]].get("guide"))

    if "--need-screens" in sys.argv:
        need = any(need_screens(p, data[p["slug"]]) for p in projects)
        print("true" if need else "false")
        return

    if "--no-screens" not in sys.argv:
        for p in projects:
            update_screens(p, data[p["slug"]])
    if "--no-try" not in sys.argv:
        for p in projects:
            update_try(p, data[p["slug"]])

    out = {}
    for lang in LANGS:
        pre = prefix(lang)
        out[pre + "/index.html"] = org_index(lang, site, data)
        for p in projects:
            d = data[p["slug"]]
            base = "%s/%s/" % (pre, p["slug"])
            out[base + "index.html"] = project_index(lang, p, d)
            if not p["_released"]:
                continue
            out[base + "download/index.html"] = project_download(lang, p, d)
            if d["changelog"]:
                out[base + "changelog/index.html"] = project_doc(lang, p, d, "changelog")
            if d["roadmap"]:
                out[base + "roadmap/index.html"] = project_doc(lang, p, d, "roadmap")
            if try_tag(p):
                out[base + "try/index.html"] = project_try(lang, p, d)
            if p["_has_guide"]:
                out[base + "app-guide/index.html"] = project_guide(lang, p, d)

    for path, text in out.items():
        write(path, text)

    # Machine-readable summary, also used by the version check in site.js.
    summary = {p["slug"]: {"tag": data[p["slug"]]["tag"],
                           "published_at": (data[p["slug"]]["latest"] or {}).get("published_at"),
                           "dev": data[p["slug"]]["dev"]} for p in projects}
    write("/data/projects.json", json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print("built %d pages" % len(out))


if __name__ == "__main__":
    main()
