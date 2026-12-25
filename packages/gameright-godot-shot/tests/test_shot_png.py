from shotkit import *  # noqa: F401,F403
import struct
import unittest
import zlib
from pathlib import Path
from gameright.godot_shot import pngimg
from shotkit import chunk, filtered_png, two_tone


class PngCodecTests(unittest.TestCase):
    def test_round_trip_rgba(self):
        img = two_tone(7, 5)
        back = pngimg.decode(pngimg.encode(img))
        self.assertEqual(back.size, (7, 5))
        self.assertEqual(back.pixels, img.pixels)

    def test_each_filter_decodes(self):
        img = two_tone(9, 6)
        for ftype in (0, 1, 2, 3, 4):
            back = pngimg.decode(filtered_png(9, 6, img.pixels, ftype))
            self.assertEqual(back.pixels, img.pixels, f"filter {ftype}")

    def test_gray_rgb_palette_and_alpha_expand(self):
        def make(ctype, rows, depth=8, extra=b""):
            ihdr = struct.pack(">IIBBBBB", 2, 1, depth, ctype, 0, 0, 0)

            return (
                pngimg.SIGNATURE
                + chunk(b"IHDR", ihdr)
                + extra
                + chunk(b"IDAT", zlib.compress(rows))
                + chunk(b"IEND", b"")
            )

        gray = pngimg.decode(make(0, b"\x00\x10\x80"))
        self.assertEqual(gray.pixel(1, 0), (128, 128, 128, 255))
        rgb = pngimg.decode(make(2, b"\x00\x01\x02\x03\x04\x05\x06"))
        self.assertEqual(rgb.pixel(0, 0), (1, 2, 3, 255))
        ga = pngimg.decode(make(4, b"\x00\x40\xff\x80\x00"))
        self.assertEqual(ga.pixel(0, 0), (64, 64, 64, 255))
        self.assertEqual(ga.pixel(1, 0), (128, 128, 128, 0))

        pal = pngimg.decode(
            make(3, b"\x00\x00\x01", extra=chunk(b"PLTE", bytes((255, 0, 0, 0, 255, 0))))
        )
        self.assertEqual(pal.pixel(0, 0), (255, 0, 0, 255))
        self.assertEqual(pal.pixel(1, 0), (0, 255, 0, 255))

    def test_16bit_keeps_high_byte(self):
        ihdr = struct.pack(">IIBBBBB", 1, 1, 16, 2, 0, 0, 0)

        data = (
            pngimg.SIGNATURE
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(b"\x00" + bytes((0x12, 0xFF, 0x80, 0x00, 0x00, 0x99))))
            + chunk(b"IEND", b"")
        )
        self.assertEqual(pngimg.decode(data).pixel(0, 0), (0x12, 0x80, 0x00, 255))

    def test_bad_bytes_raise_plain_error(self):
        with self.assertRaises(pngimg.PngError):
            pngimg.decode(b"not a png at all")
        with self.assertRaises(pngimg.PngError):
            pngimg.png_size(Path("/nonexistent/x.png"))
