"""Join art packs of different areas into one folder.

Each pack holds the areas or rooms that its own builder made. Two packs may
hold different rooms of one area. Textures are stored by their contents, so
areas that share a texture share its file.
"""
import argparse
import json
import shutil
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packs', type=Path, nargs='+')
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f'{args.out} already exists')
    modules = {}
    for pack in args.packs:
        made = json.loads((pack / 'pack.json').read_text())
        for name, index in made['modules'].items():
            whole = modules.setdefault(name, dict(rooms={}, textures={}, finishes={}))
            twice = [key for part in ('rooms', 'finishes') for key in index[part] if key in whole[part]]
            if twice:
                parser.error(f'Two packs hold {name}: {", ".join(sorted(set(twice)))}')
            # The first pack's version of a shared texture stays.
            for key, blob in index['textures'].items():
                if whole['textures'].setdefault(key, blob) != blob:
                    print(f'{key} differs, and {args.packs[0]} keeps its own', flush=True)
            for part in ('rooms', 'finishes'):
                whole[part].update(index[part])
        for folder in ('rooms', 'textures'):
            shutil.copytree(pack / folder, args.out / folder, dirs_exist_ok=True)
    (args.out / 'pack.json').write_text(json.dumps(dict(version=1, modules=modules), indent=1) + '\n')


if __name__ == '__main__':
    main()
