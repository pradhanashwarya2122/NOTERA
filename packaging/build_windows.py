"""Build Notera.exe (one file, no console window). Run from the project folder:  python packaging/build_windows.py
Output: dist/Notera.exe, plus dist/Notera-<version>-windows.zip ready to upload."""
import re, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ver = re.search(r'APP_VERSION = "([^"]+)"', (ROOT / "app.py").read_text(encoding="utf-8")).group(1)
# standard-library modules code blocks commonly use, so they work even on a computer without Python installed
STDLIB = ["collections", "heapq", "bisect", "itertools", "functools", "math", "cmath", "re", "random", "string", "typing",
          "dataclasses", "json", "datetime", "calendar", "statistics", "fractions", "decimal", "operator", "copy", "time",
          "array", "queue", "enum", "abc", "unittest", "textwrap", "pprint", "csv", "sqlite3", "hashlib", "secrets",
          "uuid", "threading", "concurrent.futures", "asyncio", "contextlib", "io", "struct", "difflib", "graphlib", "doctest", "timeit"]
args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed", "--name", "Notera",
        "--icon", str(ROOT / "static" / "notera.ico"),
        "--add-data", "%s;static" % (ROOT / "static"),
        "--add-data", "%s;." % (ROOT / "network_config.json"),
        "--version-file", str(ROOT / "packaging" / "version_info.txt"),
        "--distpath", str(ROOT / "dist"), "--workpath", str(ROOT / "build"), "--specpath", str(ROOT / "build")]
for m in STDLIB:
    args += ["--hidden-import", m]
(ROOT / "packaging" / "version_info.txt").write_text("""VSVersionInfo(
  ffi=FixedFileInfo(filevers=(%(t)s,0), prodvers=(%(t)s,0)),
  kids=[StringFileInfo([StringTable('040904B0', [StringStruct('CompanyName','Notera'),StringStruct('FileDescription','Notera notes'),
    StringStruct('FileVersion','%(v)s'),StringStruct('ProductName','Notera'),StringStruct('ProductVersion','%(v)s'),
    StringStruct('OriginalFilename','Notera.exe')])]), VarFileInfo([VarStruct('Translation',[1033,1200])])])
""" % {"t": ",".join(ver.split(".")), "v": ver}, encoding="utf-8")
subprocess.check_call(args + [str(ROOT / "app.py")], cwd=ROOT)
z = ROOT / "dist" / ("Notera-%s-windows.zip" % ver)
with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
    zf.write(ROOT / "dist" / "Notera.exe", "Notera/Notera.exe")
    zf.writestr("Notera/README.txt", "Notera %s\n\nDouble-click Notera.exe to start. It opens in its own window.\n"
                "Your notes are kept in %%LOCALAPPDATA%%\\Notera on this computer.\n"
                "To stop Notera completely: More menu (three dots, bottom left) > About and quit > Quit Notera.\n" % ver)
print("built", ROOT / "dist" / "Notera.exe", "and", z)
