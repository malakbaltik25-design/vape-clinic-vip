"""Verify no secrets/DB/uploads in the committed tree."""
from dulwich.repo import Repo

r = Repo(r"C:\Users\hp\OneDrive\Desktop\elyaddak")
idx = r.open_index()
names = list(idx)
bad = [
    n for n in names
    if b"data/" in n or b"uploads" in n or n.endswith(b".db") or n.endswith(b".env")
    or b"__pycache__" in n or b".git-credentials" in n or b"vape_store.db" in n
]
print("total committed:", len(names))
print("secret/db/upload leaks:", bad[:5], "| any:", bool(bad))
print("data committed:", any(n.startswith(b"data/") for n in names))
print("uploads committed:", any(b"uploads" in n for n in names))
print("env committed:", any(n.endswith(b".env") or b".env" in n for n in names))
