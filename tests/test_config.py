import importlib.util
import tempfile
import unittest
from pathlib import Path

HAS_PYDANTIC_SETTINGS = importlib.util.find_spec("pydantic_settings") is not None


@unittest.skipUnless(HAS_PYDANTIC_SETTINGS, "pydantic-settings not installed in current env")
class ConfigTests(unittest.TestCase):
    def test_load_toml_settings(self):
        from careeros_tools.config import load_settings

        with tempfile.TemporaryDirectory() as work:
            config_file = Path(work) / "config.toml"
            config_file.write_text(
                'llm_wiki_dir = "~/my-llm-wiki"\n'
                '[gmail]\n'
                'credentials_path = "/tmp/creds.json"\n'
                '[jd_intake]\n'
                'language = "deu"\n',
                encoding="utf-8",
            )
            settings = load_settings(config_file)
            self.assertEqual(settings.llm_wiki_dir, Path.home() / "my-llm-wiki")
            self.assertEqual(settings.gmail.credentials_path, Path("/tmp/creds.json"))
            self.assertEqual(settings.jd_intake.language, "deu")
