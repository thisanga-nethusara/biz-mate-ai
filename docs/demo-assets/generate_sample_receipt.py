"""Generate a crisp sample supplier receipt PNG for the Lanka Mart demo."""

from pathlib import Path
import struct
import zlib

# Minimal 5x7 uppercase/digit/symbol bitmap font for crisp thermal-receipt rendering
FONT: dict[str, list[str]] = {
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
}

LINES = [
    "CEYLON WHOLESALE SUPPLIERS",
    "NO 42 PETTAH MARKET COLOMBO",
    "----------------------------------",
    "TAX INVOICE / SUPPLIER RECEIPT",
    "BILL TO: LANKA MART",
    "DATE: 2026-12-04",
    "RECEIPT NO: CWS-2026-0148",
    "----------------------------------",
    "SAMBA RICE 25KG X2     LKR 6,800.00",
    "RED DHAL 10KG X1       LKR 3,200.00",
    "COCONUT OIL 5L X1      LKR 2,500.00",
    "----------------------------------",
    "SUBTOTAL               LKR 12,500.00",
    "TOTAL PAID             LKR 12,500.00",
    "----------------------------------",
    "THANK YOU FOR YOUR BUSINESS",
]


def render_receipt_png(output_path: Path) -> None:
    scale = 2
    margin_x = 24
    margin_y = 24
    char_w = 6 * scale
    line_h = 12 * scale
    max_chars = max(len(line) for line in LINES)
    width = margin_x * 2 + max_chars * char_w
    height = margin_y * 2 + len(LINES) * line_h

    # White grayscale buffer (255)
    pixels = bytearray([255] * (width * height))

    for row_idx, line in enumerate(LINES):
        base_y = margin_y + row_idx * line_h
        for col_idx, ch in enumerate(line.upper()):
            glyph = FONT.get(ch, FONT[" "])
            base_x = margin_x + col_idx * char_w
            for gy, row_bits in enumerate(glyph):
                for gx, bit in enumerate(row_bits):
                    if bit == "1":
                        for sy in range(scale):
                            for sx in range(scale):
                                px = base_x + gx * scale + sx
                                py = base_y + gy * scale + sy
                                if 0 <= px < width and 0 <= py < height:
                                    pixels[py * width + px] = 20

    raw_rows = bytearray()
    for y in range(height):
        raw_rows.append(0)  # filter type 0
        start = y * width
        raw_rows.extend(pixels[start : start + width])

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack("!I", len(data))
            + tag
            + data
            + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 0, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw_rows), level=9))
        + chunk(b"IEND", b"")
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(png_bytes)


if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "lanka-mart-supplier-receipt.png"
    render_receipt_png(target)
    print(f"Generated {target}")
