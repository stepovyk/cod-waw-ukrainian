"""Українські рядки – прямо в архівах гри, на місці англійських (tools/relink.py).

Exe гри не змінюється, власних архівів немає: переклад працює з будь-якою збіркою 1.7
(Steam, диск, CB Launcher, Plutonium). patch.ff лишається оригінальним: Plutonium звіряє його
з версією Steam. У зонах мультиплеєра однакові переклади не об'єднуються понад оригінал,
тож сумарна довжина текстів не перевищує англійську: інакше гра не завантажує карту
мультиплеєра. Кожна зона після переписування розбирається заново й звіряється з перекладом;
поза рядками записів жоден байт не змінюється.
Звіт (доповнення пробілами, рядки, що лишилися оригінальними) – work/relink_report.json.
"""
import collections, glob, json, pathlib, sys, zlib

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import relink
from paths import OUT, PROTECTED_ZONES, TEXT_BUDGET_ZONES, original

# посилання на рядок поза записами, оригінальний текст якого відомий і перекладений (див. data/batches)
FORCE_INLINE = frozenset({'ZOMBIE_WEAPON_MOSIN_B_200'})


def encode(text, key):
    try:
        return text.encode('cp1251')
    except UnicodeEncodeError as e:
        raise SystemExit(f'{key}: символ поза шрифтом: {e}')


def tables():
    src, uk = {}, {}
    for f in sorted(glob.glob(str(ROOT / 'data/batches/*.json'))):
        src.update(json.loads(pathlib.Path(f).read_text(encoding='utf-8')))
    for f in sorted(glob.glob(str(ROOT / 'data/uk/*.json'))):
        uk.update(json.loads(pathlib.Path(f).read_text(encoding='utf-8')))
    missing = set(src) - set(uk)
    if missing:
        raise SystemExit(f'бракує перекладів: {sorted(missing)[:10]}')
    out = collections.defaultdict(dict)
    for key, item in src.items():
        for zone in item['zones']:
            out[zone][key.split('@')[0]] = encode(uk[key], key)
    return out


def source(zone):
    built = OUT / f'{zone}.ff'
    return built if built.exists() else original(f'zone/english/{zone}.ff')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report = {}
    for zone, table in sorted(tables().items()):
        if zone in PROTECTED_ZONES:
            continue
        data = source(zone).read_bytes()
        head, raw = relink.unzone(data)
        try:
            new, rep = relink.relink(raw, table, zone, FORCE_INLINE, share=zone not in TEXT_BUDGET_ZONES)
        except relink.Overflow as e:
            raise SystemExit(f'{e}: скоротіть переклад рядків цієї зони')
        problems = relink.verify(raw, new, table, rep)
        if problems:
            raise SystemExit(f'{zone}: {problems[:5]}')
        if zone in TEXT_BUDGET_ZONES:
            over = relink.text_length(new) - relink.text_length(raw)
            if over > 0:
                raise SystemExit(f'{zone}: текст довший за англійський на {over} байтів, а мультиплеєр тоді ламається: скоротіть переклад')
        (OUT / f'{zone}.ff').write_bytes(head + zlib.compress(new, 9))
        report[zone] = rep
        print(f'{zone}: ' + ', '.join(f"{r['padded']} байтів запасу" for r in rep))
    (ROOT / 'work' / 'relink_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')

    eol = b'\r\n' if b'\r\n' in original('localization.txt').read_bytes() else b'\n'
    text = (ROOT / 'data/localization_uk.txt').read_text(encoding='utf-8').replace('\r\n', '\n')
    (OUT / 'localization.txt').write_bytes(encode(text, 'localization.txt').replace(b'\n', eol))


if __name__ == '__main__':
    main()
