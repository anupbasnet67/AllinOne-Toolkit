# AGENTS.md — All-in-One Toolkit

Project context and working rules for AI coding agents (and humans). Read this first.
For anything visual, **`DESIGN.md` is the source of truth** — read it before touching UI code.

---

## 1. What this project is

A Windows-first desktop app (Python + PySide6) that bundles small productivity tools
behind one sidebar. Current tools:

| Tool | Page | Logic |
|---|---|---|
| Images to PDF: many images → compressed → ordered → one small PDF (size limit, B&W, page layout) | `ui/pages/images_to_pdf.py` | `apps/images_to_pdf/pdf_logic.py` |
| PDF Toolkit: merge PDFs + images, reorder/rotate/remove pages, extract selected, fit a size limit | `ui/pages/pdf_toolkit.py` | `apps/pdf_toolkit/toolkit_logic.py`, `shrink_logic.py` |
| Fill PDF: type on any PDF (snap to blank lines, wrapping boxes, ✓/✗/date, signatures), fill existing form fields | `ui/pages/pdf_filler.py` | `apps/pdf_filler/filler_logic.py` |
| Image Compressor: hit a target file size in KB (saves JPG) | `ui/pages/compressor.py` | `apps/image_compressor/compressor_logic.py` |
| Image Cropper — free/fixed-ratio crop, rotate, zoom, save PNG/JPG/WebP | `ui/pages/cropper.py` | `apps/image_cropper/cropper_logic.py` |

More tools are planned (see README roadmap).

## 2. Running it

```bash
pip install PySide6 Pillow pillow-heif pypdf   # Python 3.10+; pillow-heif is optional (HEIC photos)
python main.py
```

- The project folder is `icons&images` — **quote paths** containing `&` in shells.
- Dev machine is Windows 11; both PowerShell and Git Bash are used.
- The project has a `.venv` with all dependencies. The shell doesn't always activate it, and plain `python` may then be a system Python without pypdf. Run things with `.venv\Scripts\python.exe` (or activate the venv first), and install packages into it with `.venv\Scripts\python.exe -m pip install …`.
- HEIC support is registered once in `apps/image_compressor/compressor_logic.py` (`HEIF_SUPPORTED`). Tools must use that flag rather than importing `pillow_heif` themselves. Qt can't decode HEIC, so previews of HEIC files go through Pillow.

## 3. Architecture

```
main.py                 QApplication → apply_theme() → MainWindow
apps/<tool>/            pure logic: Pillow / file I/O. No widgets, no styling.
ui/
  shell.py              MainWindow, Sidebar, top bar, shortcuts, TOOLS registry
  theme/                tokens.py (colors/fonts) · style.qss (template) · apply_theme()
  assets.py             image_path(), tinted SVG icons (icon(), icon_pixmap())
  components/           shared widgets (buttons, labels, drop zone, inspector, toast, …)
  pages/                home.py + one file per tool
  icons/                line-icon SVGs using stroke="currentColor"
icons&images/           logo + full-color tool illustrations
```

Key rules:
- **The whole UI is built in code.** There are no Qt Designer `.ui` files any more — don't add them back.
- **Tools register in one place:** `TOOLS` in `ui/shell.py`. The sidebar, home cards, stacked pages and `Ctrl+1..9` shortcuts are generated from it.
- **Every tool page subclasses `ToolPage`** (`ui/components/tool_page.py`) and sets `name`, `subtitle`, `description`, `icon_name`, `illustration`. It fills `self.workspace_stack` (left) and `self.inspector` (right), and overrides `open_file()`, `primary_action()` and `reset()` for `Ctrl+O / Ctrl+S / Ctrl+R`.
- **Logic stays out of the UI.** Logic functions return data, such as `CompressionResult`, and the page decides how to show it.
- **Shared logic is reused, not copied.** Images to PDF compresses with `ImageProcessor` from the compressor (`load`, `encode`, `compress_to_bytes`), and its PDF writer embeds those JPEG bytes directly, with no re-encoding. The PDF Toolkit turns images into pages with that same writer (`pdf_bytes`) and copies PDF pages unchanged with pypdf. Fill PDF draws typed text into an overlay with `QPdfWriter` (fonts embedded, so text is selectable and any script works) and merges it onto the original pages with pypdf (`merge_transformed_page`, so rotated and cropped pages line up). It works in *display points*: the page as shown, origin top-left. Its size limit (`shrink_logic.py`) recompresses only the 8-bit RGB/gray images inside the PDF, also with `compress_to_bytes`. It never touches text, fonts or vectors, and skips image types where JPEG would hurt: CCITT/JBIG2 black-and-white scans, JPEG 2000, CMYK, indexed and masked images.
- **Slow work runs off the UI thread.** Prefer `JobRunner` (`ui/components/jobs.py`): `jobs.start(fn, *args, on_done=..., on_progress=...)` runs a plain function on a pool and delivers results on the UI thread. Older pages use their own `QRunnable`s. While it runs, disable the inputs and show the progress on the primary button.

## 4. UI rules (summary — full detail in DESIGN.md)

- Warm-light "Paper & Pine" theme. **No black or dark default UI**, and no neon, glassmorphism or decorative fonts.
- **Never hard-code colors or fonts** in widgets. Use tokens: QSS `{{token}}` placeholders in `style.qss`, and `ui.theme.color("token")` in `QPainter` code.
- **Never call `widget.setStyleSheet(...)`** on individual widgets. Style through the global QSS with an `objectName` or a dynamic property, and call `repolish()` after changing a property at runtime.
- Build with the helpers: `label(text, role)` and `button(text, variant, icon_name, tooltip)`. Roles: `display, title, subtitle, section, body, label, caption, overline, stat, link`. Variants: `primary, secondary, ghost, icon, chip, danger`.
- One `primary` button per screen. Use sentence case and never ALL CAPS (the sidebar `TOOLS` overline is the only exception).
- Show status with `inspector.banner.show_message(kind, text)` or `toast.show_toast(...)`, never as text inside an image preview. Kinds: `info, success, warning, danger`.
- Use red (`danger`) for errors only.
- If you add a UI pattern that DESIGN.md doesn't cover, **add the rule to DESIGN.md in the same change**.

## 5. Adding a new tool — checklist

1. Put the logic in `apps/<tool>/<tool>_logic.py`, plus `__init__.py`.
2. Create the page in `ui/pages/<tool>.py` as a subclass of `ToolPage`, using only existing components. Add a new component to `ui/components/` if you need one.
3. Add the page class to `TOOLS` in `ui/shell.py`.
4. Add a line icon SVG in `ui/icons/` if needed (24×24 viewBox, `stroke="currentColor"`, 1.75 stroke).
5. Design the empty, loaded, working, success and error states.
6. Update the README (features, roadmap, structure) and DESIGN.md §8 (the page spec).

## 6. Verifying changes

There is no test suite yet. Before calling UI work done:

```bash
# Smoke test without opening a window
QT_QPA_PLATFORM=offscreen python -c "import sys; from PySide6.QtWidgets import QApplication; \
from ui.theme import apply_theme; from ui.shell import MainWindow; \
app=QApplication(sys.argv); apply_theme(app); w=MainWindow(); w.show(); app.processEvents(); print('OK')"
```

- To check the look, render pages with `widget.grab().save("shot.png")`. Keep scripts and screenshots out of the repo.
- To check mouse interactions (e.g. the crop canvas), drive them with `QtTest.QTest.mousePress/mouseMove/mouseRelease` and assert on the resulting state.
- **Report honestly** what was verified and how: offscreen tests are not the same as a person using the app.

## 7. Git workflow

**Branches**
- Never commit directly to `main`. Do each piece of work on its own branch off `main`: `feature/<short-name>`, `fix/<short-name>`, `docs/<short-name>`.
- Work reaches `main` only through a pull request merged with **Squash and merge**. Each PR becomes one commit on `main`, so the PR title must read well as that commit's message.

**Commits on a branch**
- Commit the finished work **all at once**, in a single session, but **split into several commits grouped by related files and purpose**. Don't make one giant commit, and don't make one commit per file.
- Typical grouping, in dependency order so each commit makes sense on its own:
  1. Logic in `apps/` (bug fixes and behavior changes per tool)
  2. Theme, tokens, assets and icons (`ui/theme/`, `ui/assets.py`, `ui/icons/`)
  3. Shared components (`ui/components/`)
  4. Pages and shell wiring (`ui/pages/`, `ui/shell.py`, `main.py`), together with removal of the files they replace
  5. Docs (`README.md`, `DESIGN.md`, `AGENTS.md`)
- Leave out empty groups, and merge groups when they're tiny or tightly coupled.
- Message style: a short imperative subject (≤ 72 chars, e.g. `Add token-based theme and line icons`), a blank line, then a body explaining *why* when it isn't obvious.
- **Write the commit message only.** Don't add `Co-Authored-By:` lines, "Generated with …" footers, or any other attribution or trailers.

**Pull requests**
- Title: a short imperative summary. With squash-and-merge it becomes the commit on `main`.
- Description: what changed, why, and how it was verified. **No attribution**: no "🤖 Generated with Claude Code", no `Co-Authored-By:` lines, no tool or AI footers.
- Don't commit `__pycache__/`, `.venv/`, IDE settings, screenshots or scratch scripts. Check `git status` before committing.
- Commit, push and open PRs only when the user asks. Never force-push `main`. Never merge a PR yourself unless told to.

**Review before push (required)**
1. After committing, **stop**. Do not push in the same step, even if pushing was mentioned earlier.
2. Tell the user the branch name, how many commits it has, and each commit's subject, so they can review it in **GitKraken**. Local-only commits appear there before any push.
3. Push only after the user explicitly approves *after* that review, e.g. "looks good, push".
4. If the user asks for changes, it's fine to rewrite the unpushed commits (amend, re-group, reword) because nobody else has them. Once a branch is pushed, add new commits instead of rewriting.

**After a PR is squash-merged**
- `git checkout main && git pull`, then start the next branch from the updated `main`.
- The old feature branch is safe to delete locally (`git branch -D <name>`; `-D` because squash-merging means git can't see it as merged). Delete it on GitHub too, using the PR's *Delete branch* button.

## 8. Known gaps / ideas

- The optional "Dusk" theme tokens exist (`ui/theme/tokens.py`), but nothing in the UI switches to them yet.
- There is no Settings page yet.
- The compressor always outputs JPG. It could offer WebP, or downscale when the target can't be reached.
