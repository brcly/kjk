"""Join art packs of different areas into one folder.

Each pack holds the areas that its own builder made. Textures are stored by
their contents, so areas that share a texture share its file.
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
            if name in modules:
                parser.error(f'Two packs hold {name}')
            modules[name] = index
        for folder in ('rooms', 'textures'):
            shutil.copytree(pack / folder, args.out / folder, dirs_exist_ok=True)
    (args.out / 'pack.json').write_text(json.dumps(dict(version=1, modules=modules), indent=1) + '\n')


if __name__ == '__main__':
    main()
