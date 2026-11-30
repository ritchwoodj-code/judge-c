"""Image tests: app/ is the Docker build context, with its own ignore file and no symlinks."""

import os
import re
from pathlib import Path

ENV_DIR = Path(__file__).resolve().parent.parent
APP_DIR = ENV_DIR / "app"
DOCKERFILE = ENV_DIR / "image" / "Dockerfile"


def test_dockerfile_copies_only_the_app_context():
    text = DOCKERFILE.read_text(encoding="utf-8")
    sources = [
        line.split()[1]
        for line in text.splitlines()
        if re.match(r"^\s*COPY\s", line)
    ]
    assert sources == ["."]
    header = [line for line in text.splitlines() if "docker build" in line]
    assert header, "Dockerfile header names no build command"
    assert header[0].rstrip().endswith(" app")


def test_app_dockerignore_excludes_caches_and_truth():
    ignore = APP_DIR / ".dockerignore"
    assert ignore.is_file()
    lines = {line.strip() for line in ignore.read_text(encoding="utf-8").splitlines()}
    assert "**/__pycache__" in lines
    assert "**/truth.json" in lines


def test_app_context_has_no_symlinks():
    links = []
    for root, dirs, files in os.walk(APP_DIR):
        for name in dirs + files:
            path = os.path.join(root, name)
            if os.path.islink(path):
                links.append(path)
    assert links == []
