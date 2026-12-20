"""Downloads the two ECI press profiles the check press_fogra.py measures cmyk.py against, next to this file.
ECI's licence lets anyone use and embed them but not redistribute them, so they are not kept in git.
Run:  py tests/fixtures/press/fetch.py     (needs a network; standard library only)"""
import io, pathlib, urllib.request, zipfile

HERE = pathlib.Path(__file__).resolve().parent
FILES = {"https://www.eci.org/lib/exe/pso-coated_v3.zip": "PSOcoated_v3.icc",
         "https://www.eci.org/lib/exe/pso-uncoated_v3_fogra52.zip": "PSOuncoated_v3_FOGRA52.icc"}

for url, want in FILES.items():
    if (HERE / want).exists():
        print("have", want)
        continue
    with urllib.request.urlopen(url, timeout=60) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))
    name = next(n for n in z.namelist() if n.endswith(want) and "__MACOSX" not in n)
    (HERE / want).write_bytes(z.read(name))
    print("saved", want)
