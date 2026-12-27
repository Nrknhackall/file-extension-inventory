import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from extension_inventory import extension_for, inventory, main


class ExtensionInventoryTests(unittest.TestCase):
    def test_extension_normalization_and_dotfile(self):
        self.assertEqual(extension_for("Photo.PNG"), ".png")
        self.assertEqual(extension_for("README"), "[no extension]")
        self.assertEqual(extension_for(".env"), "[no extension]")

    def test_recursive_count_and_bytes_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.TXT").write_bytes(b"123")
            (root / "b.txt").write_bytes(b"45")
            (root / "sub").mkdir()
            (root / "sub" / "data.csv").write_bytes(b"x")
            groups, errors = inventory(root)
            self.assertEqual(errors, [])
            self.assertEqual(groups[".txt"], {"count": 2, "bytes": 5})
            self.assertEqual(groups[".csv"], {"count": 1, "bytes": 1})

    def test_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(inventory(Path(tmp)), ({}, []))

    def test_invalid_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIn("does not exist", inventory(root / "missing.txt")[1][0])
            file = root / "file"
            file.touch()
            self.assertIn("not a directory", inventory(file)[1][0])

    def test_cli_reports_partial_inventory_when_directory_traversal_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "visible.txt").write_bytes(b"ok")

            def walk_with_error(path, followlinks=False, onerror=None):
                error = PermissionError("permission denied")
                error.filename = str(root / "restricted")
                if onerror is not None:
                    onerror(error)
                yield str(root), [], ["visible.txt"]

            with patch("extension_inventory.os.walk", side_effect=walk_with_error):
                with patch("sys.stdout") as stdout, patch("sys.stderr") as stderr:
                    self.assertEqual(main([str(root)]), 1)
            self.assertIn(".txt", "".join(call.args[0] for call in stdout.write.call_args_list))
            self.assertIn("WARNING: cannot scan directory", "".join(call.args[0] for call in stderr.write.call_args_list))

    def test_symlink_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "target.bin"
            target.write_bytes(b"secret")
            link = root / "link.txt"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("symlink creation unavailable")
            groups, _ = inventory(root)
            self.assertNotIn(".txt", groups)

    def test_symlink_directory_root_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "target"
            target.mkdir()
            (target / "inside.txt").write_text("synthetic", encoding="utf-8")
            alias = root / "alias"
            try:
                alias.symlink_to(target, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlink creation unavailable")

            self.assertEqual(inventory(alias), ({}, [f"path is a symbolic link: {alias}"]))
            with patch("sys.stderr") as error_output:
                self.assertEqual(main([str(alias), "--json"]), 2)
            self.assertIn("symbolic link", "".join(call.args[0] for call in error_output.write.call_args_list))

    def test_json_cli_and_top(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.a").write_bytes(b"1")
            (root / "b.b").write_bytes(b"123")
            with patch("sys.stdout") as output:
                self.assertEqual(main([str(root), "--json", "--top", "1"]), 0)
                payload = json.loads("".join(call.args[0] for call in output.write.call_args_list))
            self.assertEqual(list(payload["extensions"]), [".b"])


if __name__ == "__main__":
    unittest.main()
