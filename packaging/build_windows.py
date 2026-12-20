"""Build Notera for Windows. Run from the project folder:
  python packaging/build_windows.py              -> dist/Notera.exe (one portable file) + dist/Notera-<ver>-windows.zip
  python packaging/build_windows.py --installer  -> dist/Notera/ (fast-starting folder) + dist/Notera-Setup-<ver>.exe (needs Inno Setup 6)
Code signing (optional): set NOTERA_SIGN_PFX to your .pfx certificate and NOTERA_SIGN_PASS to its password;
every .exe produced is then signed with signtool (from the Windows SDK) before packaging."""
import glob, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ver = re.search(r'APP_VERSION = "([^"]+)"', (ROOT / "app.py").read_text(encoding="utf-8")).group(1)
# standard-library modules code blocks commonly use, so they work even on a computer without Python installed
STDLIB = ["collections", "heapq", "bisect", "itertools", "functools", "math", "cmath", "re", "random", "string", "typing",
          "dataclasses", "json", "datetime", "calendar", "statistics", "fractions", "decimal", "operator", "copy", "time",
          "array", "queue", "enum", "abc", "unittest", "textwrap", "pprint", "csv", "sqlite3", "hashlib", "secrets",
          "uuid", "threading", "concurrent.futures", "asyncio", "contextlib", "io", "struct", "difflib", "graphlib", "doctest", "timeit"]
INSTALLER = "--installer" in sys.argv
args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir" if INSTALLER else "--onefile", "--windowed", "--name", "Notera",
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


def sign(path):
    pfx = os.environ.get("NOTERA_SIGN_PFX")
    if not pfx:
        return False
    tool = shutil.which("signtool") or next(iter(sorted(glob.glob(r"C:\Program Files (x86)\Windows Kits\10\bin\*\x64\signtool.exe"), reverse=True)), None)
    if not tool:
        sys.exit("NOTERA_SIGN_PFX is set but signtool.exe was not found (install the Windows SDK)")
    subprocess.check_call([tool, "sign", "/f", pfx, "/p", os.environ.get("NOTERA_SIGN_PASS", ""), "/fd", "SHA256",
                           "/tr", "http://timestamp.digicert.com", "/td", "SHA256", str(path)])
    return True


subprocess.check_call(args + [str(ROOT / "app.py")], cwd=ROOT)
if INSTALLER:
    sign(ROOT / "dist" / "Notera" / "Notera.exe")
    iscc = shutil.which("iscc") or next((p for p in (os.path.expandvars(r"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"),
           r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe", r"C:\Program Files\Inno Setup 6\ISCC.exe") if os.path.exists(p)), None)
    if not iscc:
        sys.exit("Built dist/Notera/. To make the installer, install Inno Setup 6 (jrsoftware.org) and run this again.")
    subprocess.check_call([iscc, "/DAppVersion=" + ver, str(ROOT / "packaging" / "notera.iss")])
    setup = ROOT / "dist" / ("Notera-Setup-%s.exe" % ver)
    sign(setup)
    print("built", setup)
    sys.exit(0)
sign(ROOT / "dist" / "Notera.exe")
z = ROOT / "dist" / ("Notera-%s-windows.zip" % ver)
with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
    zf.write(ROOT / "dist" / "Notera.exe", "Notera/Notera.exe")
    zf.writestr("Notera/README.txt", "Notera %s\n\nDouble-click Notera.exe to start. It opens in its own window.\n"
                "Your notes are kept in %%LOCALAPPDATA%%\\Notera on this computer.\n"
                "To stop Notera completely: More menu (three dots, bottom left) > About and quit > Quit Notera.\n" % ver)
print("built", ROOT / "dist" / "Notera.exe", "and", z)
