#!/usr/bin/env python3
"""Build the docs and mirror the static site into the committed repo-root docs/ folder.

The docs sources (great-docs.yml, user_guide/, skills/) live in ``docs-source/``, and Great
Docs writes its output to an ephemeral ``docs-source/_site`` directory (gitignored and
regenerated on every build). The project is hosted by committing the static site to a
repo-root ``docs/`` folder that the server serves via nginx, so this script runs the
build and then mirrors ``docs-source/_site`` -> ``docs`` (a full replace).

For this package the pyproject dir IS the git root, so REPO_ROOT == PKG_DIR.

Run it with a GitHub token. Without one the anonymous API rate limit can silently cost the site
its changelog page or version badge::

    GH_TOKEN=$(gh auth token) python3 scripts/build_docs.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
PKG_DIR = _SCRIPTS.parent  # dir with pyproject.toml
REPO_ROOT = PKG_DIR  # package lives at the git root here
SITE = PKG_DIR / 'docs-source' / '_site'
DEST = REPO_ROOT / 'docs'

# Machine-readable files the site must ship. Great Docs reports success even when
# llms-full.txt is skipped (e.g. the package failed to import in its build environment),
# so check the output rather than trusting the log.
REQUIRED_OUTPUTS = (
    'llms.txt',
    'llms-full.txt',
    'skill.md',
    '.well-known/agent-skills/content-types/SKILL.md',
    '.well-known/agent-skills/index.json',
    'changelog.html',  # missing when the GitHub API rate limit is hit; see the docstring
)


def main() -> int:
    # Always the latest Great Docs, never a copy from the project venv. --with-editable installs the
    # package beside it so it can be imported; without that llms-full.txt is silently skipped.
    cmd = [
        'uvx',
        '--python',
        '3.14',
        '--from',
        'great-docs@latest',
        '--with-editable',
        str(PKG_DIR),
        'great-docs',
        'build',
        '--config',
        'docs-source/great-docs.yml',
    ]
    if subprocess.run(cmd, cwd=PKG_DIR).returncode != 0:
        return 1

    if not SITE.is_dir():
        print(f'build output missing: {SITE}', file=sys.stderr)
        return 1

    missing = [name for name in REQUIRED_OUTPUTS if not (SITE / name).is_file()]
    if missing:
        print(f'build output is missing required files: {", ".join(missing)}', file=sys.stderr)
        print('(a missing llms-full.txt usually means the package failed to import during the build)', file=sys.stderr)
        return 1

    if DEST.exists():
        shutil.rmtree(DEST)
    shutil.copytree(SITE, DEST)
    print(f'Mirrored -> {DEST} ({sum(1 for p in DEST.rglob("*") if p.is_file())} files)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
