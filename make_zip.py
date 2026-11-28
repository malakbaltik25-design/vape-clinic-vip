"""Create a compressed zip of the whole project (excluding __pycache__ dirs)."""
import os
import zipfile

root = r"C:\Users\hp\OneDrive\Desktop\elyaddak"
out = r"C:\Users\hp\OneDrive\Desktop\elyaddak_vape_store.zip"

count = 0
size = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for f in filenames:
            p = os.path.join(dirpath, f)
            arc = os.path.relpath(p, os.path.dirname(root))
            z.write(p, arc)
            count += 1
            size += os.path.getsize(p)
print(f"created: {out}")
print(f"files: {count}, compressed payload ~{size/1e6:.2f} MB")
