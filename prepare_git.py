"""Prepare a local git repo (dulwich, pure-Python) with .gitignore honoring + initial commit.

No push: GitHub authentication is not available.
"""
import os
import sys

from dulwich.repo import Repo

ROOT = r"C:\Users\hp\OneDrive\Desktop\elyaddak"
SKIP_DIRS = {"__pycache__", ".git", ".venv", "venv", "data", "node_modules"}
SKIP_FILES = {"*.pyc", "*.pyo", "*.db", "*.sqlite3", ".env", ".DS_Store", "Thumbs.db"}
SKIP_PREFIXES = [os.path.join("app", "static", "uploads"), "static" + os.sep + "uploads"]


def should_skip(rel):
    parts = rel.replace("\\", "/").split("/")
    if any(p in SKIP_DIRS for p in parts):
        return True
    for pref in SKIP_PREFIXES:
        pref = pref.replace("\\", "/")
        if rel.replace("\\", "/").startswith(pref):
            return True
    name = parts[-1]
    for pat in SKIP_FILES:
        if pat.startswith("*."):
            if name.endswith(pat[1:]):
                return True
        elif name == pat or name.startswith(".env"):
            return True
    return False


try:
    repo = Repo.init(ROOT)
except FileExistsError:
    repo = Repo(ROOT)

files = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
    for f in filenames:
        p = os.path.join(dirpath, f)
        rel = os.path.relpath(p, ROOT)
        if should_skip(rel):
            continue
        files.append(rel.replace(os.sep, "/"))

print("staging", len(files), "files")
from dulwich import porcelain

porcelain.add(repo, paths=files)
sha = porcelain.commit(
    repo,
    message=b"Vape Clinic VIP: premium dark RTL Flask store + admin + maintenance + WhatsApp",
    author=b"Vape Clinic VIP <no-reply@example.com>",
    committer=b"Vape Clinic VIP <no-reply@example.com>",
)
print("committed:", (sha.hex() if hasattr(sha, "hex") else sha))
print("note: local repo only; push requires GitHub token.")
