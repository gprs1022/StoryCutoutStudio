"""Pure-Python transparent RGBA PNG generator & validator for separated body parts."""
import struct
import zlib
from pathlib import Path


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def _hex_to_rgba(color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    c = color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha


def write_rgba_png_capsule(
    out_path: Path,
    width: int,
    height: int,
    fill_hex: str,
    outline_hex: str = "#1F1624",
    shape: str = "capsule",
) -> Path:
    """Render a crisp anti-aliased RGBA PNG cutout part with transparent background (zero external deps)."""
    fill = _hex_to_rgba(fill_hex, 255)
    stroke = _hex_to_rgba(outline_hex, 255)
    cx, cy = width / 2.0, height / 2.0
    rx, ry = max(4.0, width * 0.34), max(4.0, height * 0.40)

    raw_rows = bytearray()
    for y in range(height):
        raw_rows.append(0)  # filter type 0
        for x in range(width):
            if shape == "oval":
                dist = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                inside = dist <= 1.0
                edge = 0.80 <= dist <= 1.0
            else:
                pad_x = width * 0.22
                pad_y = height * 0.12
                dx = max(0.0, abs(x - cx) - max(1.0, (width - 2 * pad_x) / 2.0 - 8.0))
                dy = max(0.0, abs(y - cy) - max(1.0, (height - 2 * pad_y) / 2.0 - 8.0))
                r = min(rx, 14.0)
                d2 = dx * dx + dy * dy
                inside = d2 <= r * r
                edge = (r - 2.5) ** 2 <= d2 <= r * r
            if inside:
                px = stroke if edge else fill
                raw_rows.extend(px)
            else:
                raw_rows.extend((0, 0, 0, 0))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=6)
    png_bytes = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(png_bytes)
    return out_path


def validate_png_rgba(png_path: Path) -> tuple[bool, dict]:
    """Verify file is a valid 8-bit RGBA PNG with transparent background and non-empty opaque pixels."""
    if not png_path.is_file():
        return False, {"error": f"Missing PNG: {png_path}"}
    data = png_path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return False, {"error": f"Invalid PNG signature: {png_path.name}"}

    pos = 8
    width = height = bit_depth = color_type = 0
    idat_chunks = []
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        payload = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type = struct.unpack(">IIBB", payload[:10])
        elif ctype == b"IDAT":
            idat_chunks.append(payload)
        elif ctype == b"IEND":
            break

    if color_type != 6 or bit_depth != 8:
        return False, {"error": f"Expected 8-bit RGBA PNG (color_type=6), got color_type={color_type}, depth={bit_depth}"}

    raw = zlib.decompress(b"".join(idat_chunks))
    stride = 1 + width * 4
    opaque_count = 0
    transparent_count = 0
    min_x, min_y, max_x, max_y = width, height, -1, -1
    for y in range(height):
        row = raw[y * stride + 1 : (y + 1) * stride]
        for x in range(width):
            alpha = row[x * 4 + 3]
            if alpha > 0:
                opaque_count += 1
                min_x = min(min_x, x)
                min_y = min(min_y, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)
            else:
                transparent_count += 1

    ok = opaque_count > 0 and transparent_count > 0
    return ok, {
        "width": width,
        "height": height,
        "opaquePixels": opaque_count,
        "transparentPixels": transparent_count,
        "bbox": [min_x, min_y, max_x, max_y] if opaque_count else None,
    }
