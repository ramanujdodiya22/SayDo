"""Bundle attribution for the resolved Rust dependencies alongside the preview."""
import json
import subprocess
from pathlib import Path
packages = json.loads(subprocess.check_output(['cargo','metadata','--locked','--format-version','1','--filter-platform','x86_64-pc-windows-msvc']))['packages']
with Path('package/THIRD-PARTY.txt').open('w',encoding='utf8') as out:
    for p in sorted(packages,key=lambda pkg:pkg['name']):
        if not p['source']:
            continue
        print(p['name'], p['version'], p['license'],p.get('repository'),file=out)
        folder=Path(p['manifest_path']).parent
        for file in sorted(folder.iterdir()):
            if file.is_file() and file.name.upper().startswith(('LICENSE','COPYING','NOTICE')):
                print(file.read_text(encoding='utf8',errors='replace'),file=out)
