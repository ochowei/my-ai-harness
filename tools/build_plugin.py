"""Build or verify a My AI Harness candidate from committed Git objects."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import stat
import subprocess
from urllib.parse import unquote, urlsplit
from zipfile import BadZipFile, ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
CONFIG = "plugin-manifest.json"
MANIFESTS = {"plugin.json", ".codex-plugin/plugin.json"}
NAME = "my-ai-harness"
REPOSITORY = "https://github.com/ochowei/my-ai-harness"
SKILL_PATH = re.compile(r"skills/[a-z0-9]+(?:-[a-z0-9]+)*/SKILL\.md")
RESOURCE_ROOTS = ("shared/", "guides/")
# Repository resource links use inline Markdown destinations without spaces.
LINK = re.compile(rb"(\]\()([^\s()]+)(\))")
VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def path_key(path):
    """Reject nonportable paths and return their case-insensitive ZIP key."""
    for part in path.split("/"):
        if (not re.fullmatch(r"[A-Za-z0-9._-]+", part)
                or part in {".", ".."} or part.endswith(".")
                or re.fullmatch(r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]", part.split(".")[0], re.I)):
            raise ValueError(f"Unsafe package path: {path!r}")
    return path.lower()


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()


class Snapshot:
    def __init__(self, repo, revision):
        self.repo = repo
        self.commit = git(repo, "rev-parse", "--verify", "--end-of-options",
                          f"{revision}^{{commit}}").decode().strip()
        self.blobs = {}
        for entry in git(repo, "ls-tree", "-rz", self.commit).split(b"\0"):
            if entry:
                header, path = entry.split(b"\t", 1)
                mode, kind, oid = header.decode().split()
                if kind == "blob" and mode in {"100644", "100755"}:
                    self.blobs[path.decode("utf-8", errors="surrogateescape")] = oid
        self.contents = {}

    def read(self, path):
        if path not in self.blobs:
            raise ValueError(f"Missing regular source file at {self.commit}: {path}")
        if path not in self.contents:
            self.contents[path] = git(self.repo, "cat-file", "blob", self.blobs[path])
        return self.contents[path]


def local_target(source, token):
    url = urlsplit(token.decode("utf-8"))
    if url.scheme or url.netloc or not url.path:
        return None
    path = posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(url.path)))
    path_key(path)
    return path


def reference_path(skill, source, layout):
    prefix = next((prefix for prefix in layout if source.startswith(prefix)), None)
    if prefix is None:
        raise ValueError(f"Missing reference layout for {source}")
    return f"{skill}/references/{layout[prefix]}{source.removeprefix(prefix)}"


def configuration(snapshot):
    config = json.loads(snapshot.read(CONFIG))
    if config["name"] != NAME or set(config["manifests"]) != MANIFESTS:
        raise ValueError("Invalid plugin identity or manifest paths")
    skills = config["skills"]
    resources = config["resources"]
    if (not skills or len(set(skills)) != len(skills)
            or any(not SKILL_PATH.fullmatch(path) for path in skills)):
        raise ValueError("Invalid Skill entry points")
    if (len(set(resources)) != len(resources)
            or any(not p.startswith(RESOURCE_ROOTS) for p in resources)
            or config["optionalEntry"] not in resources):
        raise ValueError("Invalid resource inventory or optional entry")
    layout = config["referenceLayout"]
    if set(layout) != set(RESOURCE_ROOTS):
        raise ValueError("Invalid reference layout roots")
    for prefix in layout.values():
        if prefix and not prefix.endswith("/"):
            raise ValueError("Reference layout prefix must end with a slash")
        if prefix:
            path_key(prefix[:-1])
    allowed = set(skills + resources)
    for path in allowed:
        path_key(path)
        snapshot.read(path)
    for path, targets in config["implicitDependencies"].items():
        if (path not in allowed or not isinstance(targets, list)
                or len(set(targets)) != len(targets)
                or not set(targets) <= set(resources)):
            raise ValueError(f"Invalid dependency mapping for {path}")
    return config


def add_skill(snapshot, config, entry, version, put):
    skill = str(PurePosixPath(entry).parent)
    resources = set(config["resources"])
    destinations = {entry: entry}
    pending = [entry]
    records = {}
    while pending:
        source = pending.pop()
        original = snapshot.read(source)
        destination = destinations[source]
        transformations = []

        def include(target):
            if target not in resources:
                raise ValueError(f"{source} references unlisted resource {target}")
            if target not in destinations:
                destinations[target] = reference_path(skill, target, config["referenceLayout"])
                pending.append(target)
            return destinations[target]

        def rewrite(match):
            token = match[2]
            target = local_target(source, token)
            if target is None:
                return match[0]
            target_path = include(target)
            suffix = re.search(rb"[?#].*$", token)
            replacement = posixpath.relpath(target_path, posixpath.dirname(destination)).encode()
            if suffix:
                replacement += suffix[0]
            if token == replacement:
                return match[0]
            transformations.append({
                "source_byte_offset": match.start(2),
                "from": token.decode(),
                "to": replacement.decode(),
            })
            return match[1] + replacement + match[3]

        for target in config["implicitDependencies"].get(source, []):
            include(target)
        content = LINK.sub(rewrite, original) if source.endswith(".md") else original
        put(destination, content)
        records[destination] = {
            "source_path": source,
            "source_blob_sha": snapshot.blobs[source],
            "package_path": destination,
            "package_sha256": sha256(content).hexdigest(),
            "transformations": transformations,
        }

    optional_entry = config["optionalEntry"]
    if optional_entry not in destinations:
        raise ValueError(f"Missing optional Bootstrap procedure in {entry}")
    put(f"{skill}/references/source.json", json_bytes({
        "schema_version": 1,
        "plugin_name": NAME,
        "plugin_version": version,
        "source_repository": REPOSITORY,
        "source_commit": snapshot.commit,
        "mapping_blob_sha": snapshot.blobs[CONFIG],
        "optional_entry": destinations[optional_entry],
        "files": [records[path] for path in sorted(records)],
    }))


def build_members(snapshot, version=None):
    config = configuration(snapshot)
    if version is None:
        version = config["version"]
    if not VERSION.fullmatch(version):
        raise ValueError("Version must use MAJOR.MINOR.PATCH without a v prefix")
    members = {}
    keys = set()

    def put(path, content):
        key = path_key(path)
        if key in keys:
            raise ValueError(f"Duplicate package path: {path}")
        keys.add(key)
        members[path] = content

    manifests = config["manifests"]
    portable = manifests["plugin.json"]
    legacy = manifests[".codex-plugin/plugin.json"]
    if (portable["$schema"] != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
            or {"skills", "interface", "apps", "mcpServers", "version"} & portable.keys()
            or legacy.get("skills") != "./skills"
            or "version" in legacy
            or any(portable[key] != legacy[key] for key in ("description", "author"))
            or any(manifest["name"] != NAME or manifest["repository"] != REPOSITORY
                   for manifest in manifests.values())):
        raise ValueError("Invalid or inconsistent plugin manifests")
    interface = portable["extensions"]["com.openai"]["interface"]
    if (len(interface["shortDescription"]) > 30
            or interface != {k: v for k, v in legacy["interface"].items()
                             if k != "defaultPrompt" or v is not None}):
        raise ValueError("Inconsistent plugin presentation")
    for path, manifest in manifests.items():
        put(path, json_bytes({**manifest, "version": version}))
    for entry in config["skills"]:
        add_skill(snapshot, config, entry, version, put)
    return members


def zip_bytes(members):
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_STORED) as archive:
        for path, content in sorted(members.items()):
            info = ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, content)
    return buffer.getvalue()


def validate_package(package, members):
    with ZipFile(BytesIO(package)) as archive:
        seen = set()
        for info in archive.infolist():
            key = path_key(info.orig_filename)
            if key in seen:
                raise ValueError(f"Duplicate ZIP path: {info.orig_filename}")
            seen.add(key)
            expected = members.get(info.filename)
            if expected is None or info.file_size != len(expected):
                raise ValueError(f"Unexpected ZIP member or size: {info.filename}")
            if (info.external_attr >> 16 != stat.S_IFREG | 0o644
                    or info.compress_type != ZIP_STORED
                    or archive.read(info) != expected):
                raise ValueError(f"Invalid ZIP metadata or content: {info.filename}")
        if seen != {path_key(path) for path in members}:
            raise ValueError("Missing ZIP members")
    if package != zip_bytes(members):
        raise ValueError("ZIP encoding is not canonical")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "validate"))
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--version")
    parser.add_argument("--archive", required=True, type=Path)
    args = parser.parse_args()
    try:
        snapshot = Snapshot(args.repo, args.revision)
        members = build_members(snapshot, args.version)
        if args.command == "build":
            package = zip_bytes(members)
            args.archive.parent.mkdir(parents=True, exist_ok=True)
            args.archive.write_bytes(package)
        else:
            package = args.archive.read_bytes()
            validate_package(package, members)
        version = json.loads(members["plugin.json"])["version"]
        print(f"{args.command}: {NAME} {version}, {snapshot.commit}, "
              f"{len(members)} members, SHA-256 {sha256(package).hexdigest()}")
    except (BadZipFile, OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
