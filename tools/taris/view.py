"""Make a separate KJK resource view. The existing mod view stays read-only."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

def view(source, maps, cache):
    source = source.resolve(strict=True)
    maps = maps.resolve(strict=True)
    override = next(p for p in source.iterdir() if p.name.lower() == "override")
    deployed = {p.name.lower(): p for p in override.iterdir()}
    extras = []
    for file in sorted(maps.glob("lts_*.tpc")):
        stem = file.stem.rsplit("_",1)[0]
        if stem+".tpc" not in deployed and stem+".tga" not in deployed:
            continue
        if any(file.stem+ext in deployed for ext in [".tpc",".tga",".txi"]):
            continue
        extras.append(file)
    fingerprint = maps.parent / "palette.json"
    if fingerprint.exists():
        matches = json.loads(fingerprint.read_text())
        for stem, expected in matches.items():
            original = deployed.get(stem+".tpc")
            if original and hashlib.sha256(original.read_bytes()).hexdigest() == expected:
                continue
            extras = [file for file in extras if file.stem.rsplit("_",1)[0]!=stem]
    if not extras:
        return source
    folders = ("modules","movies")
    top = [p for p in source.iterdir() if p!=override and p.name not in folders]
    links = [(p.name,str(p)) for p in top]
    links += [(folder+"/"+p.name,str(p)) for folder in folders for p in (source/folder).iterdir()]
    links += [("override/"+p.name,str(p)) for p in [*deployed.values(), *extras]]
    ident = hashlib.sha256(json.dumps(sorted(links)).encode()).hexdigest()[:22]
    cache.mkdir(exist_ok=True,parents=True,mode=0o700)
    target = cache / ident
    if not target.exists():
        temp = Path(tempfile.mkdtemp(prefix=".stage-",dir=cache))
        for folder in ("modules","movies","override"):
            (temp/folder).mkdir()
        for path, origin in links:
            (temp/path).symlink_to(origin)
        try:
            temp.rename(target)
        except OSError:
            if not target.is_dir():
                raise
    return target

if __name__=="__main__":
    print(view(*map(Path,sys.argv[1:4])))
