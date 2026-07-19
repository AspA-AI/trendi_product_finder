import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from trendi_product_finder.cli import main


class CliOutputDirTests(unittest.TestCase):
    def test_output_dir_writes_per_provider_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("sys.argv", ["prog", "minimalist wallet", "--output-dir", tmpdir]):
                exit_code = main()

            self.assertEqual(exit_code, 0)
            manifest = json.loads(Path(tmpdir, "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["keywords"], ["minimalist wallet"])
            self.assertEqual(manifest["country"], "AT")
            self.assertTrue(Path(tmpdir, "demo-AT-minimalist-wallet.json").exists())
            self.assertEqual(manifest["files"][0]["provider"], "demo")


if __name__ == "__main__":
    unittest.main()
