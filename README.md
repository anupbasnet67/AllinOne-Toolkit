# All-in-One Toolkit 🛠️

A modular desktop application built with **Python** and **PySide6**. This toolkit is designed as a central hub for various productivity apps, featuring **Images to PDF**, a smart **Image Compressor** and an intuitive **Image Cropper**.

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
* **UI:** Code-built PySide6 widgets themed with one token-driven QSS stylesheet (see [`DESIGN.md`](DESIGN.md))

---

## 📂 Project Structure

```text
AllinOne-Toolkit/
├── main.py                  # entry point
├── DESIGN.md                # UI design system — read before changing the UI
├── apps/                    # tool logic (no widgets)
│   ├── images_to_pdf/pdf_logic.py
│   ├── image_compressor/compressor_logic.py
│   └── image_cropper/cropper_logic.py
├── ui/
│   ├── shell.py             # main window, sidebar, top bar, TOOLS registry
│   ├── assets.py            # asset paths + tinted SVG icons
│   ├── theme/               # tokens.py, style.qss, apply_theme()
│   ├── components/          # shared widgets (drop zone, inspector, toast, …)
│   ├── pages/               # home.py, images_to_pdf.py, compressor.py, cropper.py
│   └── icons/               # line icons (SVG, currentColor)
├── icons&images/            # logo and tool illustrations
└── README.md
```

------------------------ | ---------------------------------------------------------- |
| `main.py`                | Application entry point                                    |
| `app_main.py`            | Main application controller, UI events, and navigation     |
| `ui_all_in_one.py`       | Compiled Qt Designer UI file                               |
| `resources_rc.py`        | Compiled Qt resource file containing application resources |
| `apps/image_compressor/` | Image Compressor application module                        |
| `compressor_logic.py`    | Backend logic for image compression                        |
| `apps/image_cropper/`    | Image Cropper application module                           |
| `cropper_logic.py`       | Backend logic for image cropping and image manipulation    |
| `README.md`              | Project documentation                                      |

---

## 🚀 Getting Started

### 1. Prerequisites

Make sure you have **Python 3.10 or newer** installed.

The application requires:

* Python 3.10+
* PySide6
* Pillow
* pillow-heif (iPhone HEIC photos; optional, but recommended)

### 2. Clone the Repository

Clone the repository and navigate into the project directory:

```bash
git clone https://github.com/anupbasnet67/AllinOne-Toolkit.git
cd AllinOne-Toolkit
```

### 3. Install Dependencies

Install the required Python packages:

```bash
pip install PySide6 Pillow pillow-heif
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
* [ ] **PDF toolkit**: merge, split, reorder and rotate pages
* [ ] **Image converter & resizer**: batch, including HEIC → JPG
* [ ] **Document scanner**: straighten and clean up photos of paper
* [ ] **PDF compressor**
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
