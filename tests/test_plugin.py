"""Basic checks for the plugin header and module import.

Run from the repository root with:  python3 -m unittest discover -s tests
"""
import os
import re
import sys
import types
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(ROOT, "plugin.py")


def load_plugin():
    """Import plugin.py with a minimal stand-in for the Domoticz module."""
    fake = types.ModuleType("Domoticz")
    for name in ("Log", "Error", "Status", "Debug", "Debugging", "Heartbeat"):
        setattr(fake, name, lambda *a, **k: None)
    sys.modules["Domoticz"] = fake
    sys.dont_write_bytecode = True
    sys.path.insert(0, ROOT)
    try:
        import importlib
        if "plugin" in sys.modules:
            return importlib.reload(sys.modules["plugin"])
        return importlib.import_module("plugin")
    finally:
        sys.path.remove(ROOT)


class HeaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PLUGIN, encoding="utf-8") as f:
            source = f.read()
        header = source.split('"""', 2)[1]
        cls.root = ET.fromstring(header.strip())
        cls.header = header

    def test_plugin_key_unchanged(self):
        # Existing hardware is linked to this key; changing it breaks installations.
        self.assertEqual(self.root.get("key"), "PostNL")

    def test_neutral_name(self):
        self.assertEqual(self.root.get("name"), "Package Tracking")

    def test_author_is_github_login(self):
        self.assertEqual(self.root.get("author"), "MadPatrick")

    def test_versions_match(self):
        version = self.root.get("version")
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        shown = re.search(r"<strong>Version:</strong>\s*([\d.]+)", self.header).group(1)
        self.assertEqual(shown, version)
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            self.assertIn("**Version {}.**".format(version), f.read())

    def test_parameter_fields_unchanged(self):
        fields = [p.get("field") for p in self.root.iter("param")]
        for field in ("Username", "Password", "DHLUsername", "DHLPassword",
                      "DPDUsername", "DPDPassword", "PollMinutes", "DeliveredDays",
                      "Language", "DeliveredEmptyText", "Debug"):
            self.assertIn(field, fields)


class ImportTests(unittest.TestCase):
    def test_module_imports_and_exposes_callbacks(self):
        plugin = load_plugin()
        for name in ("onStart", "onStop", "onHeartbeat"):
            self.assertTrue(callable(getattr(plugin, name)))
        self.assertTrue(hasattr(plugin, "PostNLClient"))
        self.assertTrue(hasattr(plugin, "DHLClient"))
        self.assertTrue(hasattr(plugin, "DPDClient"))


class RepositoryTests(unittest.TestCase):
    def test_no_bytecode_committed(self):
        with open(os.path.join(ROOT, ".gitignore"), encoding="utf-8") as f:
            ignore = f.read()
        self.assertIn("__pycache__/", ignore)


if __name__ == "__main__":
    unittest.main()
