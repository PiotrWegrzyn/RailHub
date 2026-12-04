"""Builds the game as a static web site that needs no other server: the page, the web worker that
paints the map (painter.js), the picture of the layout behind the main menu the page shows while
the game loads (menu.webp), the game's wheel, Pyodide with numpy, Pillow, micropip and
imgui-bundle beside it, and the world's map data (world/), of which a game downloads only the few
files its map needs. Downloads are kept in a cache, so only the first build fetches them.

    uv run python web/build_site.py
    python -m http.server -d build/site 8000

Any static host can serve build/site as it is."""

import ast
import base64
import hashlib
import json
import py_compile
import shutil
import subprocess
import sys
import tempfile
import tomllib
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
SITE = ROOT / "build" / "site"
CACHE = ROOT / "build" / "web-cache"

PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.0/full/"
PYODIDE_FILES = (
    "pyodide.js",
    "pyodide.mjs",
    "pyodide.asm.mjs",
    "pyodide.asm.wasm",
    "python_stdlib.zip",
    "pyodide-lock.json",
    "micropip-0.11.1-py3-none-any.whl",
    "numpy-2.4.3-cp314-cp314-pyemscripten_2026_0_wasm32.whl",
    "pillow-12.2.0-cp314-cp314-pyemscripten_2026_0_wasm32.whl",
)
IMGUI_BUNDLE_URL = (
    "https://files.pythonhosted.org/packages/8e/53/"
    "ba4f4b5b0f03cb23b18d9f8e947e24e48e33c8426ab003e3e4c95031cd3f/"
    "imgui_bundle-1.93.0-cp314-cp314-pyemscripten_2026_0_wasm32.whl"
)
IMGUI_BUNDLE_SHA256 = "9bba2f050057752a52b9073a0abe5cfe5e27e5ed53fec5ace07ea3166be4c28c"


def waiting_work() -> list[str]:
    """The make-believe work the game's waiting screen shows (railroads.ui.waiting_screen.WORK),
    read from its source, as the site is built without the game installed."""
    source = (ROOT / "src" / "railroads" / "ui" / "waiting_screen.py").read_text()
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and [
            t.id for t in node.targets if isinstance(t, ast.Name)
        ] == ["WORK"]:
            return list(ast.literal_eval(node.value))
    raise RuntimeError("waiting_screen.py has no WORK")


def cached(url: str, sha256: str | None = None) -> Path:
    path = CACHE / url.rsplit("/", 1)[1]
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {path.name}")
        with urllib.request.urlopen(url) as response:
            data = response.read()
        if sha256 is not None and hashlib.sha256(data).hexdigest() != sha256:
            raise RuntimeError(f"{path.name} does not match its known checksum")
        path.write_bytes(data)
    return path


def set_aside_sprites(wheel: Path, folder: Path) -> list[str]:
    """Takes the zipped sprites (railroads.ui.pixel.sheet) out of the game's wheel into `folder`,
    so the page starts without them and brings them while the game opens (web/index.html): only
    zooms closer than a new game opens on stand sprites from them. Returns their names."""
    folder.mkdir()
    slimmed = wheel.with_suffix(".slim")
    names = []
    with zipfile.ZipFile(wheel) as source, zipfile.ZipFile(slimmed, "w") as out:
        for entry in source.infolist():
            name = entry.filename
            if name.startswith("railroads/ui/pixel/sprites@") and name.endswith(".zip"):
                names.append(name.rsplit("/", 1)[1])
                (folder / names[-1]).write_bytes(source.read(entry))
            elif name.endswith(".dist-info/RECORD"):
                kept = [
                    line
                    for line in source.read(entry).decode().splitlines()
                    if not (line.startswith("railroads/ui/pixel/sprites@") and ".zip," in line)
                ]
                out.writestr(entry, "\n".join(kept) + "\n")
            else:
                out.writestr(entry, source.read(entry))
    slimmed.replace(wheel)
    return sorted(names, key=lambda name: int(name.removeprefix("sprites@").split("x")[0]))


# The game's modules the page and its workers import first (web/index.html, web/painter.js).
FIRST_IMPORTS = (
    "railroads.ui.cli",
    "railroads.ui.pixel.sheet",
    "railroads.saves",
    "railroads.ui.pixel.copies",
    "railroads.ui.web_setup",
    "railroads.version",
)


def imported_first(source: Path) -> set[str]:
    """The files, relative to `source`, of the modules FIRST_IMPORTS import as they load, with
    the packages holding them: those every visit imports before the game shows anything. Imports
    inside functions, made only once something needs them, are left out."""
    files: set[str] = set()
    waiting = list(FIRST_IMPORTS)
    while waiting:
        name = waiting.pop()
        parts = name.split(".")
        for end in range(1, len(parts) + 1):
            package = source.joinpath(*parts[:end], "__init__.py")
            module = source.joinpath(*parts[:end]).with_suffix(".py")
            path = package if package.exists() else module
            relative = str(path.relative_to(source))
            if not path.exists() or relative in files:
                continue
            files.add(relative)
            here = parts[:end] if path.name == "__init__.py" else parts[: end - 1]
            waiting += _loaded_imports(ast.parse(path.read_text()).body, here)
    return files


def _loaded_imports(body: list[ast.stmt], package: list[str]) -> list[str]:
    """The game's modules some statements import as they run, not counting those in functions,
    for a module in `package`."""
    found: list[str] = []
    for node in body:
        if isinstance(node, ast.Import):
            found += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = package[: len(package) - node.level + 1] if node.level else []
            module = ".".join([*base, *([node.module] if node.module else [])])
            found += [module, *(f"{module}.{alias.name}" for alias in node.names)]
        elif not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for field in ("body", "orelse", "finalbody"):
                found += _loaded_imports(getattr(node, field, []), package)
            for handler in getattr(node, "handlers", []):
                found += _loaded_imports(handler.body, package)
    return [name for name in found if name.split(".")[0] == "railroads"]


def add_bytecode(wheel: Path) -> None:
    """Puts the modules every visit imports first (imported_first) into the game's wheel
    compiled, so the page imports them without compiling each again on every visit: Pyodide keeps
    nothing between visits. The rest stay source alone, to keep the download small. They are
    compiled by this Python, which must be the page's own version (python_version), and never
    checked against their source, which only a new wheel changes."""
    tag = sys.implementation.cache_tag
    first = imported_first(ROOT / "src")
    compiled = wheel.with_suffix(".compiled")
    with (
        zipfile.ZipFile(wheel) as source,
        zipfile.ZipFile(compiled, "w", zipfile.ZIP_DEFLATED) as out,
        tempfile.TemporaryDirectory() as scratch,
    ):
        added: list[str] = []
        for entry in source.infolist():
            name = entry.filename
            if name.endswith(".dist-info/RECORD"):
                record = entry
                continue
            data = source.read(entry)
            out.writestr(entry, data)
            if name not in first:
                continue
            folder, _, module = name.rpartition("/")
            target = f"{folder}/__pycache__/{module.removesuffix('.py')}.{tag}.pyc"
            plain = Path(scratch) / name
            plain.parent.mkdir(parents=True, exist_ok=True)
            plain.write_bytes(data)
            built = Path(scratch) / target
            py_compile.compile(
                str(plain),
                str(built),
                dfile=name,
                doraise=True,
                invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH,
            )
            pyc = built.read_bytes()
            out.writestr(target, pyc)
            digest = base64.urlsafe_b64encode(hashlib.sha256(pyc).digest()).rstrip(b"=").decode()
            added.append(f"{target},sha256={digest},{len(pyc)}")
        lines = source.read(record).decode().splitlines()
        out.writestr(record, "\n".join([*lines[:-1], *added, lines[-1]]) + "\n")
    compiled.replace(wheel)


def python_version() -> str:
    """The version of Python the page runs, from Pyodide's list of its packages."""
    lock = json.loads(cached(PYODIDE_URL + "pyodide-lock.json").read_text())
    return lock["info"]["python"]


def build() -> None:
    shutil.rmtree(SITE, ignore_errors=True)
    (SITE / "pyodide").mkdir(parents=True)
    (SITE / "wheels").mkdir()
    for name in PYODIDE_FILES:
        shutil.copy(cached(PYODIDE_URL + name), SITE / "pyodide" / name)
    shutil.copy(cached(IMGUI_BUNDLE_URL, IMGUI_BUNDLE_SHA256), SITE / "wheels")
    subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", str(SITE / "wheels")], cwd=ROOT, check=True
    )
    (SITE / "wheels" / ".gitignore").unlink(missing_ok=True)
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    wheel = SITE / "wheels" / f"railroads-{version}-py3-none-any.whl"
    sprites = set_aside_sprites(wheel, SITE / "sprites")
    if python_version().split(".")[:2] != [str(part) for part in sys.version_info[:2]]:
        raise RuntimeError(f"Build the site with Python {python_version()}, as the page runs")
    add_bytecode(wheel)
    shutil.copy(WEB / "menu.webp", SITE / "menu.webp")
    first = [*(SITE / "pyodide").iterdir(), *(SITE / "wheels").glob("*.whl"), SITE / "menu.webp"]
    load_bytes = str(sum(path.stat().st_size for path in first))
    for name in ("index.html", "painter.js", "snapshot.js", "snapshot_worker.js", "measure.py"):
        text = (WEB / name).read_text().replace("__VERSION__", version)
        text = text.replace("__LOAD_BYTES__", load_bytes)
        text = text.replace('"__SPRITES__"', json.dumps(sprites))
        text = text.replace('"__WORK__"', json.dumps(waiting_work()))
        (SITE / name).write_text(text)
    shutil.copytree(ROOT / "world", SITE / "world")
    (SITE / ".nojekyll").touch()
    size = sum(path.stat().st_size for path in SITE.rglob("*") if path.is_file())
    print(f"Built {SITE} ({size / 1e6:.1f} MB)")


if __name__ == "__main__":
    build()
