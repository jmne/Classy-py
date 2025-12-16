import io
import os.path
import random
from datetime import datetime

from PIL import Image, ImageOps, ImageEnhance, ImageDraw, ImageFilter, \
    ImageChops, ImageFont


def apply_retro_style(image_bytes: bytes) -> bytes:
    """
    Applies a 'Huji Cam' style (1990s disposable camera) to the input image.
    Characteristics:
    - High contrast and saturation (Rich colors).
    - Chromatic Aberration (3D/Color fringe effect).
    - Random Light Leaks (Red/Orange edge burns).
    - Vignette (Subtle dark corners).
    """
    # Open the image from bytes
    with Image.open(io.BytesIO(image_bytes)) as img:
        # Correct orientation based on EXIF data
        img = ImageOps.exif_transpose(img)

        # Preserve EXIF to try and get the date
        exif_data = img.getexif()
        shot_date = datetime.now()

        if exif_data:
            # Look for DateTimeOriginal (Tag 36867) or DateTime (Tag 306)
            date_str = exif_data.get(36867) or exif_data.get(306)
            if date_str:
                try:
                    shot_date = datetime.strptime(date_str, "%Y:%m:%d %H:%M:%S")
                except ValueError:
                    print("Failed to parse EXIF date:", date_str)
                    pass

        # Ensure image is in RGB mode
        if img.mode != 'RGB':
            img = img.convert('RGB')

        width, height = img.size

        # 1. Chromatic Aberration (Color Fringing)
        # Shift Red and Blue channels slightly
        r, g, b = img.split()
        # Offset amount (scale with image size, but keep it subtle)
        offset = int(max(width, height) * 0.0029)  # e.g., 4px for 1000px img
        if offset < 1: offset = 1

        # Shift Red left, Blue right
        r = ImageChops.offset(r, -offset, 0)
        b = ImageChops.offset(b, offset, 0)

        # Crop the edges slightly to remove the wrap-around artifact from offset
        # or just merge. Huji often has blurry edges, so let's merge and crop later if needed.
        # Merging directly
        img = Image.merge("RGB", (r, g, b))

        # 2. Color Grading (Huji = Punchy)
        # Boost Contrast
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(1.144)

        # Boost Saturation
        enhancer = ImageEnhance.Color(img)
        img = enhancer.enhance(1.216)

        # Slight Blue/Purple tint in shadows often happens, 
        # but pure saturation/contrast gets us 90% there.

        # 3. Light Leaks (The defining feature)
        # Create a layer for leaks
        leak_layer = Image.new('RGB', (width, height), (0, 0, 0))
        draw_leak = ImageDraw.Draw(leak_layer)

        # Randomly choose a leak style (Side burn vs Corner flare)
        # Huji leaks are usually intense red/orange/purple
        colors = [(255, 69, 0), (255, 140, 0), (186, 85, 211), (255, 0, 0)]

        # Draw 1-3 random blobs
        num_leaks = random.randint(1, 2)
        for _ in range(num_leaks):
            color = random.choice(colors)
            # Random position: usually edges
            is_vertical = random.choice([True, False])

            if is_vertical:
                # Vertical strip on left or right
                x = random.choice([-width * 0.1, width * 0.9])
                y = random.randint(0, height)
                w_leak = random.randint(int(width * 0.1), int(width * 0.4))
                h_leak = random.randint(int(height * 0.3), int(height * 0.8))
            else:
                # Corner blob
                x = random.choice([0, width])
                y = random.choice([0, height])
                w_leak = random.randint(int(width * 0.3), int(width * 0.6))
                h_leak = w_leak

            # Draw an ellipse/polygon
            draw_leak.ellipse((x, y, x + w_leak, y + h_leak), fill=color)

        # Heavily blur the leaks
        leak_layer = leak_layer.filter(
            ImageFilter.GaussianBlur(min(width, height) * 0.108))

        # Composite leaks using Screen mode (add light)
        img = ImageChops.screen(img, leak_layer)

        # 4. Vignette (Subtle)
        # Huji has a distinct vignette
        vignette_layer = Image.new('L', (width, height), 0)
        draw_vig = ImageDraw.Draw(vignette_layer)
        # Oval that fills most of the screen
        # draw_vig.ellipse(
        #     (int(-width * 0.1), int(-height * 0.1), int(width * 1.1), int(height * 1.1)),
        #     fill=255)
        # Blur
        vignette_layer = vignette_layer.filter(
            ImageFilter.GaussianBlur(min(width, height) * 0.072))
        # Invert to make corners black
        vignette_layer = ImageOps.invert(vignette_layer)
        # Apply darker vignette
        # Convert to RGB to multiply
        vignette_rgb = Image.merge('RGB',
                                   (vignette_layer, vignette_layer, vignette_layer))
        # Blend it in (Multiply)
        img = ImageChops.multiply(img, vignette_rgb)

        # Add timestamp text (optional, but iconic)
        draw = ImageDraw.Draw(img)
        # Huji-style date: 'YY MM DD
        timestamp_str = shot_date.strftime("%I:%M%p '%y")

        # Scale font size with image height (5% of height)
        font_size = int(height * 0.03)

        try:
            fontpath = os.path.join(os.path.dirname(__file__), "resources",
                                    "Minisystem.otf")
            font = ImageFont.truetype(fontpath, font_size)
        except:
            try:
                print("Falling back to DejaVuSans-Bold.ttf font.")
                # Common path on many linux systems
                font = ImageFont.truetype(
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
            except:
                # Fallback to default, try to set size if supported
                print("Falling back to default font.")
                try:
                    font = ImageFont.load_default(size=font_size)
                except:
                    print("Default font does not support size parameter.")
                    font = ImageFont.load_default()

        # Huji Date Color: Bright Red/Orange
        text_color = (255, 80, 20)

        # Position: Bottom Right, with some padding
        bbox = draw.textbbox((0, 0), timestamp_str, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]

        x_pos = width - text_w - (width * 0.05)
        y_pos = height - text_h - (height * 0.03)

        # Draw the timestamp
        draw.text((x_pos, y_pos), timestamp_str, font=font, fill=text_color)

        # Save processed image to bytes
        output_buffer = io.BytesIO()
        img.save(output_buffer, format="JPEG", quality=90)
        return output_buffer.getvalue()
