"""Fail unless the release tag (v0.2.0) equals the version in src/reb/__init__.py (0.2.0)."""
import re
import sys
from pathlib import Path

init = Path(__file__).resolve().parents[2] / "src" / "reb" / "__init__.py"
version = re.search(r'^__version__ = "([^"]+)"', init.read_text(encoding="utf-8"), re.M).group(1)
tag = sys.argv[1]
if tag != f"v{version}":
    sys.exit(f"The release tag is '{tag}' but the package version is '{version}'. "
             f"Use the tag 'v{version}', or change __version__ in src/reb/__init__.py first.")
print(f"Tag {tag} matches version {version}.")
