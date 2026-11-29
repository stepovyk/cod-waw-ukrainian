"""Переписує рядки LocalizeEntry у зоні T4 на місці, без зміни розміру зони й без змін поза прогонами записів.

Прогін записів – суцільна ділянка потоку: для кожного запису 8 байтів (покажчики значення й назви),
далі вбудовані рядки (значення, назва). У пам'яті (блок 4) рядки лежать впритул, заголовки – в іншому блоці.
Записи одного типу можна переставляти, а однакові значення зберігати раз (решта посилаються на перше).

Інші частини зони (меню тощо) можуть посилатися на рядки прогону за адресою. Такі рядки («якорі»)
лишаються на своїх адресах; ідентифікатори (A-Z, 0-9, _), на які посилаються кілька разів, ще й зі своїм вмістом.
Решта записів розкладається в проміжках між якорями так, щоб кожен проміжок заповнився точно;
залишок доповнюється в кінці рядків кодами кольору «^7» (невидимі) або пробілами.
Розмір прогону не змінюється, тож нічого після нього не зсувається.
"""
import collections, contextlib, io, itertools, pathlib, re, struct, sys, zlib

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import locwalk
from fftypes import header

INLINE = locwalk.INLINE
SAVE = locwalk.SAVE
BLOCK = 4
MASK = 0x1FFFFFFF
IDENT = re.compile(rb'[A-Z0-9_]+')


class Overflow(Exception):
    def __init__(self, message, need=0):
        super().__init__(message)
        self.need = need


def ptr(addr):
    return ((BLOCK << 29) | addr) + 1


def target(v):
    if v in (0, INLINE, SAVE) or (v - 1) >> 29 != BLOCK:
        return None
    return (v - 1) & MASK


def unzone(data):
    return data[:12], zlib.decompress(data[12:])


def picked_runs(raw):
    with contextlib.redirect_stdout(io.StringIO()):
        _, _, assets, _ = header(raw)
    expected = [n for t, n in ((t, len(list(g))) for t, g in itertools.groupby(assets)) if t == 23]
    runs = locwalk.runs_of(raw)
    picked = sorted(runs, key=len, reverse=True)[:len(expected)]
    if sorted(map(len, picked)) != sorted(expected):
        raise SystemExit(f'прогони записів не збігаються: {expected} / {[len(r) for r in runs]}')
    return sorted(picked, key=lambda r: r[0]['pos'])


def layout(run):
    """Відносні адреси вбудованих рядків прогону: [(адреса, 'v'|'n', запис)], розмір."""
    if any(e['vp'] == SAVE for e in run):
        raise SystemExit('прогін із записом SAVE не підтримується')
    out, mem = [], 0
    for e in run:
        if e['vp'] == INLINE:
            out.append((mem, 'v', e))
            mem += len(e['value']) + 1
        out.append((mem, 'n', e))
        mem += len(e['name']) + 1
    return out, mem


def foreign_targets(raw, runs):
    """Адреси в блоці 4, на які вказують дворди зони поза покажчиками самих записів, і скільки разів."""
    own = np.array(sorted(e['pos'] for run in runs for e in run), dtype=np.int64)
    found = []
    for k in range(4):
        n = (len(raw) - k) // 4
        v = np.frombuffer(raw, dtype='<u4', count=n, offset=k)
        w = v - np.uint32(1)
        m = ((w >> np.uint32(29)) == BLOCK) & (v != INLINE) & (v != SAVE)
        mine = own[(own - k) % 4 == 0]
        idx = (mine - k) // 4
        m[idx[idx < n]] = False
        found.append((w[m] & np.uint32(MASK)).astype(np.int64))
    t, c = np.unique(np.concatenate(found), return_counts=True)
    return t, c


def find_base(run, lay, ft):
    """Адреса прогону в пам'яті: за власними посиланнями записів (нічию розв'язують зовнішні посилання), інакше за чітким піком зовнішніх."""
    starts = np.array([r for r, _, _ in lay], dtype=np.int64)
    own = [target(e['vp']) for e in run if target(e['vp']) is not None]
    votes = collections.Counter()
    for t in own:
        for r in starts[starts <= t]:
            votes[t - int(r)] += 1
    t, _ = ft
    top = votes.most_common()
    if top and top[0][1] >= 2:
        tied = [b for b, n in top if n == top[0][1]]
        if len(tied) == 1:
            return tied[0]
        hits = sorted(((int(np.isin(b + starts, t).sum()), b) for b in tied), reverse=True)
        if hits[0][0] > hits[1][0]:
            return hits[0][1]
    lim = run[0]['pos']
    cnt = np.zeros(lim + 1, np.int32)
    for r in starts:
        b = t - r
        np.add.at(cnt, b[(b >= 0) & (b <= lim)], 1)
    order = np.argsort(cnt)[::-1]
    best, second = int(cnt[order[0]]), int(cnt[order[1]])
    if best >= 8 and best >= 3 * max(second, 1):
        return int(order[0])
    return None


def poisson_tail(lam, k):
    import math
    term = math.exp(-lam)
    total = term
    for i in range(1, k):
        term *= lam / i
        total += term
    return max(1.0 - total, 0.0)


def plan_run(run, base, table, hits_at, ft, earlier, name, force, share=True):
    lay, size = layout(run)
    known = base is not None
    hits = {}
    held_from = 2
    if known:
        starts = {base + r for r, _, _ in lay}
        t, c = ft
        inside = (t >= base) & (t < base + size)
        noise = sum(int(n) for a, n in zip(t[inside].tolist(), c[inside].tolist()) if a not in starts)
        lam = noise / max(size - len(starts), 1)
        anchor_from = 1
        while len(starts) * poisson_tail(lam, anchor_from) > 0.5:
            anchor_from += 1
        held_from = max(2, anchor_from)
        while len(starts) * poisson_tail(lam, held_from) > 0.05:
            held_from += 1
        for r, k, e in lay:
            h = hits_at.get(base + r, 0)
            if h >= anchor_from:
                hits[(id(e), k)] = (base + r, h)
    own_range = (base, base + size) if known else None

    items = []
    for e in run:
        it = {'e': e, 'name': e['name'].encode('ascii'), 'keep': None, 'pad': 0}
        t = target(e['vp'])
        if e['vp'] == 0:
            it['value'] = None
        elif t is not None and not (own_range and own_range[0] <= t < own_range[1]) and t not in earlier['old'] \
                and e['name'] not in force:
            it['value'] = None
            it['keep'] = e['vp']
        elif e['name'] in table:
            it['value'] = table[e['name']]
        elif t is not None:
            it['value'] = None
            it['keep'] = e['vp']
        else:
            it['value'] = e['value']
        av, an = hits.get((id(e), 'v')), hits.get((id(e), 'n'))
        if av and av[1] >= held_from and IDENT.fullmatch(e['value']):
            it['value'] = e['value']
        if av and an:
            slot = an[0] - av[0] - 1
            v = it['value']
            it['value'] = v + b' ' * (slot - len(v)) if len(v) <= slot else e['value']
        it['av'], it['an'] = av, an
        items.append(it)

    sources = dict(earlier['new'])
    seq = []
    cur = base if known else 0
    end = cur + size

    allowance = collections.Counter(it['value'] for it in items if it['value'] is not None and it['e']['vp'] != INLINE)

    def dup(it):
        return it['value'] is not None and it['value'] in sources and (share or allowance[it['value']] > 0)

    def cost(it, inline):
        return (len(it['value']) + 1 if inline else 0) + len(it['name']) + 1

    def place(it, inline):
        nonlocal cur
        it['inline'] = inline
        it['src'] = sources[it['value']] if (it['value'] is not None and not inline) else None
        if it['src'] is not None and not share:
            allowance[it['value']] -= 1
        if inline and known:
            sources.setdefault(it['value'], ('item', it))
        seq.append(it)
        cur += cost(it, inline)

    def pad(group, rest, where):
        if rest <= 0:
            return
        vals = [it for it in group if it['inline'] and it['value'] and not it['an']]
        if not vals and seq and not group:
            last = seq[-1]
            if last['inline'] and last['value'] and not last['an']:
                vals = [last]
        if not vals:
            raise Overflow(f'{name}: {rest} байтів перед {where} нічим заповнити')
        vals.sort(key=lambda it: -len(it['value']))
        pairs, odd = divmod(rest, 2)
        for i, it in enumerate(vals):
            it['pad'] += 2 * (pairs // len(vals) + (1 if i < pairs % len(vals) else 0))
        vals[0]['pad'] += odd

    if known:
        by_vaddr = {base + r: it for (r, k, e), it in zip(
            [(r, k, e) for r, k, e in lay], [None] * len(lay)) if k == 'v'}
        item_of = {id(it['e']): it for it in items}
        for r, k, e in lay:
            if k == 'v':
                by_vaddr[base + r] = item_of[id(e)]
        for it in items:
            t = target(it['e']['vp'])
            if it['an'] and it['keep'] is None and t is not None and t in by_vaddr:
                owner = by_vaddr[t]
                if owner['value'] is not None:
                    it['value'] = owner['value']
                    owner['early'] = True

    free = [it for it in items if not it['av'] and not it['an']]
    fixed = sorted((it for it in items if it['av'] or it['an']),
                   key=lambda it: it['av'][0] if it['av'] else it['an'][0])
    uniq = set(sources)
    left = collections.Counter(allowance)
    total_free = 0
    for it in free:
        total_free += len(it['name']) + 1
        v = it['value']
        if v is None:
            continue
        if v in uniq and (share or left[v] > 0):
            left[v] -= 1
        else:
            total_free += len(v) + 1
            uniq.add(v)
    space = size - sum(cost(it, it['av'] is not None or it['value'] is not None) for it in fixed)
    spare_left, space_left = max(space - total_free, 0), max(space, 1)
    tight = []

    def earliest(f):
        if f['av']:
            return f['av'][0]
        if f['value'] is None:
            return f['an'][0]
        shortest = min(len(f['value']), len(f['e']['value'])) if f['e']['vp'] == INLINE else len(f['value'])
        return f['an'][0] - shortest - 1

    for i, f in enumerate(fixed):
        nxt = fixed[i + 1] if i + 1 < len(fixed) else None
        forced = []
        if f['av']:
            start, inline = f['av'][0], True
            if not f['an'] and nxt and start + cost(f, True) > earliest(nxt) and f['value'] != f['e']['value']:
                tight.append((f['e']['name'], earliest(nxt) - start - len(f['name']) - 2, f['value'].decode('cp1251')))
                f['value'] = f['e']['value']
        elif f['value'] is None or dup(f):
            start, inline = f['an'][0], False
        elif any(it['value'] == f['value'] and cost(it, True) <= f['an'][0] - cur for it in free):
            src = next(it for it in free if it['value'] == f['value'] and cost(it, True) <= f['an'][0] - cur)
            free.remove(src)
            place(src, True)
            forced.append(src)
            start, inline = f['an'][0], False
        else:
            start, inline = f['an'][0] - len(f['value']) - 1, True
            if start < cur and f['e']['vp'] == INLINE and f['an'][0] - len(f['e']['value']) - 1 >= cur:
                tight.append((f['e']['name'], f['an'][0] - cur - 1, f['value'].decode('cp1251')))
                f['value'] = f['e']['value']
                start = f['an'][0] - len(f['value']) - 1
        if start < cur:
            prev = fixed[i - 1] if i else None
            raise Overflow(f'{name}: якір {f["e"]["name"]} не вміщається: старт {start}, зайнято до {cur}; '
                           f'попередній {prev and prev["e"]["name"]} av={prev and prev["av"]} an={prev and prev["an"]} '
                           f'v={prev and prev["value"]!r} en={prev and prev["e"]["value"]!r}; '
                           f'цей av={f["av"]} an={f["an"]} v={f["value"]!r} en={f["e"]["value"]!r}')
        gap = start - cur
        reserve = spare_left * gap // space_left
        group = forced
        for it in [it for it in free if it.get('early')]:
            inl = it['value'] is not None and not dup(it)
            if cost(it, inl) <= start - cur:
                free.remove(it)
                place(it, inl)
                group.append(it)
        while True:
            room = start - cur - reserve
            best, best_cost = None, 0
            for it in free:
                inl = it['value'] is not None and not dup(it)
                c = cost(it, inl)
                if best_cost < c <= room:
                    best, best_cost, best_inl = it, c, inl
            if best is None:
                break
            free.remove(best)
            place(best, best_inl)
            group.append(best)
        rest = start - cur
        if rest and not f['av'] and inline:
            f['pad'] += rest
        else:
            pad(group, rest, f['e']['name'])
            cur = start
        spare_left = max(spare_left - rest, 0)
        space_left = max(space_left - gap, 1)
        place(f, inline)
        cur += f['pad']

    group = []
    for it in sorted(free, key=lambda it: it['e']['pos']):
        place(it, it['value'] is not None and not dup(it))
        group.append(it)
    if cur > end:
        raise Overflow(f'{name}: бракує {cur - end} байтів', cur - end)
    pad(group, end - cur, 'кінцем прогону')

    mem = base if known else 0
    for it in seq:
        if it['inline']:
            it['value'] = it['value'] + b'^7' * (it['pad'] // 2) + b' ' * (it['pad'] % 2)
            it['vaddr'] = mem
            mem += len(it['value']) + 1
        it['naddr'] = mem
        mem += len(it['name']) + 1
        if it['av']:
            assert it['vaddr'] == it['av'][0], (name, it['e']['name'])
        if it['an']:
            assert it['naddr'] == it['an'][0], (name, it['e']['name'])
    assert mem == end, (name, mem, end)

    out = bytearray()
    for it in seq:
        if it['keep'] is not None:
            vp = it['keep']
        elif it['inline']:
            vp = INLINE
        elif it['value'] is None:
            vp = 0
        else:
            kind, s = it['src']
            vp = ptr(s['vaddr'] if kind == 'item' else s)
        out += struct.pack('<II', vp, INLINE)
        if it['inline']:
            out += it['value'] + b'\0'
        out += it['name'] + b'\0'

    new_sources = {}
    if known:
        for it in seq:
            if it['inline']:
                new_sources.setdefault(it['value'], ('addr', it['vaddr']))
        for r, k, e in lay:
            earlier['old'].add(base + r)
    kept = [it['e']['name'] for it in items if it['keep'] is not None]
    if kept:
        raise SystemExit(f'{name}: посилання на рядки поза прогоном лишилися б без перевірки: {kept[:5]}')
    held = [it['e']['name'] for it in items if it['av'] and it['av'][1] >= held_from and IDENT.fullmatch(it['e']['value']) and it['e']['name'] in table
            and table[it['e']['name']] != it['e']['value']]
    padded = sum(it['pad'] for it in seq)
    return bytes(out), new_sources, {'run': name, 'base': base, 'anchors': len(hits),
                                     'held': held, 'padded': padded, 'tight': tight, 'held_from': held_from}


def relink(raw, table, zone='', force=frozenset(), share=True):
    """raw – розпакована зона; table – назва -> нове значення (байти в кодуванні гри). Повертає (зона, звіт)."""
    raw = bytearray(raw)
    runs = picked_runs(bytes(raw))
    ft = foreign_targets(bytes(raw), runs)
    hits_at = dict(zip(ft[0].tolist(), ft[1].tolist()))
    earlier = {'new': {}, 'old': set()}
    report = []
    for i, run in enumerate(runs):
        lay, _ = layout(run)
        base = find_base(run, lay, ft)
        out, new_sources, rep = plan_run(run, base, table, hits_at, ft, earlier, f'{zone} прогін {i} ({len(run)})', force, share)
        start, stop = run[0]['pos'], run[-1]['end']
        assert len(out) == stop - start
        raw[start:stop] = out
        for v, s in new_sources.items():
            earlier['new'].setdefault(v, s)
        report.append(rep)
    return bytes(raw), report


def need(raw, table):
    """Скільки байтів бракує в кожному прогоні (0 – вміщається) без розкладання: для оцінки скорочень."""
    runs = picked_runs(raw)
    ft = foreign_targets(raw, runs)
    hits_at = dict(zip(ft[0].tolist(), ft[1].tolist()))
    out = []
    for run in runs:
        lay, size = layout(run)
        base = find_base(run, lay, ft)
        budget = sum(len(e['value']) + 1 for e in run if e['vp'] == INLINE)
        seen, total = set(), 0
        for e in run:
            if e['vp'] == 0:
                continue
            v = table.get(e['name'], e['value'])
            if v is None:
                continue
            if base is None or v not in seen:
                total += len(v) + 1
                seen.add(v)
        out.append((len(run), base, budget, total))
    return out


def strip(v):
    while True:
        w = v.rstrip(b' ')
        if w.endswith(b'^7'):
            w = w[:-2]
        if w == v:
            return v
        v = w


def verify(old_raw, new_raw, table, report):
    """Повторний розбір: ті самі прогони й назви, значення – переклад (без пробілів у кінці),
    поза прогонами жоден байт не змінився. Повертає список проблем."""
    problems = []
    old_runs, new_runs = picked_runs(old_raw), picked_runs(new_raw)
    if [(r[0]['pos'], r[-1]['end'], len(r)) for r in old_runs] != [(r[0]['pos'], r[-1]['end'], len(r)) for r in new_runs]:
        return ['прогони змінилися']
    inside = np.zeros(len(old_raw), bool)
    for r in old_runs:
        inside[r[0]['pos']:r[-1]['end']] = True
    diff = (np.frombuffer(old_raw, np.uint8) != np.frombuffer(new_raw, np.uint8)) & ~inside
    if diff.any():
        problems.append(f'змінено {int(diff.sum())} байтів поза прогонами')
    skip = {n for rep in report for n in rep['held']}
    ft = foreign_targets(new_raw, new_runs)
    strings = {}
    bases = []
    for run in new_runs:
        lay, size = layout(run)
        base = find_base(run, lay, ft)
        bases.append(base)
        if base is not None:
            for r, k, e in lay:
                strings[base + r] = e['value'] if k == 'v' else e['name'].encode()
    for run, base in zip(new_runs, bases):
        for e in run:
            if e['vp'] == 0 or e['name'] in skip or e['name'] not in table:
                continue
            if e['vp'] == INLINE:
                got = e['value']
            else:
                got = strings.get(target(e['vp']))
            if got is None or strip(got) != strip(table[e['name']]):
                problems.append(f'{e["name"]}: {got!r}')
    return problems


def text_length(raw):
    """Сумарна довжина значень усіх записів так, як їх бачить гра (спільні рядки – для кожного запису)."""
    runs = picked_runs(raw)
    ft = foreign_targets(raw, runs)
    strings, total = {}, 0
    for run in runs:
        lay, _ = layout(run)
        base = find_base(run, lay, ft)
        if base is not None:
            for r, k, e in lay:
                if k == 'v':
                    strings[base + r] = e['value']
    for run in runs:
        for e in run:
            if e['vp'] == 0:
                continue
            v = e['value'] if e['vp'] == INLINE else strings.get(target(e['vp']))
            if v is None:
                raise SystemExit(f'{e["name"]}: значення поза відомими прогонами')
            total += len(v)
    return total
