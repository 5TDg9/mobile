"""Temporary Device Preview 3.0.0 compatibility shim for Flutter 3.50.4.

Copy the resolved package locally rather than modifying the shared pub cache.
Remove this script and its workflow step when the dependency supports the API.
"""
import json
from pathlib import Path
import re
import shutil
from urllib.parse import unquote, urljoin, urlparse


def main():
    config = Path(".dart_tool/package_config.json").resolve()
    packages = json.loads(config.read_text(encoding="utf-8"))["packages"]
    package = next(p for p in packages if p["name"] == "device_preview")
    uri = urlparse(urljoin(config.as_uri(), package["rootUri"]))
    if uri.scheme != "file":
        raise RuntimeError(f"Expected a local package, got {uri.geturl()}")
    source = Path(unquote(uri.path))
    pubspec = (source / "pubspec.yaml").read_text(encoding="utf-8")
    if not re.search(r"^version:\s*3\.0\.0\s*$", pubspec, re.MULTILINE):
        raise RuntimeError("Recheck this shim for the resolved device_preview version.")

    destination = Path(".preview_dependencies/device_preview")
    overrides = Path("pubspec_overrides.yaml")
    if overrides.exists() or destination.exists():
        raise RuntimeError("Expected a clean checkout before applying the preview shim.")

    dispatcher = Path("lib/src/binding/preview_platform_dispatcher.dart")
    code = (source / dispatcher).read_text(encoding="utf-8")
    anchor = "  final ui.PlatformDispatcher host;\n"
    if code.count(anchor) != 1 or "resetInternalState(" in code:
        raise RuntimeError("Unexpected dispatcher implementation; recheck the shim.")
    patched = code.replace(
        anchor,
        anchor + "\n  @override\n  void resetInternalState() => host.resetInternalState();\n",
    )
    shutil.copytree(source, destination)
    (destination / dispatcher).write_text(patched, encoding="utf-8")
    overrides.write_text(
        "dependency_overrides:\n"
        "  device_preview:\n"
        "    path: .preview_dependencies/device_preview\n",
        encoding="utf-8",
    )
    print("Device Preview compatibility shim applied to a local copy.")


if __name__ == "__main__":
    main()
