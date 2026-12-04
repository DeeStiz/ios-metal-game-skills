#!/usr/bin/env python3
"""Check a bundled catalog of 2D, non-supercompressed ASTC LDR KTX2 textures."""

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path


KTX2_MAGIC = b"\xabKTX 20\xbb\r\n\x1a\n"
# Vulkan enumerates the 14 ASTC LDR block sizes as UNORM/SRGB pairs.
ASTC_LDR_FORMATS = range(157, 185)
KTX2_HEADER = struct.Struct("<12s13I2Q")
SEMANTICS = {"color-srgb", "normal-rgb", "linear-data"}


def contained_file(root, relative):
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ValueError("expected a relative asset path")
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"path escapes its bundle directory: {relative}")
    return path


def check_texture(path, entry):
    expected_shape = [entry.get(key) for key in ("width", "height", "levels")]
    if any(type(value) is not int or value < 1 for value in expected_shape):
        raise ValueError("width, height, and levels must be positive integers")
    expected_format = entry.get("vk_format")
    if type(expected_format) is not int or expected_format not in ASTC_LDR_FORMATS:
        raise ValueError("vk_format must identify an ASTC LDR block format")
    semantic = entry.get("semantic")
    if not isinstance(semantic, str) or semantic not in SEMANTICS:
        raise ValueError("unknown texture semantic")
    if (expected_format % 2 == 0) != (semantic == "color-srgb"):
        raise ValueError(f"{semantic} is incompatible with vk_format {expected_format}")
    expected_hash = entry.get("sha256")
    if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
        raise ValueError("sha256 must be a lowercase hex digest")

    with path.open("rb") as texture:
        header = texture.read(KTX2_HEADER.size)
        if len(header) != KTX2_HEADER.size:
            raise ValueError("truncated KTX2 header")
        magic, vk_format, type_size, width, height, depth, layers, faces, levels, compression, *_ = (
            KTX2_HEADER.unpack(header)
        )
        if magic != KTX2_MAGIC:
            raise ValueError("invalid KTX2 magic")
        if type_size != 1 or depth != 0 or layers != 0 or faces != 1 or compression != 0:
            raise ValueError("expected a 2D, non-array ASTC KTX2 without supercompression")
        if [width, height, levels] != expected_shape or vk_format != expected_format:
            raise ValueError(f"KTX2 header differs: {width}x{height}, levels={levels}, vk_format={vk_format}")
        texture.seek(0)
        if hashlib.file_digest(texture, "sha256").hexdigest() != expected_hash:
            raise ValueError("KTX2 SHA-256 differs from the catalog")


def check_bundle(bundle, catalog_path, expected_revision=None):
    bundle = bundle.resolve()
    catalog_file = contained_file(bundle, catalog_path)
    catalog = json.loads(catalog_file.read_text(encoding="utf-8"))
    if not isinstance(catalog, dict):
        raise ValueError("catalog must be a JSON object")
    version = catalog.get("schema_version")
    if type(version) is not int or version != 1:
        raise ValueError("unsupported catalog schema_version (expected 1)")
    revision = catalog.get("revision")
    if not isinstance(revision, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", revision):
        raise ValueError("invalid revision directory name")
    if expected_revision is not None and revision != expected_revision:
        raise ValueError(f"bundled revision {revision} differs from expected revision {expected_revision}")
    entries = catalog.get("textures")
    if not isinstance(entries, list) or not entries:
        raise ValueError("catalog must contain texture entries")

    revision_path = catalog_file.parent / "Revisions" / revision
    if revision_path.resolve() != revision_path:
        raise ValueError("revision directory must be bundled directly")
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("texture entry must be an object")
        relative = entry.get("path")
        try:
            path = contained_file(revision_path, relative)
            if path.suffix != ".ktx2" or path in seen:
                raise ValueError("expected a unique .ktx2 file")
            check_texture(path, entry)
        except (OSError, ValueError) as error:
            raise ValueError(f"revision {revision}, asset {relative}: {error}") from error
        seen.add(path)
    return revision, len(entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="built app bundle or resources root")
    parser.add_argument("--catalog", default="CookedTextures/catalog.json", help="path relative to the bundle")
    parser.add_argument("--expected-revision", help="revision selected by the cook or release job")
    args = parser.parse_args()
    try:
        revision, count = check_bundle(args.bundle, args.catalog, args.expected_revision)
    except (OSError, ValueError) as error:
        print(f"COOKED_TEXTURES result=fail {error}", file=sys.stderr)
        return 1
    print(f"COOKED_TEXTURES result=pass revision={revision} textures={count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
