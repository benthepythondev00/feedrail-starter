#!/usr/bin/env python3
"""Generate openapi/feedrail.openapi.yaml from openapi/feedrail.openapi.json.

Requires PyYAML (test/CI dependency only; the runtime client is stdlib only):

    python3 scripts/build_openapi_yaml.py
    python3 scripts/build_openapi_yaml.py --check
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC_JSON = ROOT / "openapi" / "feedrail.openapi.json"
SPEC_YAML = ROOT / "openapi" / "feedrail.openapi.yaml"


def render() -> str:
    try:
        import yaml
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("PyYAML is required to build the YAML file: pip install pyyaml") from exc

    class Dumper(yaml.SafeDumper):
        pass

    def str_presenter(dumper, data):
        if "\n" in data:
            return dumper.represent_scalar("tag:yaml.org,2002:str", data, style="|")
        return dumper.represent_scalar("tag:yaml.org,2002:str", data)

    Dumper.add_representer(str, str_presenter)
    spec = json.loads(SPEC_JSON.read_text(encoding="utf-8"))
    return yaml.dump(spec, Dumper=Dumper, sort_keys=False, allow_unicode=True, width=120)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail when the committed YAML is stale")
    args = parser.parse_args()
    rendered = render()
    if args.check:
        if not SPEC_YAML.is_file() or SPEC_YAML.read_text(encoding="utf-8") != rendered:
            print("openapi/feedrail.openapi.yaml is stale; run python3 scripts/build_openapi_yaml.py", file=sys.stderr)
            return 1
        print("openapi/feedrail.openapi.yaml is current")
        return 0
    SPEC_YAML.write_text(rendered, encoding="utf-8")
    print(f"wrote {SPEC_YAML.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
