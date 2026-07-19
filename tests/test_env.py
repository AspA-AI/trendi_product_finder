import os
import tempfile
import unittest
from pathlib import Path

from trendi_product_finder.env import load_env_file


class EnvTests(unittest.TestCase):
    def test_load_env_file_sets_missing_vars(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            env_path.write_text("SERP_API_KEY=test-key\n# comment\nEMPTY=\n", encoding="utf-8")

            os.environ.pop("SERP_API_KEY", None)
            loaded = load_env_file(env_path)

            self.assertTrue(loaded)
            self.assertEqual(os.environ["SERP_API_KEY"], "test-key")


if __name__ == "__main__":
    unittest.main()

