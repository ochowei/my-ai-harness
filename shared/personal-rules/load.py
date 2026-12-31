"""Read and validate a pinned Personal Rules snapshot from a trusted Git checkout."""

import argparse
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import re
import subprocess

import jsonschema
import yaml

SCHEMA = json.loads(Path(__file__).with_name("index.schema.json").read_text())
ID_PATTERN = SCHEMA["properties"]["items"]["items"]["properties"]["id"]["pattern"]
PATH_PATTERN = SCHEMA["properties"]["items"]["items"]["properties"]["path"]["pattern"]
CORE = "rules/core.md"
INDEX = "rules/index.yaml"
REQUIRED_FIELDS = {"Name", "Scope", "Requirement"}
OPTIONAL_FIELDS = {"Prohibition", "Examples", "Exceptions", "References"}


@dataclass
class Snapshot:
    revision: str
    rules: list = field(default_factory=list)
    issues: list = field(default_factory=list)
    complete: bool = True
    index_valid: bool = False
    store_root: str = "."


class IndexLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in result:
                raise ValueError("invalid or duplicate YAML key")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def parse_index(content):
    for token in yaml.scan(content):
        if isinstance(token, (yaml.AliasToken, yaml.AnchorToken, yaml.TagToken)):
            raise ValueError("YAML aliases, anchors and tags are unsupported")
    value = yaml.load(content, Loader=IndexLoader)
    jsonschema.validate(value, SCHEMA)
    if type(value["schema_version"]) is not int:
        raise ValueError("schema_version must be an integer")
    entries = {}
    for entry in value["items"]:
        if entry["id"] in entries:
            raise ValueError("duplicate indexed ID")
        entries[entry["id"]] = entry
    return entries


def parse_rules(content, path):
    records = []
    fields = None
    current = None
    fence = None
    for line in content.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
        elif marker:
            fence = marker[1]
        elif line.startswith("## "):
            rule_id = line[3:].strip()
            if not re.fullmatch(ID_PATTERN, rule_id):
                raise ValueError("invalid canonical ID")
            fields = {}
            records.append({"id": rule_id, "path": path, "fields": fields})
            current = None
            continue
        elif line.startswith("### "):
            current = line[4:].strip()
            if fields is None or current in fields or current not in REQUIRED_FIELDS | OPTIONAL_FIELDS:
                raise ValueError("unknown, duplicate or misplaced field")
            fields[current] = []
            continue
        if current:
            fields[current].append(line)
        elif fields is not None and line.strip():
            raise ValueError("record text outside a field")

    if fence or not records:
        raise ValueError("unterminated fence or no canonical records")
    for record in records:
        fields = {key: "\n".join(lines).strip() for key, lines in record["fields"].items()}
        if not REQUIRED_FIELDS <= fields.keys() or not all(fields.values()):
            raise ValueError("missing or empty canonical field")
        record["fields"] = fields
    return records


def git(checkout, *args):
    return subprocess.run(
        ["git", "--no-replace-objects", "-C", checkout, *args],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20,
    ).stdout


def load_snapshot(checkout, revision, *, store_root="."):
    """Read Rules at an authorized Store root and immutable Git revision.

    Record paths remain Store-relative; the caller explicitly establishes source
    and root authorization independently from the Harness pin.
    """
    if store_root not in (".", "personal"):
        raise ValueError("Store root must be . or personal")
    prefix = "" if store_root == "." else "personal/"
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision):
        raise ValueError("a full commit ID is required")
    result = Snapshot(revision, store_root=store_root)
    try:
        if git(checkout, "cat-file", "-t", revision).strip() != b"commit":
            raise ValueError("not a commit")
        tree = git(checkout, "ls-tree", "-rz", revision, "--", prefix + "rules")
        inventory = {}
        for entry in tree.rstrip(b"\0").split(b"\0") if tree else []:
            metadata, path_bytes = entry.split(b"\t", 1)
            mode, kind, blob = metadata.decode("ascii").split()
            repo_path = path_bytes.decode("utf-8")
            if not repo_path.startswith(prefix):
                raise ValueError("Rules inventory outside Store root")
            path = repo_path.removeprefix(prefix)
            if mode not in {"100644", "100755"} or kind != "blob" or (
                path != INDEX and not re.fullmatch(PATH_PATTERN, path)
            ):
                result.complete = False
                result.issues.append(f"Unexpected file type or path in {prefix}rules/")
                continue
            inventory[path] = blob
    except (OSError, ValueError, subprocess.SubprocessError):
        result.complete = False
        result.issues.append("Cannot verify the pinned commit and inventory")
        return result

    def read(path):
        return git(checkout, "cat-file", "blob", inventory[path]).decode("utf-8")

    records = []
    try:
        records.extend(parse_rules(read(CORE), CORE))
    except (KeyError, OSError, ValueError, subprocess.SubprocessError):
        result.complete = False
        result.issues.append("Missing or invalid core.md")
    index = {}
    try:
        index = parse_index(read(INDEX))
        result.index_valid = True
    except (KeyError, OSError, ValueError, yaml.YAMLError, jsonschema.ValidationError, subprocess.SubprocessError):
        result.issues.append("Missing or invalid index.yaml")

    if any(entry["path"] not in inventory for entry in index.values()):
        result.complete = False
        result.issues.append("Indexed canonical resource is missing")

    paths = dict.fromkeys(entry["path"] for entry in index.values() if entry["path"] in inventory)
    paths.update(dict.fromkeys(inventory))
    for path in paths:
        if path in {CORE, INDEX}:
            continue
        try:
            records.extend(parse_rules(read(path), path))
        except (OSError, ValueError, subprocess.SubprocessError):
            result.complete = False
            result.issues.append(f"Cannot validate canonical records in {path}")

    by_id = {}
    ambiguous = set()
    for record in records:
        rule_id = record["id"]
        if rule_id in by_id:
            ambiguous.add(rule_id)
        by_id[rule_id] = record
    if ambiguous:
        result.complete = False
        result.issues.append("Duplicate canonical Rule IDs")
    canonical = {rule_id: record["path"] for rule_id, record in by_id.items()}
    if result.index_valid and canonical != {rule_id: entry["path"] for rule_id, entry in index.items()}:
        result.index_valid = False
        result.issues.append("Index differs from canonical inventory")
    if ambiguous:
        result.index_valid = False
    result.rules = [
        {**record, "hints": index.get(rule_id, {}).get("hints", []) if result.index_valid else []}
        for rule_id, record in by_id.items() if rule_id not in ambiguous
    ]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", help="a checkout whose source has already been verified")
    parser.add_argument("revision", help="authorized full Git commit ID")
    parser.add_argument("--store-root", choices=(".", "personal"), default=".",
                        help="authorized Store directory relative to repository root (default: legacy .)")
    args = parser.parse_args()
    try:
        result = load_snapshot(args.checkout, args.revision, store_root=args.store_root)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(asdict(result), ensure_ascii=False, indent=2))
    return 0 if result.complete and result.index_valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
