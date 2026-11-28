import importlib.util
import zipfile
from pathlib import Path

BUILD_SITE = Path(__file__).resolve().parents[1] / "web" / "build_site.py"


def build_site():
    spec = importlib.util.spec_from_file_location("build_site", BUILD_SITE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def wheel_with(path: Path, names: list[str]) -> None:
    record = "".join(f"{name},sha256=x,1\n" for name in names)
    with zipfile.ZipFile(path, "w") as wheel:
        for name in names:
            wheel.writestr(name, name)
        wheel.writestr("railroads-1.0.dist-info/RECORD", record)


def test_the_zipped_sprites_leave_the_web_wheel_for_a_folder_of_their_own(tmp_path: Path) -> None:
    wheel = tmp_path / "railroads-1.0-py3-none-any.whl"
    pixel = "railroads/ui/pixel/"
    wheel_with(
        wheel, [f"{pixel}sprites@12x.zip", f"{pixel}sprites@3x.zip", f"{pixel}sprites@4x.png"]
    )

    names = build_site().set_aside_sprites(wheel, tmp_path / "sprites")

    with zipfile.ZipFile(wheel) as slim:
        kept = slim.namelist()
        record = slim.read("railroads-1.0.dist-info/RECORD").decode()
    assert names == ["sprites@3x.zip", "sprites@12x.zip"]
    assert kept == [f"{pixel}sprites@4x.png", "railroads-1.0.dist-info/RECORD"]
    assert ".zip" not in record
    assert (tmp_path / "sprites" / "sprites@12x.zip").read_text() == f"{pixel}sprites@12x.zip"
