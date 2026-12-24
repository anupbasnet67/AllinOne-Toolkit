# All-in-One Toolkit — UI Design System

> **Read this before touching any UI code.** It is the single source of truth for how the
> app should look and behave. If something you need is not covered here, follow the
> spirit of the nearest rule and add the new rule to this file in the same change.

---

## 1. Design direction — "Paper & Pine"

A calm, **warm-light** workspace. Think of a well-lit desk: soft off-white paper, crisp
white cards sitting on it, dark ink for text, and one confident green-teal accent.

| Principle | What it means in practice |
|---|---|
| **Easy on the eyes** | No pure white page background, no pure black anywhere. The page is warm off-white, text is soft ink (`#23272E`), not `#000`. |
| **One accent, used sparingly** | Pine (`#2F6F62`) marks *the* main action and the active state. If everything is accented, nothing is. |
| **Images are the hero** | Tools work on images, so chrome stays quiet and neutral, and the canvas gets the most space. |
| **Calm feedback** | Status is shown with soft tinted banners and small icons, not red text dumped into a preview box. |
| **Consistent, not clever** | Every tool page uses the same template (§6), so a new tool feels familiar right away. |

**Explicitly NOT wanted:**
- A dark/black "hacker" or default-AI look. Dark mode is an *optional* secondary theme (§2.3) and is never the default.
- Neon gradients, glassmorphism, heavy drop shadows, or decorative fonts (no MV Boli, no Verdana).
- ALL-CAPS button labels (`BROWSE IMAGE`, `SAVE CROPPED IMAGE`). Use sentence case.
- Win95-style bevels and "pressed padding shift" effects.

---

## 2. Color tokens

All colors live in **one Python dict** (`ui/theme/tokens.py`). QSS and `QPainter` code
must read from the tokens. **Never hard-code a hex value in a widget.**

### 2.1 Light theme (default)

| Token | Hex | Use |
|---|---|---|
| `bg.canvas` | `#F5F3EE` | Window/page background (warm off-white) |
| `bg.surface` | `#FFFFFF` | Cards, panels, inputs, sidebar |
| `bg.sunken` | `#EFECE6` | Image wells, drop zones, track of sliders |
| `bg.hover` | `#F0EEE8` | Hover fill for neutral items (sidebar rows, ghost buttons) |
| `border.subtle` | `#E6E1D8` | Card borders, dividers |
| `border.strong` | `#CFC8BC` | Input borders, dashed drop-zone outline |
| `text.primary` | `#23272E` | Headings, body (matches logo ink) |
| `text.secondary` | `#5B606A` | Descriptions, labels |
| `text.muted` | `#8A8F98` | Placeholder, disabled, captions **only** (not for content that must be read) |
| `text.onAccent` | `#FFFFFF` | Text on primary buttons |
| `accent` | `#2F6F62` | Primary buttons, active sidebar item, focus ring, slider handle |
| `accent.hover` | `#285F54` | Hover of primary |
| `accent.pressed` | `#1F4D44` | Pressed of primary |
| `accent.subtle` | `#E4EFEB` | Active sidebar row fill, selected segment, drag-over tint |
| `highlight` | `#E3A43B` | Warm amber for non-text accents (badges, dots) |
| `highlight.strong` | `#9A6212` | Amber for **text**, e.g. the savings % in compressor results (plain `highlight` fails contrast as text) |
| `accent.border` | `#97B7B0` | Accent at ~50% on white: hovered tool card border, checked chip border |
| `success` / `success.bg` | `#3C8D5A` / `#E6F2EA` | Saved / compressed OK |
| `warning` / `warning.bg` | `#B7791F` / `#FBF1DE` | Target size not reachable, large file |
| `danger` / `danger.bg` | `#B4493F` / `#F8E7E4` | Invalid file, save failed |
| `overlay.scrim` | `rgba(35, 39, 46, 0.45)` | Dim area outside the crop selection |
| `checker.a` / `checker.b` | `#FFFFFF` / `#ECE8E1` | Checkerboard behind transparent images |

Contrast checks (WCAG AA): `text.primary` on `bg.canvas` ≈ 14:1, `text.secondary` on
white ≈ 6.3:1, white on `accent` ≈ 5.9:1. Keep any new pair at ≥ 4.5:1 for text.

### 2.2 Semantic rules
- **Red is only for errors.** Never use `danger` for neutral words like "or" or "No image selected".
- **Only one `accent`-filled button per screen**: the main action (Compress, Save).
- Status colors always come as a pair: tinted background + strong foreground + icon.

### 2.3 Optional "Dusk" theme (later, not default)
Warm graphite, **not black**: `bg.canvas #26272B`, `bg.surface #2F3035`, `bg.sunken #222326`,
`border.subtle #3A3B41`, `text.primary #ECEAE4`, `text.secondary #B5B2AA`,
`accent #6FB3A2`, `accent.subtle #2F4541`. Same token names, so switching themes only swaps the dict.

---

## 3. Typography

Font family: **`Segoe UI Variable`**, with fallback `Segoe UI`, then the system sans.
Set it once on `QApplication` and don't set font families on individual widgets.

| Role | Size | Weight | Color | Example |
|---|---|---|---|---|
| `display` | 22pt | Semibold (600) | `text.primary` | Home greeting |
| `title` | 16pt | Semibold (600) | `text.primary` | Tool page title ("Image Compressor") |
| `subtitle` | 10pt | Regular | `text.secondary` | One-line description under the title |
| `section` | 10.5pt | Semibold (600) | `text.primary` | Inspector section headings ("Crop ratio") |
| `body` | 10pt | Regular | `text.primary` | Default |
| `label` | 9.5pt | Medium (500) | `text.secondary` | Field labels |
| `caption` | 8.5pt | Regular | `text.muted` | "PNG, JPG, WebP · up to 50 MB" |
| `stat` | 18pt | Semibold, tabular numbers | `text.primary` | "412 KB" in results |

Rules: use sentence case everywhere. Never go below 8.5pt. Use at most two weights per
component.

---

## 4. Spacing, radius, elevation, sizing

- **Spacing scale (px):** `4, 8, 12, 16, 24, 32, 48`. Use nothing else for margins, padding or gaps.
- **Radius:** `6` small (inputs, buttons, chips) · `10` medium (cards, panels, drop zones) · `14` large (home tool cards). Fully round only for avatars/handles.
- **Elevation:** prefer a 1px `border.subtle` over shadows. A shadow is allowed **only** on home tool cards and toasts, via `QGraphicsDropShadowEffect(blurRadius=24, offset=(0,4), color=rgba(35,39,46,0.08))`.
- **Hit targets:** at least 32px tall for every clickable control, 36px for primary buttons.
- **Window:** default size 1180×760, minimum 960×640.
- **Sidebar:** 232px expanded, 64px collapsed.
- **Top bar:** 56px tall.
- **Inspector panel** (right side of tool pages): 300px fixed.

---

## 5. App shell

```
┌──────────────┬──────────────────────────────────────────────────────────┐
│ [Ai1] All in │  ☰   Image Compressor                         (⚙)        │  ← top bar 56px, bg.surface,
│       One    │──────────────────────────────────────────────────────────│    bottom border.subtle
│              │                                                          │
│ TOOLS        │                                                          │
│ ▣ Compressor │                  page content (bg.canvas)                │
│ ▣ Cropper    │                  padding 24 / 32                         │
│              │                                                          │
│              │                                                          │
│ ──────────── │                                                          │
│ ⚙ Settings   │                                                          │
└──────────────┴──────────────────────────────────────────────────────────┘
   sidebar 232px, bg.surface, right border.subtle
```

**Sidebar**
- Brand row at top: `allinonelogo.png` at 32px plus "All in One" in `section` weight. Clicking it goes Home. Do **not** use `pfp.png` as the brand.
- An overline label "TOOLS" (caption, letter-spacing 0.6px, muted). This is the only place caps are allowed.
- Item: 36px tall, radius 6, 12px left padding, 20px icon, 12px gap, `body` text.
  - Normal: transparent, `text.secondary`, icon tinted `text.secondary`.
  - Hover: `bg.hover`, `text.primary`.
  - Active (checked): `accent.subtle` fill, `accent` text + icon, semibold, plus a 3px `accent` bar on the left edge.
- **Hide placeholder items** (App3/App4). Only show tools that exist.
- Collapsed mode shows icons only, centered, with tooltips. Use the **same** item states.
- Keep **one** sidebar widget and toggle its width/labels, rather than two duplicated widgets (`icons_only_widget` / `icons_name_widget`) kept in sync by signals.

**Top bar**
- Menu toggle: a flat ghost icon button (32×32, radius 6, hover `bg.hover`). No bevel.
- Current page title in `section` style. On Home, show "Home".

---

## 6. Tool page template (every tool uses this)

```
 Image Cropper                                                   ← title
 Drag on the image to select an area, then save the result.      ← subtitle
┌───────────────────────────────────────────────┐ ┌───────────────────────┐
│                                               │ │ Source                │
│                                               │ │ [ Open image…   ⌘O ]  │
│            WORKSPACE (card, radius 10)        │ │ photo.jpg · 2.4 MB    │
│      drop zone / canvas, bg.sunken            │ │───────────────────────│
│                                               │ │ Crop ratio            │
│                                               │ │ (Free|1:1|4:3|16:9|…) │
│                                               │ │───────────────────────│
│                                               │ │ Transform             │
│                                               │ │ [↺] [↻]   Zoom ──●──  │
│                                               │ │───────────────────────│
│                                               │ │ Preview               │
│                                               │ │ ┌───────────────────┐ │
│                                               │ │ └───────────────────┘ │
│                                               │ │ 1080 × 1080 px        │
└───────────────────────────────────────────────┘ │───────────────────────│
                                                  │ [Reset]  [ Save… ]    │ ← sticky footer
                                                  └───────────────────────┘
   workspace: stretch                                 inspector: 300px
```

- Page padding: 24px top, 32px sides. Title → subtitle gap 4px. Header → content gap 24px. Workspace ↔ inspector gap 16px.
- **Workspace card:** `bg.surface`, 1px `border.subtle`, radius 10, inner padding 16. The image area inside is `bg.sunken` with radius 6.
- **Inspector:** `bg.surface` card split into **sections** (16px padding, `section` heading, 12px gap, divider `border.subtle` between sections). Primary + secondary actions sit in a footer pinned to the bottom.
- Title/subtitle are left-aligned (not centered), in the shared font.

---

## 7. Components

Implement these once, in `ui/components/`, and reuse them. Style them with
`objectName` or a **dynamic property** (`variant`, `state`) in the global QSS, never
with `widget.setStyleSheet(...)`.

### 7.1 Buttons — `QPushButton[variant="..."]`
| Variant | Normal | Hover | Pressed | Disabled |
|---|---|---|---|---|
| `primary` | `accent` bg, white text, no border | `accent.hover` | `accent.pressed` | `bg.sunken` bg, `text.muted` |
| `secondary` | `bg.surface`, 1px `border.strong`, `text.primary` | `bg.hover` | `border.strong` bg | muted text |
| `ghost` | transparent, `text.secondary` | `bg.hover`, `text.primary` | `bg.sunken` | muted |
| `danger` | `bg.surface`, `danger` text, 1px `danger` @40% | `danger.bg` | — | muted |

Height 36 (primary) / 32 (others), padding 0 16px, radius 6, `body` semibold for primary,
medium for others. Icon + label gap 8px. **Do not move padding on press.** Disable the
primary button until its inputs are valid (e.g. no image loaded → Compress disabled).

### 7.2 Inputs (QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox)
- Height 32, radius 6, `bg.surface`, 1px `border.strong`, padding 0 10px, `text.primary`.
- Hover: border `text.muted`. Focus: 2px `accent` border (shrink padding by 1px so the text doesn't jump).
- Invalid: property `state="error"` sets border `danger` and shows a caption below in `danger` with an icon.
- Units go **inside** the field as a suffix ("KB"), not in a separate floating label.
- Combo dropdown list: `bg.surface`, radius 6, selected row `accent.subtle` with `accent` text. Never use an accent fill with white text in lists.

### 7.3 Segmented control (replaces the aspect-ratio combo)
A row of checkable, auto-exclusive buttons in one `bg.sunken` track (radius 6, padding 2).
The selected segment is `bg.surface` with a 1px `border.subtle` and `text.primary`.
Unselected segments are transparent with `text.secondary`. "Custom" reveals W/H spin boxes below.

### 7.4 Slider
Groove 4px, `bg.sunken`, radius 2. Filled part (`sub-page`) is `accent`. Handle is 16px,
white fill with a 2px `accent` border. Show the value as a caption to the right ("125%").

### 7.5 Drop zone (empty workspace state)
- `bg.sunken`, 1.5px **dashed** `border.strong`, radius 10.
- Centered stack: upload icon (40px, `text.muted`), "Drop an image here" (`title` 13pt, `text.primary`), "or" (caption, muted, **not red**), `secondary` button "Browse files", then the caption "PNG, JPG, JPEG, WebP".
- Drag-over (`state="drag"`): border `accent` dashed, bg `accent.subtle`, icon tinted `accent`, text "Release to open".
- The whole zone is clickable and opens the file dialog.

### 7.6 Image well / preview
- Shows the image `KeepAspectRatio`, centered, on a **checkerboard** (`checker.a/b`, 8px squares) so transparency is visible.
- Below it is a meta line in caption style: `filename.jpg · 1920 × 1080 · 2.4 MB`.
- Empty state: muted icon + "No image yet" in `text.muted`, never red.

### 7.7 Crop overlay (CropCanvas painting)
- Outside the selection: `overlay.scrim`.
- Selection border: 1.5px white line with a 1px `rgba(35,39,46,0.6)` outer line, so it shows on both light and dark images.
- Rule-of-thirds guides inside: 1px white @ 35% (only while dragging).
- 8 handles (corners + edges): 10px squares, white fill, 1.5px `accent` border, radius 2.
- **Gestures** (decided on press, cursor shows which one you'll get):
  - within 10px of an edge/corner → resize (a corner keeps the opposite corner fixed; an edge with a locked ratio grows around the center),
  - inside the selection → move, **unless** it covers ≥ 85% of the image, then drag draws a new selection (otherwise Free mode, which starts at the full image, can't be drawn in),
  - anywhere else, including the padding around the image → draw a new selection,
  - a click or a drag under 4px keeps the previous selection; double-click selects everything.
- A locked ratio is kept even when the selection is clamped to the image border.
- A dimension pill near the selection while dragging: `1080 × 720`, white text on `rgba(35,39,46,0.8)`, radius 6.

### 7.8 Status banner & toast
- **Inline banner** (inside the inspector, above the footer): radius 6, `*.bg` fill, 16px icon + text in the strong color, padding 8 12.
- **Toast** (top-right of the content area, auto-hides after 3.5s): white card, shadow, 4px left bar in the status color, title + one line. Use it for "Saved to …" with an "Open folder" ghost action.
- Never write status messages into the image preview label.

### 7.9 Result stats (compressor)
```
 Before        After          Saved
 2.4 MB   →    486 KB         80%     ← "Saved" value in highlight (amber)
```
`caption` labels above `stat` numbers, laid out horizontally in a `bg.sunken` card, radius 10.

### 7.10 Home tool card
220×160 min, `bg.surface`, 1px `border.subtle`, radius 14, padding 20, soft shadow. It
holds a 40px icon in a 48px `accent.subtle` rounded square, then the tool name (`section`),
then a 2-line description (`subtitle`). Hover: border `accent` @ 50% and `cursor: pointer`.
Click opens the tool. Cards go in a responsive grid (gap 16).

### 7.11 Icons
- Use **one consistent line-icon set** (e.g. Lucide or Tabler, MIT) as SVGs in `icons/`, 1.75px stroke, 20px in UI, 16px inline.
- Recolor at runtime by replacing `currentColor` in the SVG before loading it into `QIcon`, so icons follow the tokens (secondary, accent when active).
- The existing full-color PNG icons (`compression.png`, `imageCrop.png`) can stay **only** inside home tool cards as illustrations. Use line icons in the sidebar and buttons.

### 7.12 Page grid (Images → PDF)
- A `QListWidget#PageGrid` in wrapping list mode, so the **visual order is the page order**. Cards stretch to fill each row (min width 164px).
- The well is `bg.sunken`, radius 6, padding 8. While files are dragged in from outside, it turns `accent.subtle`.
- **Card** (painted by `PageCardDelegate`):
  - `bg.surface`, 1px `border.subtle`, radius 10. Hover: `accent.border`. Selected: `accent.subtle` fill and a 2px `accent` border.
  - Thumbnail in a sunken well, with a page-number badge (`overlay.pill`, or `accent` when selected) in the top-left corner.
  - File name (9pt, middle-elided), then a caption: `688 KB · was 4.7 MB`.
  - Pending: the entry's `pending_label` (default "Compressing…"; the PDF Toolkit uses "Loading…" for PDF pages) in the well, or an "Updating…" pill over the old thumbnail while it is being redone.
- **Input:**
  - Drag to reorder. Drop files from outside to add them.
  - `Ctrl+←/→` moves the selection, `Del` removes it.
  - Right-click: Move to start / Move to end / Rotate / Remove.
- **Removing** always shows an `info` toast with **Undo**.

### 7.13 Menus
`QMenu`: `bg.surface`, 1px `border.subtle`, radius 8, padding 4. Items have radius 4, padding 6/16/6/12, hover `bg.hover`, and a 1px `border.subtle` separator.
Open a menu from a normal `secondary` button with `menu.exec(...)`. Don't use `setMenu`, because it adds Fusion's arrow.

---

### 7.14 Signature dialog
`SignatureDialog` (`ui/components/signature.py`), the only custom dialog:
- Title "Add your signature", a caption saying it's saved only on this computer, and a *Draw / Upload photo* segmented control.
- **Draw:** `SignaturePad` is a white "paper" area (radius 8, `border.strong`) with a signing line and a small × at 72% height. A muted placeholder reads "Sign here with your mouse, touchpad or pen". Strokes are drawn in black ink.
- **Upload photo:** a white preview (`#SignaturePreview`), "Choose photo…", and a caption explaining that the paper is removed automatically. Problems go in a `StatusBanner` inside the dialog: `warning` for "no signature found", `danger` for an unreadable file.
- Footer: `ghost` Clear (draw mode only), `secondary` Cancel, and `primary` "Use signature", which stays disabled until there is a signature.
- `signature_pixmap(signature, w, h, ink)` renders previews, such as the inspector thumbnail (`#SignatureThumb`).

## 8. Page specs

### 8.1 Home
- Top-left greeting: `display` "Welcome back" + `subtitle` "Pick a tool to get started."
- A grid of tool cards (§7.10), one per available tool.
- Optional later: a "Recent files" list below the grid.
- Fix: the logo path must point to an existing file (`icons&images/allinonelogo.png`, via resources).

### 8.2 Image Compressor
- Workspace: drop zone (§7.5) → after load, an image well (§7.6).
- Inspector sections:
  1. **Source**: file name, dimensions, size; a "Replace" ghost button.
  2. **Target size**: number input with a "KB" suffix (default 500). Quick-pick chips: `100 KB · 250 KB · 500 KB · 1 MB`.
  3. **Output**: format (JPG for now) shown as read-only info: "Saved as JPG for best compression".
  4. **Result** (after a run): result stats (§7.9) + banner. If the target couldn't be reached, show a `warning` banner: "Couldn't reach 100 KB — smallest possible is 182 KB."
  5. Footer: `primary` "Compress & save…" (disabled until an image is loaded).

### 8.3 Image Cropper
- Workspace: drop zone → CropCanvas (§7.7) inside the image well. Show the zoom % as an overlay pill in the bottom-right corner.
- Inspector sections: Source · Crop ratio (segmented control, §7.3) · Transform (rotate ↺ ↻ as icon `secondary` buttons, zoom slider) · Preview (checkerboard well + output dimensions) · Footer: `ghost` "Reset", `primary` "Save…".
- After saving: a success toast, and keep the image loaded. Don't wipe the canvas, because the user may want another crop. Offer "Start over" as a ghost button instead.

---

### 8.4 Images to PDF
- Workspace: a multi-file drop zone ("Drop all your images here"; folders allowed) → page grid (§7.12). Above the grid is a toolbar with `Add images`, `Sort` (menu), the caption "Drag cards to reorder" (with keyboard tips in its tooltip), and icon buttons rotate ↺ ↻ and remove, which are enabled when something is selected.
- Inspector sections:
  1. **Your PDF**: "5 pages · originals 19.1 MB", then the *Estimated size* `stat`, then a note: "80% smaller…", "Still compressing 2 of 5…", or "Will be reduced to fit under 5 MB…".
  2. **Size & quality**:
     - Segmented *Small / Balanced / High*, with a hint about pixel size.
     - *Keep PDF under*: *No limit / 2 / 5 / 10 MB*.
     - *Color / Black & white*.
  3. **Page layout**:
     - *Letter / A4 / Fit image*. The default comes from the system locale (Letter for US).
     - Orientation *Auto / Portrait / Landscape*, hidden for *Fit image*.
     - Margins *None / Small / Normal*.
  4. Footer: `ghost` "Clear" and `primary` "Create PDF". The primary button reads "Compressing 3 of 5…" until all pages are ready, and is disabled until then.
- Pages are compressed **when added** (background thread pool), so creating the PDF is near-instant unless a size limit forces another pass. Changing quality, color or rotation re-compresses only the affected pages.
- After creating: a `success` banner and a toast with **Open file**. The pages stay, so the user can tweak and create again. If the limit is unreachable: a `warning` banner with the smallest size achieved.

### 8.5 PDF Toolkit
- Workspace: a multi-file drop zone ("Drop PDFs and images here") → page grid (§7.12), where **every page of every file is a card**. The caption reads *file.pdf · Page 3 of 12*, or *Image · 970 KB*.
- Toolbar: `Add files`, `Order` (menu: *Original order*, *Reverse order*), the "Drag cards to reorder" hint, then rotate ↺ ↻ and remove.
- Context menu: Move to start/end · *Select all pages from this file* · Extract selected… · Rotate · Remove.
- Inspector sections:
  1. **Your PDF**: "5 pages from 3 files", the *Estimated size* `stat`, and a caption note under it that depends on the size limit:
     - No limit: "PDF pages are copied as they are…", or, above 10 MB, a suggestion to pick a limit because many upload sites stop at 10 MB. This is a quiet hint, never a dialog.
     - With a limit: *already under* · *will be compressed to fit* · *compressed a lot, photos look softer* · *very small for this many photos, may not fit* · *mostly text, may not fit*. The wording is honest and based on how much of the file is images.
  2. **File size**: "Keep PDF under", a 3-column segmented control *Original / 1 MB / 2 MB / 5 MB / 10 MB / Custom* (default *Original*). *Custom* reveals a `QDoubleSpinBox` with an " MB" suffix. A caption explains that only photos and scans are compressed. The limit applies to both Create PDF and Extract selected.
  3. **Selected pages**: selection count (or a how-to-select hint) and a `secondary` "Extract selected…" button.
  4. **Image pages**, **shown only when images are present**: Quality *Small / Balanced / High*, and Page size *Letter / A4 / Fit image* (default from locale).
  5. Footer: `ghost` "Clear" and `primary` "Create PDF". The primary button waits only for image compression; PDF thumbnails can still be loading.
- Rotation is applied at save time with `/Rotate` (lossless). Thumbnails rotate instantly in the UI.
- Problem files are listed in one banner: `danger` if any PDF was left out (password-protected / invalid), `info` for skipped duplicates or non-PDF files.
- Saving with a limit: the primary button shows "Saving… 3/12", then "Compressing… 40%". On success the banner reads "Saved 12 pages · 1.8 MB, down from 9.6 MB." If the limit is unreachable, a `warning` banner gives the smallest size achieved and why (text, fonts and drawings can't be compressed without blurring them).
- Suggested names: `Merged.pdf` · `<name>_edited.pdf` (a single source file) · `<name>_pages_2-5.pdf` (extract from one PDF).

### 8.6 Fill PDF
- Purpose: type on templates (forms, worksheets, applications) without the layout falling apart, as it does when such a PDF is opened in Docs or Word.
- Workspace: a single-file drop zone ("Drop a PDF to fill in") → a `QGraphicsView` (`#FillView`, `bg.sunken`) showing every page as white paper, stacked vertically with a 24pt gap. Scene units are **PDF points**, so typed text matches the saved PDF 1:1. The view fits the page width by default.
- Toolbar: `Open PDF`, undo ↶, the hint "Click to type · double-click to edit" (more in its tooltip), then zoom − / % / + and `Fit width`. Ctrl+scroll zooms.
- Interaction:
  - A click on empty paper adds the current tool's item. A new text box starts in editing mode.
  - With the Text tool, **dragging a box** (more than 6px) draws a dashed `accent` rectangle and makes a text area that **wraps** at that width.
  - Selected text shows a small `accent` bar on its right edge. Dragging the edge sets the wrap width, and does so for single-line text too. Selected signatures show a corner square; dragging it resizes the signature and keeps its shape. Marks have a 10pt invisible margin so these handles are easy to grab.
  - Clicking elsewhere, or Esc, finishes typing. That click only finishes; it doesn't add another box. An empty box disappears and isn't an undo step.
  - Drag to move, double-click (or Enter) to edit, Del removes, arrows nudge (Shift = 10pt), Ctrl+Z undoes. Items can't leave their page.
  - **Snap to blank lines:** text placed near a horizontal underline sits 2pt above it.
- Added items show a 1.25px `accent` rounded outline when selected or being edited, never Qt's dashed focus box.
- **Ink is document content, not UI:** black `#111111` or blue `#1A3E9A`, in Arial. These live in the logic module, not in tokens.
- Existing form fields (fillable PDFs) get a soft `highlight` tint (stronger when focused) with a `border.strong` outline. Text fields are always ready to type into, and Tab/Enter moves to the next field. Checkboxes toggle on click or Space.
- Inspector sections:
  1. **Form fields**, shown only for fillable PDFs: counts, a note about fields left to a PDF reader (lists and option buttons), and a `secondary` "Go to first field" button.
  2. **Click to add**: a 3-column segmented control *Text / Check ✓ / Cross ✗ / Date / Sign*, a caption hint per tool, and *Snap to blank lines* On/Off.
  3. **Your signature**, shown when *Sign* is chosen or a signature is saved: a white thumbnail in the current ink, a caption, `secondary` "Add signature…" / "Change…", and `ghost` "Forget". Forgetting removes it from this computer; signatures already placed stay.
  4. **Text style**: Size with `A−` / `A+` around "11 pt", and Ink *Black / Blue*. The caption says whether the style applies to the selection or to what's added next.
  5. Footer: `ghost` "Clear" (removes everything you added and restores field values, with Undo in a toast) and `primary` "Save PDF".
- **Signatures:** the first Sign click opens the signature dialog (§7.14), and later clicks place the saved one straight away. A signature is 150pt wide when placed; near a blank line it sits on the line, dipping slightly below it. *Ink* and `A−/A+` apply to it too. It's stored in `QSettings` as JSON (strokes, or an ink mask PNG). In the PDF, drawn signatures become vector paths and photo signatures become a transparent image.
- Saving: the suggested name is `<name>_filled.pdf`. Success shows a banner and a toast with **Open file**. Opening another PDF with unsaved changes asks first with a standard Discard / Cancel question; this is the only confirm dialog in the app, because losing typed work is costly.

## 9. Interaction & accessibility
- **Keyboard:** `Ctrl+O` open, `Ctrl+S` save/compress, `Ctrl+R` reset, `Ctrl+B` toggle sidebar, `Ctrl+1..9` switch tools. Show shortcuts in tooltips.
- **Focus:** every focusable control shows a 2px `accent` focus border. Tab order follows the visual order (top → bottom in the inspector).
- **Cursors:** `PointingHandCursor` on clickable cards/buttons, `CrossCursor` on the crop canvas only (it's currently set on a caption label by mistake).
- **Motion:** keep it minimal. At most a 150ms `QPropertyAnimation` on sidebar width and toast fade. No other animation.
- **Long work:** run compression off the UI thread (`QThreadPool`/`QRunnable`), show an indeterminate progress state on the primary button ("Compressing…"), and disable inputs meanwhile.
- **Copy tone:** short, friendly, specific. "Couldn't open this file — try PNG, JPG or WebP." Not "Invalid File Selected".

---

## 10. Implementation architecture (Qt / PySide6 specifics)

```
main.py              # QApplication → apply_theme() → MainWindow
ui/
  shell.py           # MainWindow, Sidebar, top bar, shortcuts, TOOLS registry
  assets.py          # image_path(), icon(), icon_pixmap() — SVGs tinted by token
  theme/
    tokens.py        # LIGHT = {...}, DUSK = {...}  (§2). Tuples = painter-only rgba colors
    style.qss        # template using {{token.name}} placeholders
    __init__.py      # apply_theme(app), token(), color(), repolish()
  components/
    basics.py        # label(text, role), button(text, variant, icon_name), card(), format_bytes()
    surfaces.py      # DropZone, DropSurface, ImageWell, draw_checker(), fit_rect()
    controls.py      # Inspector, SegmentedControl, StatusBanner, Toast, ResultStats, ToolCard
    page_grid.py     # PageGrid + PageCardDelegate (§7.12)
    jobs.py          # JobRunner: run functions on a thread pool, results on the UI thread
    signature.py     # SignatureDialog, SignaturePad, signature_pixmap() (§7.14)
    tool_page.py     # ToolPage base class (§6 template + toast + notify_saved())
  pages/             # home.py + one file per tool (images_to_pdf, pdf_toolkit, pdf_filler, compressor, cropper)
  icons/             # *.svg line icons (stroke="currentColor")
```
Text styles are set with `label(text, role)` where role is one of `display, title, subtitle,
section, body, label, caption, overline, stat, link`. Buttons use `button(..., variant=...)`
with `primary, secondary, ghost, icon, chip, danger`.

Rules for the agent:
1. **Call `app.setStyle("Fusion")`** before applying QSS. The native Windows style ignores parts of QSS (combo arrows, spin buttons, sliders).
2. **One global stylesheet.** Remove all inline `setStyleSheet` calls from `app_main.py`, and all per-widget `styleSheet` properties from `firstQT.ui` (then regenerate `ui_all_in_one.py` with `pyside6-uic`). Remove `MainWindow`'s black background.
3. Also set a `QPalette` from the tokens (Window, Base, Text, Highlight=`accent`, HighlightedText) so native-drawn bits (dialogs, menus, selection) match.
4. QSS has **no variables, no box-shadow, no transitions**. Use token substitution for variables, `QGraphicsDropShadowEffect` for the two allowed shadows, and `QPropertyAnimation` for motion.
5. Style variants via dynamic properties: `btn.setProperty("variant", "primary")`. After changing a property at runtime, call `style().unpolish(w); style().polish(w)` (a helper already exists: `refresh_style`).
6. Custom-painted widgets (`CropCanvas`, checkerboard) read colors from `tokens`, not literals.
7. Tool pages are built in code from the components, not in Designer. Each tool is a `ToolPage` subclass registered in a list, so the sidebar, home cards and stacked widget are generated from that one registry. No more `app2_*`/`page_2` aliasing.

### Adding a new tool — checklist
- [ ] Logic in `apps/<tool>/<tool>_logic.py` (no Qt widgets in logic).
- [ ] Page subclasses `ToolPage`, uses the §6 template and §7 components only.
- [ ] Sets `name`, `subtitle`, `description`, `icon_name`, `illustration` and is added to `TOOLS` in `ui/shell.py`.
- [ ] Empty, loaded, working, success and error states all designed.
- [ ] No hard-coded colors or fonts; no `setStyleSheet` on individual widgets.
- [ ] Keyboard shortcuts + tooltips added.

---

## 11. Status

The redesign in this document is implemented (Home, Images to PDF, PDF Toolkit, Fill PDF, Image Compressor, Image Cropper).
The old Qt Designer files (`firstQT.ui`, `ui_all_in_one.py`, `resources*`, `app_main.py`) were removed;
everything is now built in code under `ui/`. Not yet built: the optional Dusk theme toggle,
and a Settings page.
