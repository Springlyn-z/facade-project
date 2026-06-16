"""Generate placeholder tabBar icons for the WeChat Mini Program (solid color simple shapes)."""
import struct, zlib, os

def _chunk(chunk_type, data):
    c = chunk_type + data
    crc = struct.pack('>I', zlib.crc32(c) & 0xFFFFFFFF)
    return struct.pack('>I', len(data)) + c + crc

def create_png(w, h, pixels):
    """pixels: list of (R,G,B) rows, each row has w entries."""
    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = _chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
    raw = b''
    for row in pixels:
        raw += b'\x00'  # filter none
        for r, g, b in row:
            raw += bytes([r, g, b])
    idat = _chunk(b'IDAT', zlib.compress(raw))
    iend = _chunk(b'IEND', b'')
    return sig + ihdr + idat + iend

def make_icon(w, h, fg_color, bg_color):
    """Create simple icon: fg circle on bg rectangle."""
    cx, cy = w // 2, h // 2
    r = min(cx, cy) - 2
    pixels = []
    for y in range(h):
        row = []
        for x in range(w):
            dx, dy = x - cx, y - cy
            if dx * dx + dy * dy <= r * r:
                row.append(fg_color)
            else:
                row.append(bg_color)
        pixels.append(row)
    return create_png(w, h, pixels)

def make_person_icon(w, h, fg_color, bg_color):
    """Simple person silhouette on bg."""
    cx, cy = w // 2, h // 2
    head_r = min(cx, cy) // 3
    body_top = cy + head_r + 1
    body_bottom = h - 1
    body_w = w // 3
    pixels = []
    for y in range(h):
        row = []
        for x in range(w):
            dx, dy = x - cx, y - head_r - 1
            # head
            in_head = dx * dx + dy * dy <= head_r * head_r
            # body (trapezoid)
            in_body = y >= body_top and y <= body_bottom and abs(x - cx) <= body_w
            if in_head or in_body:
                row.append(fg_color)
            else:
                row.append(bg_color)
        pixels.append(row)
    return create_png(w, h, pixels)

OUT = r'e:\python-practice\facade\facade_fast\miniprogram\images'

# Colors
BLUE = (74, 144, 217)
DARK_BLUE = (52, 112, 190)
GRAY = (200, 200, 200)
WHITE = (255, 255, 255)
LIGHT_BLUE = (220, 235, 255)

icons = {
    'home.png': make_icon(48, 48, BLUE, WHITE),
    'home-active.png': make_icon(48, 48, DARK_BLUE, LIGHT_BLUE),
    'profile.png': make_person_icon(48, 48, BLUE, WHITE),
    'profile-active.png': make_person_icon(48, 48, DARK_BLUE, LIGHT_BLUE),
}

for name, data in icons.items():
    path = os.path.join(OUT, name)
    with open(path, 'wb') as f:
        f.write(data)
    print(f'OK {name}  ({len(data)} bytes)')

print('Done -- 4 icons generated.')
