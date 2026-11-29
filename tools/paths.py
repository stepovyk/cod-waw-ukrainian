"""Спільні шляхи: гра, оригінали (резервні копії), результат збирання, змінювані файли."""
import glob, json, os, pathlib

ROOT = pathlib.Path(__file__).parent.parent
GAME = pathlib.Path(os.environ.get('WAW_GAME', r'C:\DEO\Other\Call of Duty\waw_game_files'))
BACKUP = ROOT / 'backup'   # оригінали змінених файлів гри (до встановлення)
OUT = ROOT / 'work' / 'out'

FONT_ZONES = ['code_post_gfx', 'localized_code_post_gfx_mp']
MENU_ZONES = ['ui', 'common', 'ui_mp', 'common_mp']
PROTECTED_ZONES = {'patch'}
TEXT_BUDGET_ZONES = {'localized_code_post_gfx_mp', 'localized_common_mp'}


def string_zones():
    """Зони, у яких є рядки для перекладу (з data/batches), крім тих, що Plutonium звіряє з оригіналом."""
    zones = set()
    for f in glob.glob(str(ROOT / 'data' / 'batches' / '*.json')):
        for item in json.loads(pathlib.Path(f).read_text(encoding='utf-8')).values():
            zones.update(item['zones'])
    return sorted(zones - PROTECTED_ZONES)


# змінювані файли гри (шлях відносно теки гри)
REPLACED = ['localization.txt'] + [f'zone/english/{z}.ff'
                                   for z in sorted(set(string_zones()) | set(FONT_ZONES) | set(MENU_ZONES))]
# нові файли (у грі їх не було)
ADDED = ['main/localized_english_iw07.iwd']
LEGACY = sorted((ROOT / 'data' / 'legacy').glob('*.rec'))


def original(rel):
    """Оригінальний файл гри: з резервної копії, якщо локалізацію вже встановлено."""
    b = BACKUP / rel
    return b if b.exists() else GAME / rel


def built(rel):
    return OUT / pathlib.PurePosixPath(rel).name
