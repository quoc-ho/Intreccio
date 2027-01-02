"""Check version propagation without a checkout, a tag lookup or a live clock."""
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import build_version as versions


class BuildVersions(unittest.TestCase):
    def test_fallback_utc(self):
        with patch.object(versions, "datetime") as clock:
            clock.now.return_value = datetime(2027, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
            self.assertEqual(versions.resolve(), "2027-01-02T03:04:05Z")
            self.assertEqual(versions.resolve("v2.0"), "v2.0")
            clock.now.assert_called_once_with(timezone.utc)

    def test_release_identity(self):
        self.assertEqual(versions.REFERENCE, "unreleased")
        self.assertEqual(versions.revision(versions.REFERENCE), (0, 0))
        self.assertEqual(versions.fields("2.0", "Intreccio-Regular"),
                         ("Version 2.0", "2.0;INCH;Intreccio-Regular", "2.0", 2.0))
        stream = BytesIO(b"wOF2" + bytes(44))
        versions.web_header(stream, "2.0")
        self.assertEqual(stream.getvalue()[24:28], bytes.fromhex("0002 0000"))

    def test_font_identity(self):
        for value, numeric in [
            ("0123456789abcdef" * 2 + "12345678", "0.000"),
            ("2027-01-02T03:04:05Z", "0.000"),
            ("v2.0", "2.000"),
            ("2.0.2", "2.002"),
            ("2.0.3", "2.003"),
            ("v2.3.4-rc.1+test", "2.304"),
            ("releases/v2.1", "0.000"),
        ]:
            with self.subTest(value=value):
                label, unique, cff, number = versions.fields(value, "Intreccio-Regular")
                self.assertEqual(label, f"Version {numeric}; {value}")
                self.assertEqual(unique, value + ";INCH;Intreccio-Regular")
                self.assertEqual(cff, value)
                self.assertEqual(number, float(numeric))
        stream = BytesIO(b"wOF2" + bytes(44))
        versions.web_header(stream, "2.0.3")
        self.assertEqual(stream.getvalue()[24:28], bytes.fromhex("0002 0003"))
        versions.web_header(stream, "v2.3.4")
        self.assertEqual(stream.getvalue()[24:28], bytes.fromhex("0002 0130"))

    def test_literals(self):
        for value in ("", "  ", "trailing ", "row\nnext", "start\0end"):
            with self.assertRaises(ValueError):
                versions.resolve(value)
        for value in ("v2.1", "dev+22", "docs/build_1%#&$()", "đợt-2"):
            self.assertEqual(versions.resolve(value), value)
            tex = versions.tex_declaration(value)
            if "_" in value or not value.isascii():
                self.assertNotIn(value, tex)
            self.assertIn(value, versions.fields(value, "Face")[0])


if __name__ == "__main__":
    unittest.main()
