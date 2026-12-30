"""Build dist/takto_anki.ankiaddon from src/takto_anki."""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src", "takto_anki")
DIST_DIR = os.path.join(ROOT, "dist")
OUT = os.path.join(DIST_DIR, "takto_anki.ankiaddon")

SKIP_DIRS = {"__pycache__", "user_files"}
SKIP_FILES = {"meta.json", ".DS_Store"}
SKIP_EXTS = {".pyc", ".pyo"}


def main():
    os.makedirs(DIST_DIR, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
        for dirpath, dirnames, filenames in os.walk(SRC):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            for fname in sorted(filenames):
                if fname in SKIP_FILES or os.path.splitext(fname)[1] in SKIP_EXTS:
                    continue
                full = os.path.join(dirpath, fname)
                arc = os.path.relpath(full, SRC)
                zf.write(full, arc)
    print(f"Built {OUT}")


if __name__ == "__main__":
    main()
