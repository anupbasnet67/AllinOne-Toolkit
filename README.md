# All-in-One Toolkit 🛠️

A modular desktop application built with **Python** and **PySide6**. This toolkit is designed as a central hub for various productivity apps, starting with a smart Image Compressor.

## 🖼️ Current App: Image Compressor

A powerful, user-friendly tool to optimize images for web and storage without complex software.

### ✨ Key Features

* **Smart Compression (Target Size):** * Specify exactly how many **KB** you want the final image to be (e.g., "500 KB").
    * The app uses an intelligent loop to adjust quality until it meets your target size.
* **Interactive Drag & Drop:** * Seamlessly drag images onto the upload frame.
    * Visual feedback: The frame highlights with a **dashed blue border** when a file is hovered.
* **Live Preview:** * Validates file types immediately (`.png`, `.jpg`, `.jpeg`, `.webp`).
    * Displays the image in its **original aspect ratio** (no stretching or distortion).
* **Secure Saving:** * Uses the native system "Save As" dialog.
    * You control exactly where the file goes and what it is named.
    * Automatic format conversion to `.jpg` for optimal compression.

## 🛠️ Tech Stack

* **Language:** Python 3.10+
* **GUI Framework:** [PySide6](https://pypi.org/project/PySide6/) (Qt for Python)
* **Image Processing:** [Pillow](https://python-pillow.org/) (PIL)
* **UI Design:** Qt Designer & QSS (Qt Style Sheets)

## 📂 Project Structure

```text
AllinOne-Toolkit/
├── main.py                     # Application Entry Point
├── app_main.py                 # Main Logic Controller (UI, Events, Navigation)
├── ui_all_in_one.py            # Compiled Qt Designer UI file
├── resources_rc.py             # Compiled Resource file (Icons/Images)
├── apps/
│   └── image_compressor/
│       └── compressor_logic.py # Back-end logic for Image Pillow operations
└── README.md                   # Project Documentation

```

## 🚀 Getting Started

### 1. Prerequisites

Ensure you have Python installed. You will need the `PySide6` and `Pillow` libraries.

### 2. Installation

Clone the repository and install dependencies:

Bash

```
git clone [https://github.com/anupbasnet67/AllinOne-Toolkit.git](https://github.com/anupbasnet67/AllinOne-Toolkit.git)
cd AllinOne-Toolkit

# Install the required libraries
pip install PySide6 Pillow

```

### 3. Usage

Run the main script to launch the toolkit:

Bash

```
python main.py

```

1.  Navigate to the **Image Compressor** tab.
    
2.  Drag an image into the box OR click **Browse**.
    
3.  Enter your desired file size in the **Target Size (KB)** box (Default: 500).
    
4.  Click **Compress Image** and choose where to save it.
    

## 🔮 Future Roadmap

-   [ ] **App 2:** (Planned)
    
-   [ ] **App 3:** (Planned)
    
-   [ ] **And Many More**
    

----------

**Author:** Anup Basnet