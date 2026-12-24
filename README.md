# All-in-One Toolkit 🛠️

A modular desktop application built with **Python** and **PySide6**. This toolkit is designed as a central hub for various productivity apps, featuring **Images to PDF**, a **PDF Toolkit**, **Fill PDF**, a smart **Image Compressor** and an intuitive **Image Cropper**.

## 🖼️ Available Apps

### Images to PDF

Turn a batch of photos (homework, notes, receipts, scans) into one small, ordered PDF, ready to upload.

#### ✨ Key Features

* **Add everything at once**: drop many images or a whole folder. Duplicates and non-image files are skipped, with a message saying so.
* **Compressed as they arrive**: each image is compressed in the background using the Image Compressor's logic. Every card shows its size, and the panel shows the estimated PDF size live.
* **Put them in order**: drag cards to reorder, or sort by name (`IMG_2` before `IMG_10`) or by date taken. `Ctrl+←/→` moves pages, and right-click offers *Move to start / end*.
* **Fix pages**: rotate or remove pages (with **Undo**). Sideways phone photos are turned upright automatically.
* **Small files**: *Small / Balanced / High* quality, and **Keep PDF under 2 / 5 / 10 MB** for upload portals with size caps. Pages are shrunk further only if needed.
* **Black & white mode**: makes handwritten notes smaller and easier to read.
* **Page layout**: Letter or A4 (picked from your region) or *Fit image*, with auto/portrait/landscape orientation and margins.
* **One click**: **Create PDF**, then **Open file** from the notification.
* Supports JPG, PNG, WebP, BMP, TIFF, GIF and iPhone **HEIC** photos.

---

### PDF Toolkit

Merge PDFs (and photos), put pages in any order, rotate or remove pages, pull out just the pages you need, and shrink the result to fit an upload limit.

#### ✨ Key Features

* **Merge PDFs and images together**: drop several PDFs and photos at once. Every page shows up as a card, labelled with its file and page number, e.g. *worksheet.pdf · Page 3 of 12*.
* **Arrange pages**: drag to reorder, *Move to start / end*, *Reverse* or *Original order*, rotate, and remove (with **Undo**).
* **Extract pages**: select pages (or right-click → *Select all pages from this file*) and **Extract selected** into a new PDF.
* **No quality loss**: PDF pages are copied as they are, so text stays sharp and selectable. Photos are compressed like in Images to PDF.
* **Safe**: password-protected and damaged PDFs are skipped with a clear message. PDFs that only restrict editing open fine. You can save over one of the input files.
* **Fit a size limit**: choose *Keep PDF under* 1, 2, 5 or 10 MB, or a custom size, before saving. Only the photos and scans inside the PDF are recompressed, so text stays sharp and selectable. If a limit can't be reached (a mostly-text PDF), the smallest possible version is saved and the app says so.
* **Estimated output size** shown live, with a hint when the file is too big for typical upload sites.

---

### Fill PDF

Fill in templates, worksheets and application forms by typing right on the PDF. No more layouts falling apart when the file is opened in Docs or Word.

#### ✨ Key Features

* **Click anywhere and type**: what you type is saved as real, selectable text exactly where you put it. The original page isn't changed or re-rendered.
* **Snaps to blank lines**: click near a `Name: ________` line and the text sits neatly on it.
* **Paragraph boxes**: drag a box to write longer answers that wrap neatly inside it. Drag the box's edge to make it wider or narrower.
* **Sign it**: draw your signature with the mouse, touchpad or a pen, or upload a photo of it signed on paper (the paper is removed automatically). It's remembered on your computer, so the next PDF takes one click, and **Forget** removes it.
* **Check ✓, cross ✗ and today's date** for checkboxes and date fields.
* **Fix things easily**: drag to move, double-click to edit, resize signatures by their corner, change size and ink (black or blue), Delete to remove, arrow keys to nudge, and **Undo**.
* **Fillable PDFs**: existing form fields are highlighted. Type into them and press Tab to jump to the next one. Checkboxes toggle with a click.
* Works with rotated and cropped pages. Fonts are embedded, so the PDF looks the same on every device.

---

### Image Compressor

A powerful tool to optimize images for web and storage without complex software.

#### ✨ Key Features

* **Smart Compression (Target Size)**

  * Specify exactly how many **KB** you want the final image to be (e.g., `500 KB`).
  * The app intelligently adjusts image quality until it reaches the requested target size.

* **Interactive Drag & Drop**

  * Drag images directly onto the upload frame.
  * Visual feedback is provided when an image is dragged over the frame.

* **Live Preview**

  * Validates supported file types immediately.
  * Supports `.png`, `.jpg`, `.jpeg`, `.webp` and iPhone `.heic` / `.heif` photos (saved as JPG, so it doubles as a HEIC → JPG converter).
  * Displays the image while maintaining its original aspect ratio.

* **Secure Saving**

  * Uses the native system **Save As** dialog.
  * Allows you to choose the output location and filename.
  * Supports automatic conversion to `.jpg` for optimized compression.

---

### Image Cropper

A versatile image-editing tool for cropping, rotating, resizing, and previewing images before saving.

#### ✨ Key Features

* **Interactive Crop Canvas**

  * Drag directly on the image to select the desired crop area.
  * Adjust the crop region interactively for precise control.

* **Live Preview**

  * Preview the cropped result before saving.
  * Changes to the crop area are reflected in the preview.

* **Aspect Ratio Lock**

  * Choose from common aspect ratios such as:

    * `1:1` — Square
    * `16:9` — Widescreen
    * `4:3` — Standard
    * Custom aspect ratio
  * Freeform cropping is also supported.

* **Rotate & Zoom**

  * Rotate images in 90-degree increments.
  * Zoom in to make precise crop selections.

* **Drag & Drop**

  * Quickly load images by dragging them directly onto the crop canvas.

* **Flexible Saving**

  * Save the final image as:

    * `PNG`
    * `JPG`
    * `WebP`

---

## 🛠️ Tech Stack

* **Language:** Python 3.10+
* **GUI Framework:** [PySide6](https://pypi.org/project/PySide6/)
* **Image Processing:** [Pillow](https://python-pillow.org/) + [pillow-heif](https://pypi.org/project/pillow-heif/) for HEIC
* **PDF:** [pypdf](https://pypi.org/project/pypdf/) for merging/rewriting, Qt PDF for page thumbnails
* **UI:** Code-built PySide6 widgets themed with one token-driven QSS stylesheet (see [`DESIGN.md`](DESIGN.md))

---

## 📂 Project Structure

```text
AllinOne-Toolkit/
├── main.py                  # entry point
├── DESIGN.md                # UI design system — read before changing the UI
├── apps/                    # tool logic (no widgets)
│   ├── images_to_pdf/pdf_logic.py
│   ├── pdf_toolkit/         # toolkit_logic.py, shrink_logic.py (size limit)
│   ├── pdf_filler/filler_logic.py
│   ├── image_compressor/compressor_logic.py
│   └── image_cropper/cropper_logic.py
├── ui/
│   ├── shell.py             # main window, sidebar, top bar, TOOLS registry
│   ├── assets.py            # asset paths + tinted SVG icons
│   ├── theme/               # tokens.py, style.qss, apply_theme()
│   ├── components/          # shared widgets (drop zone, inspector, toast, …)
│   ├── pages/               # home.py, images_to_pdf.py, pdf_toolkit.py, pdf_filler.py, compressor.py, cropper.py
│   └── icons/               # line icons (SVG, currentColor)
├── icons&images/            # logo and tool illustrations
└── README.md
```

---

## 🚀 Getting Started

### 1. Prerequisites

Make sure you have **Python 3.10 or newer** installed.

The application requires:

* Python 3.10+
* PySide6
* Pillow
* pillow-heif (iPhone HEIC photos; optional, but recommended)
* pypdf (PDF Toolkit)

### 2. Clone the Repository

Clone the repository and navigate into the project directory:

```bash
git clone https://github.com/anupbasnet67/AllinOne-Toolkit.git
cd AllinOne-Toolkit
```

### 3. Install Dependencies

Install the required Python packages:

```bash
pip install PySide6 Pillow pillow-heif pypdf
```

### 4. Run the Application

Launch the toolkit using:

```bash
python main.py
```

The application will open with the available tools accessible from the main interface.

---

## 📖 How to Use

### Images to PDF

1. Open **Images to PDF** from the sidebar.
2. Drop all your images (or a folder) onto the drop area, or click **Browse files**.
3. Wait a moment while each image is compressed. The size appears on its card.
4. Arrange the pages: drag cards, use **Sort**, or select and press `Ctrl+←/→`. Rotate or remove with the toolbar buttons.
5. Optionally choose quality, **Keep PDF under**, **Black & white**, and the page size and margins.
6. Click **Create PDF**, pick where to save it, then click **Open file**.

### PDF Toolkit

1. Open **PDF Toolkit** from the sidebar.
2. Drop your PDFs (and any photos) onto the drop area, or click **Browse files**.
3. Arrange the pages: drag cards, use **Order**, or right-click a page for more options. Rotate or remove pages with the toolbar buttons.
4. Need a smaller file for an upload? Pick a size under **File size → Keep PDF under**.
5. To save everything, click **Create PDF**. To save only some pages, select them and click **Extract selected…**.
6. Click **Open file** in the notification to check the result.

### Fill PDF

1. Open **Fill PDF** from the sidebar and drop in your PDF (or click **Browse files**).
2. Click where you want to write and type. Click near a blank line and the text lines up on it. For a longer answer, drag a box and type: the text wraps inside it.
3. Use **Check ✓**, **Cross ✗** or **Date** under *Click to add* for boxes and dates.
4. To sign, choose **Sign** and click the signature line. The first time, draw your signature or upload a photo of it. Drag its corner to resize it.
5. Drag to move, double-click to edit, and use **A− / A+** and **Ink** to adjust. Press `Ctrl+Z` to undo.
6. If the PDF is fillable, click a highlighted field (or **Go to first field**) and press `Tab` to move through them.
7. Click **Save PDF**, then **Open file** to check it.

### Image Compressor

1. Navigate to the **Image Compressor** section.
2. Drag an image onto the upload area or click **Browse**.
3. Select a supported image format:

   * `.png`
   * `.jpg`
   * `.jpeg`
   * `.webp`
4. Enter the desired target file size in **KB**.

   * For example: `500`
5. Click **Compress Image**.
6. Choose the destination and filename using the **Save As** dialog.
7. The compressed image will be saved to the selected location.

### Image Cropper

1. Navigate to the **Image Cropper** section.
2. Drag an image onto the crop canvas or load one using the available file-selection option.
3. Drag across the image to create a crop selection.
4. Adjust the crop area as needed.
5. Select an aspect ratio if required:

   * Freeform
   * `1:1`
   * `16:9`
   * `4:3`
   * Custom
6. Use **Zoom** when more precise cropping is required.
7. Use the **Rotate** controls to rotate the image in 90-degree increments.
8. Check the **Live Preview** to see the resulting crop.
9. Choose the desired output format:

   * PNG
   * JPG
   * WebP
10. Save the final image.

---

## 🔮 Future Roadmap

The toolkit is designed to be expanded with additional productivity applications.

* [x] **Images to PDF**
* [x] **Image Compressor**
* [x] **Image Cropper**
* [x] **PDF Toolkit**: merge, reorder, rotate, remove and extract pages, and shrink to a size limit
* [x] **Fill PDF**: type on any PDF, paragraph boxes, signatures, snap to blank lines, fill form fields
* [ ] **Image converter & resizer**: batch, including HEIC → JPG
* [ ] **Document scanner**: straighten and clean up photos of paper
* [ ] **Word & character counter**, **QR code generator**

---

## 🤝 Contributing

Contributions and suggestions are welcome.

If you would like to contribute:

1. Fork the repository.
2. Create a new branch:

```bash
git checkout -b feature-name
```

3. Make your changes.
4. Commit your changes:

```bash
git add .
git commit -m "Add new feature"
```

5. Push your branch:

```bash
git push origin feature-name
```

6. Open a Pull Request.

---

## 📄 License

This project currently does not specify a license.

---

## 👨‍💻 Author

**Anup Basnet**

GitHub: [anupbasnet67](https://github.com/anupbasnet67)
