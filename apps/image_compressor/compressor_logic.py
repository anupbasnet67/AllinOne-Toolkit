import os
from PIL import Image

class ImageProcessor:
    def __init__(self):
        self.supported_formats = (".png", ".jpg", ".jpeg", ".webp")

    def is_valid(self, file_path):
        return file_path.lower().endswith(self.supported_formats)

    def compress_to_size(self, input_path, output_path, target_kb):
        """Attempts to reach target_kb by lowering quality in a loop."""
        try:
            target_bytes = target_kb * 1024
            quality = 95  # Start high
            
            with Image.open(input_path) as img:
                # Always convert to RGB for JPEG compression logic
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")
                
                # Iterative compression loop
                while quality > 5:
                    # Save to a temporary buffer or the output path to check size
                    img.save(output_path, "JPEG", optimize=True, quality=quality)
                    
                    current_size = os.path.getsize(output_path)
                    
                    if current_size <= target_bytes:
                        return True, current_size // 1024 # Success!
                    
                    quality -= 5  # Drop quality and try again
                
                return True, os.path.getsize(output_path) // 1024
        except Exception as e:
            print(f"Error: {e}")
            return False, 0