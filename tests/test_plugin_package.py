import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import warnings
from unittest.mock import patch
from zipfile import ZipFile

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_plugin import CONFIG, Snapshot, build_members, validate_package, zip_bytes


SKILLS = (
    "adaptive-hierarchical-decomposition",
    "adaptive-response",
    "preference-consolidation",
)
REFERENCES = {
    "guides/artifact-lifecycle.md",
    "guides/semantic-consistency.md",
    "personal-rules/bootstrap.md",
    "personal-rules/contract.md",
    "personal-rules/index.schema.json",
    "personal-rules/load.py",
    "personal-rules/policy.py",
    "personal-rules/requirements.txt",
    "preference-knowledge/contract.md",
    "preference-knowledge/github-adapter.md",
}


class PluginPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = Snapshot(ROOT, os.environ.get("HARNESS_PACKAGE_TEST_REVISION", "HEAD"))
        cls.members = build_members(cls.snapshot)
        cls.package = zip_bytes(cls.members)

    def test_manifest_and_resource_closure(self):
        portable = json.loads(self.members["plugin.json"])
        codex = json.loads(self.members[".codex-plugin/plugin.json"])
        config = json.loads(self.snapshot.read(CONFIG))
        for path, manifest in (("plugin.json", portable), (".codex-plugin/plugin.json", codex)):
            self.assertEqual(manifest.pop("version"), config["version"])
            self.assertEqual(manifest, config["manifests"][path])
        self.assertEqual(portable["name"], "my-ai-harness")
        self.assertEqual(codex["skills"], "./skills")
        expected = {"plugin.json", ".codex-plugin/plugin.json"}
        for name in SKILLS:
            root = f"skills/{name}"
            entry = f"{root}/SKILL.md"
            source_json = f"{root}/references/source.json"
            resources = {f"{root}/references/{path}" for path in REFERENCES}
            expected.update({entry, source_json} | resources)
            skill = self.members[entry].decode()
            self.assertEqual(yaml.safe_load(skill.split("---", 2)[1])["name"], name)
            self.assertIn("(references/personal-rules/bootstrap.md)", skill)
            self.assertNotIn("../../shared/", skill)
            metadata = json.loads(self.members[source_json])
            self.assertEqual(metadata["source_commit"], self.snapshot.commit)
            self.assertEqual(metadata["mapping_blob_sha"], self.snapshot.blobs[CONFIG])
            self.assertEqual(metadata["optional_entry"], f"{root}/references/personal-rules/bootstrap.md")
            self.assertEqual({r["package_path"] for r in metadata["files"]}, resources | {entry})
            for record in metadata["files"]:
                source = record["source_path"]
                original = self.snapshot.read(source)
                packaged = self.members[record["package_path"]]
                self.assertEqual(record["source_blob_sha"], self.snapshot.blobs[source])
                self.assertEqual(record["package_sha256"], hashlib.sha256(packaged).hexdigest())
                restored = original
                for item in reversed(record["transformations"]):
                    offset = item["source_byte_offset"]
                    before, after = item["from"].encode(), item["to"].encode()
                    self.assertEqual(original[offset:offset + len(before)], before)
                    restored = restored[:offset] + after + restored[offset + len(before):]
                self.assertEqual(packaged, restored)
                if source.endswith("/bootstrap.md"):
                    self.assertEqual(packaged, original)
                if source == "shared/personal-rules/contract.md":
                    self.assertIn(b"../preference-knowledge/contract.md#publication-gate", packaged)

        self.assertEqual(set(self.members), expected)
        self.assertFalse(any(path.startswith("personal/") for path in self.members))
        for name in SKILLS:
            metadata = json.loads(self.members[f"skills/{name}/references/source.json"])
            self.assertFalse(any(r["source_path"].startswith("personal/") for r in metadata["files"]))

    def test_repeated_revision_builds_and_version_override(self):
        clean_snapshot = Snapshot(ROOT, self.snapshot.commit)
        self.assertEqual(self.package, zip_bytes(build_members(clean_snapshot)))
        validate_package(self.package, self.members)
        alternate = build_members(clean_snapshot, "10.2.3")
        self.assertEqual(json.loads(alternate["plugin.json"])["version"], "10.2.3")
        self.assertEqual(json.loads(alternate[".codex-plugin/plugin.json"])["version"], "10.2.3")
        with self.assertRaisesRegex(ValueError, "MAJOR.MINOR.PATCH"):
            build_members(clean_snapshot, "v10.2.3")

    def test_invalid_mapping_or_missing_dependencies(self):
        for field, change in (
            ("referenceLayout", {"shared/": "../", "guides/": "guides/"}),
            ("implicitDependencies", {"shared/personal-rules/load.py": ["rules/core.md"]}),
            ("resources", ["shared/personal-rules/bootstrap.md"]),
        ):
            with self.subTest(field=field):
                config = json.loads(self.snapshot.read(CONFIG))
                config[field] = change
                with patch.dict(self.snapshot.contents, {CONFIG: json.dumps(config).encode()}):
                    with self.assertRaises(ValueError):
                        build_members(self.snapshot)

    def test_rejects_modified_provenance_and_unsafe_archives(self):
        key = "skills/adaptive-response/references/source.json"
        metadata = json.loads(self.members[key])
        metadata["files"][0]["source_blob_sha"] = "0" * 40
        modified = {**self.members, key: json.dumps(metadata).encode()}
        with self.assertRaisesRegex(ValueError, "size|content"):
            validate_package(zip_bytes(modified), self.members)
        missing = self.members.copy()
        del missing[key]
        with self.assertRaisesRegex(ValueError, "Missing"):
            validate_package(zip_bytes(missing), self.members)
        for path, expected in (
            ("../escape", "Unsafe"), ("/absolute", "Unsafe"), ("a\\escape", "Unsafe"),
            ("C:/absolute", "Unsafe"), ("PLUGIN.JSON", "Duplicate"),
            ("plugin.json", "Duplicate"),
        ):
            with self.subTest(path=path):
                package = io.BytesIO(self.package)
                with ZipFile(package, "a") as archive, warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    archive.writestr(path, b"invalid")
                with self.assertRaisesRegex(ValueError, expected):
                    validate_package(package.getvalue(), self.members)

    def test_unpacked_loaders_and_policies(self):
        validate_package(self.package, self.members)
        with tempfile.TemporaryDirectory() as temp:
            with ZipFile(io.BytesIO(self.package)) as archive:
                archive.extractall(temp)
            for name in SKILLS:
                with self.subTest(skill=name):
                    rules = Path(temp) / "skills" / name / "references" / "personal-rules"
                    result = subprocess.run(
                        [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests",
                         "-p", "test_personal_rules.py", "-v"],
                        cwd=ROOT, env={**os.environ, "HARNESS_RULES_TEST_DIR": str(rules)},
                        capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn("Ran 15 tests", result.stderr)
