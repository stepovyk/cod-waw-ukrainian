"""Застосовує правки перекладу з JSON {ключ: новий текст} до data/uk/*.json (ключ шукається в усіх партіях)."""
import json, sys, pathlib

ROOT = pathlib.Path(__file__).parent.parent


def apply(edits):
    files = sorted((ROOT / 'data' / 'uk').glob('*.json'))
    left = dict(edits)
    for f in files:
        text = f.read_bytes().decode('utf-8')
        data = json.loads(text)
        eol = '\r\n' if '\r\n' in text else '\n'
        hit = {k: v for k, v in left.items() if k in data}
        if not hit:
            continue
        data.update(hit)
        f.write_bytes(json.dumps(data, ensure_ascii=False, indent=1).replace('\n', eol).encode('utf-8'))
        for k in hit:
            del left[k]
    if left:
        raise SystemExit(f'не знайдено ключів: {sorted(left)[:10]}')
    return len(edits)


if __name__ == '__main__':
    print('змінено', apply(json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))))
