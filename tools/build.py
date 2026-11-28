"""Повне збирання локалізації в work/out з оригінальних файлів гри: шрифти, рядки, тексти меню.
Exe гри не змінюється."""
import sys, shutil, pathlib, subprocess
ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from paths import OUT, REPLACED, ADDED, built

TOOLS = ROOT / 'tools'


def run(script, *args):
    print(f'== {script} {" ".join(args)}')
    subprocess.run([sys.executable, str(TOOLS / script), *args], check=True, cwd=ROOT)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    for f in sorted((ROOT / 'data' / 'uk').glob('*.json')):
        run('check_batch.py', f.stem.split('-')[0])
    run('build_fonts.py')
    run('build_strings.py')
    run('build_menus.py')
    missing = [r for r in REPLACED + ADDED if not built(r).exists()]
    if missing:
        sys.exit('не зібрано: ' + ', '.join(missing))
    print('готово:', OUT)


if __name__ == '__main__':
    main()
