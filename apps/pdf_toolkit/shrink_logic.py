"""Shrink a PDF to a size limit by recompressing the photos and scans inside it.

Text, fonts, vector drawings and links are left alone, so text stays sharp and selectable.
Only 8-bit RGB/gray images that JPEG suits are touched. Black-and-white scans (CCITT/JBIG2),
JPEG 2000, CMYK, indexed and color-keyed images are kept as they are, because recompressing
them would make them bigger or change their colors.

Each image gets a share of the byte budget by pixel area and is encoded with the Image
Compressor's quality search, downscaled if even the lowest quality is too big.
"""

import io
from dataclasses import dataclass

from PIL import Image
from pypdf.generic import ArrayObject, NameObject, NumberObject, StreamObject

from apps.image_compressor.compressor_logic import ImageProcessor

MIN_IMAGE_BYTES = 8 * 1024  # smaller images aren't worth touching
MAX_LONG_SIDE = 2400  # ~ 240 DPI on a full letter page: plenty for reading and printing
MIN_LONG_SIDE = 700
MAX_QUALITY = 80
MIN_TARGET = 3000
SKIP_FILTERS = {"/JPXDecode", "/CCITTFaxDecode", "/JBIG2Decode"}
ATTEMPTS = (1.0, 0.85, 0.7)  # budget factors, tried until the file fits


def _filters(stream):
    value = stream.get("/Filter")
    if value is None:
        return []
    value = value.get_object()
    return [str(f) for f in value] if isinstance(value, ArrayObject) else [str(value)]


def _mode(stream):
    """PIL mode for the image's color space, or None if it isn't plain RGB/gray."""
    space = stream.get("/ColorSpace")
    if space is None:
        return None
    space = space.get_object()
    if isinstance(space, ArrayObject):
        if len(space) == 2 and str(space[0]) == "/ICCBased":
            channels = space[1].get_object().get("/N")
            return {1: "L", 3: "RGB"}.get(int(channels) if channels is not None else 0)
        return None
    return {"/DeviceRGB": "RGB", "/DeviceGray": "L", "/CalRGB": "RGB", "/CalGray": "L"}.get(str(space))


def is_candidate(stream):
    """Whether an image XObject can be recompressed as JPEG without changing how it looks."""
    if stream.get("/ImageMask") or "/Decode" in stream or isinstance(stream.get("/Mask"), ArrayObject):
        return False
    filters = _filters(stream)
    if SKIP_FILTERS.intersection(filters):
        return False
    if "/DCTDecode" in filters:
        return _mode(stream) is not None  # excludes CMYK JPEGs, whose colors are often stored inverted
    return int(stream.get("/BitsPerComponent", 0)) == 8 and _mode(stream) is not None


def iter_images(page):
    """(object id, image stream) for every image XObject on a page, including inside forms."""
    seen_forms = set()

    def walk(owner):
        resources = owner.get("/Resources")
        resources = resources.get_object() if resources is not None else None
        if not resources or "/XObject" not in resources:
            return
        xobjects = resources["/XObject"].get_object()
        for name in xobjects:
            reference = xobjects.raw_get(name)
            stream = xobjects[name]
            if not isinstance(stream, StreamObject):
                continue
            key = getattr(reference, "idnum", None) or id(stream)
            if stream.get("/Subtype") == "/Image":
                yield key, stream
            elif stream.get("/Subtype") == "/Form" and key not in seen_forms:
                seen_forms.add(key)
                yield from walk(stream)

    yield from walk(page)


def image_bytes(reader):
    """Bytes taken by the images this module could shrink (for the UI's size estimate)."""
    total, seen = 0, set()
    for page in reader.pages:
        for key, stream in iter_images(page):
            if key in seen:
                continue
            seen.add(key)
            try:
                if is_candidate(stream):
                    total += int(stream.get("/Length", 0) or len(stream._data))
            except Exception:
                pass
    return total


@dataclass
class _Image:
    stream: StreamObject
    original: dict  # dictionary entries to restore before each attempt
    data: bytes  # original encoded stream bytes
    width: int
    height: int

    @property
    def size(self):
        return len(self.data)

    def restore(self):
        for key in list(self.stream.keys()):
            del self.stream[key]
        self.stream.update(self.original)
        self._set(self.data)

    def _set(self, data):
        StreamObject.set_data(self.stream, data)  # base method: store the bytes as they are
        if hasattr(self.stream, "decoded_self"):
            self.stream.decoded_self = None

    def decode(self):
        self.restore()
        raw = self.stream.get_data()
        if hasattr(self.stream, "decoded_self"):
            self.stream.decoded_self = None  # don't keep a decoded copy of every image in memory
        filters = _filters(self.stream)
        if filters and filters[-1] == "/DCTDecode":
            img = Image.open(io.BytesIO(raw))
            img.load()
        else:
            img = Image.frombytes(_mode(self.stream), (self.width, self.height), raw)
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")  # e.g. RGBA: the PDF's own /SMask still gives transparency
        return img

    def replace(self, data, img):
        for key in ("/Filter", "/DecodeParms", "/ColorSpace", "/BitsPerComponent", "/Width", "/Height",
                    "/Length"):
            if key in self.stream:
                del self.stream[key]
        self.stream[NameObject("/Filter")] = NameObject("/DCTDecode")
        self.stream[NameObject("/ColorSpace")] = NameObject("/DeviceGray" if img.mode == "L" else "/DeviceRGB")
        self.stream[NameObject("/BitsPerComponent")] = NumberObject(8)
        self.stream[NameObject("/Width")] = NumberObject(img.width)
        self.stream[NameObject("/Height")] = NumberObject(img.height)
        self._set(data)


def collect(writer):
    images, seen = [], set()
    for page in writer.pages:
        for key, stream in iter_images(page):
            if key in seen:
                continue
            seen.add(key)
            try:
                if not is_candidate(stream) or len(stream._data) < MIN_IMAGE_BYTES:
                    continue
                images.append(_Image(stream, dict(stream), bytes(stream._data),
                                     int(stream["/Width"]), int(stream["/Height"])))
            except Exception:
                continue
    return images


def _capped_area(image):
    scale = min(1.0, MAX_LONG_SIDE / max(image.width, image.height, 1))
    return max(1.0, image.width * scale * image.height * scale)


def allocate(images, budget):
    """Byte target per image: shares by area; images already under their share keep their size."""
    targets, pool = {}, list(images)
    while pool:
        total_area = sum(_capped_area(i) for i in pool)
        small = [i for i in pool if i.size <= budget * _capped_area(i) / total_area]
        if not small:
            for image in pool:
                targets[id(image)] = max(MIN_TARGET, int(budget * _capped_area(image) / total_area))
            break
        for image in small:
            targets[id(image)] = image.size
            budget -= image.size
            pool.remove(image)
    return targets


def _encode(img, target):
    side = min(MAX_LONG_SIDE, max(img.size))
    while True:
        scaled = img
        if max(img.size) > side:
            scale = side / max(img.size)
            scaled = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))),
                                Image.LANCZOS)
        data, _, reached = ImageProcessor.compress_to_bytes(scaled, target, MAX_QUALITY)
        if reached or side <= MIN_LONG_SIDE:
            return data, scaled
        side = max(MIN_LONG_SIDE, int(side * 0.8))


def shrink(writer, write, max_bytes, progress=None):
    """Recompress images in `writer` until write() returns at most max_bytes.

    `write()` serializes the writer and returns the bytes. Returns (data, reached); when the
    limit can't be reached, data is the smallest version found.
    """
    data = write()
    images = collect(writer)
    if len(data) <= max_bytes or not images:
        return data, len(data) <= max_bytes

    fixed = len(data) - sum(i.size for i in images)  # text, fonts, drawings, small images
    best = data
    for attempt, factor in enumerate(ATTEMPTS):
        budget = max(MIN_TARGET * len(images), (max_bytes - fixed) * 0.97 * factor)
        targets = allocate(images, budget)
        for number, image in enumerate(images, start=1):
            target = targets[id(image)]
            if image.size <= target:
                image.restore()
            else:
                try:
                    encoded, img = _encode(image.decode(), target)
                except Exception:
                    image.restore()  # an image we can't decode stays as it was
                else:
                    if len(encoded) < image.size:
                        image.replace(encoded, img)
            if progress:
                progress(number + attempt * len(images), len(images) * len(ATTEMPTS))
        data = write()
        if len(data) < len(best):
            best = data
        if len(data) <= max_bytes:
            return data, True
        if budget <= MIN_TARGET * len(images):
            break  # already at the floor: more attempts can't help
    return best, False
