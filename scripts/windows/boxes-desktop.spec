# PyInstaller spec of the Windows executable (also builds on Linux and macOS).
#
#   pip install . pyinstaller
#   pyinstaller scripts/windows/boxes-desktop.spec
#
# Result: dist/boxes/boxes.exe, to ship with the whole dist/boxes folder.
from pathlib import Path

root = Path(SPECPATH).resolve().parents[1]


def tree(src: Path, dest: str, suffixes: set[str] | None = None) -> list[tuple[str, str]]:
    """(file, folder) pairs of every file under src, kept at dest/<relative folder>."""
    found = []
    for path in src.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".py":
            if suffixes is None or path.suffix.lower() in suffixes:
                found.append((str(path), str(Path(dest) / path.parent.relative_to(src))))
    return found


def modules(package: Path) -> list[str]:
    """Every module of the package, from the source files: the generators are found at run time."""
    names = []
    for path in package.rglob("*.py"):
        parts = path.relative_to(package.parent).with_suffix("").parts
        names.append(".".join(parts[:-1] if parts[-1] == "__init__" else parts))
    return names


datas = (
    tree(root / "static", "static")
    + tree(root / "locale", "locale")
    + tree(root / "boxes" / "fonts", "boxes/fonts")
    + tree(root / "boxes" / "scripts" / "pages", "boxes/scripts/pages")
    # Photos and data of the generators, not the reference SVGs of the tests
    + tree(root / "boxes" / "generators", "boxes/generators", {".jpg", ".json"})
)

a = Analysis(
    [str(root / "boxes" / "scripts" / "boxes_desktop.py")],
    pathex=[str(root)],
    datas=datas,
    hiddenimports=modules(root / "boxes"),
    excludes=["tkinter", "pytest", "sphinx", "IPython", "matplotlib"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="boxes",
    console=True,  # the console window shows the address; closing it stops the server
    icon=str(root / "static" / "favicon.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="boxes")
