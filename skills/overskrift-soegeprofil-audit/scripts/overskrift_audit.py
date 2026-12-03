#!/usr/bin/env python3
"""Deterministisk lint og stoejanalyse af Overskrift-soegeprofiler."""
import argparse, html, json, math, re, sys
from collections import Counter, defaultdict

# ---------- parsing ----------

def scan(s):
    """Split en soegestreng i topniveau-udtryk."""
    exprs, i, n = [], 0, len(s)
    while i < n:
        if s[i].isspace():
            i += 1
            continue
        prefix = ''
        if s[i] in '+-':
            prefix = s[i]
            i += 1
            if i >= n or s[i].isspace():
                exprs.append({'raw': prefix, 'prefix': prefix, 'kind': 'dangling'})
                continue
        if s[i] == '(':
            depth, j = 0, i
            while j < n:
                c = s[j]
                if c == '"':
                    j += 1
                    while j < n and s[j] != '"':
                        j += 1
                elif c == '(':
                    depth += 1
                elif c == ')':
                    depth -= 1
                    if depth == 0:
                        j += 1
                        break
                j += 1
            raw = s[i:j]
            inner = raw[1:-1] if raw.endswith(')') else raw[1:]
            i = j
            exprs.append({'raw': prefix + raw, 'prefix': prefix, 'kind': 'group',
                          'terms': scan(inner)})
        elif s[i] == '"':
            j = i + 1
            while j < n and s[j] != '"':
                j += 1
            text = s[i + 1:j]
            i = min(j + 1, n)
            prox = None
            m = re.match(r'~(\d+)', s[i:])
            if m:
                prox = int(m.group(1))
                i += m.end()
            exprs.append({'raw': prefix + '"' + text + '"' + (('~%d' % prox) if prox else ''),
                          'prefix': prefix, 'kind': 'phrase', 'text': text, 'prox': prox})
        else:
            j = i
            while j < n and not s[j].isspace() and s[j] not in '()':
                j += 1
            exprs.append({'raw': prefix + s[i:j], 'prefix': prefix, 'kind': 'word', 'text': s[i:j]})
            i = j
    return exprs

# ---------- lint ----------

def _e(kode, besked):
    return {'niveau': 'FEJL', 'kode': kode, 'besked': besked}


def _w(kode, besked):
    return {'niveau': 'ADVARSEL', 'kode': kode, 'besked': besked}


def lint(s):
    out = []
    if s.count('"') % 2:
        out.append(_e('ubalancerede_anfoerselstegn',
                      'Ulige antal anfoerselstegn (%d). Frasen lukkes aldrig.' % s.count('"')))
    depth, i = 0, 0
    while i < len(s):
        c = s[i]
        if c == '"':
            i += 1
            while i < len(s) and s[i] != '"':
                i += 1
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth < 0:
                out.append(_e('ubalancerede_parenteser',
                              'Lukkeparentes uden matchende aabning ved position %d.' % i))
                depth = 0
        i += 1
    if depth > 0:
        out.append(_e('ubalancerede_parenteser', '%d aaben(ne) parentes(er) mangler lukning.' % depth))
    for m in re.finditer(r'"([^"]*)"', s):
        inner = m.group(1)
        if '*' in inner:
            out.append(_e('wildcard_i_frase',
                          'Wildcard inde i frasen "%s". * virker ikke i anfoerselstegn.' % inner))
        for om in re.finditer(r'(?:^|\s)([+-])\S', inner):
            out.append(_e('operator_i_frase',
                          'Operatoren "%s" virker ikke inde i frasen "%s".' % (om.group(1), inner)))
    outside = re.sub(r'"[^"]*"', lambda m: ' ' * len(m.group(0)), s)
    for tm in re.finditer(r'\S+', outside):
        core = tm.group(0).strip('()').lstrip('+-')
        if '*' in core:
            if core == '*':
                out.append(_e('tomt_wildcard', 'Et enkeltstaaende * er ikke en gyldig term.'))
            elif core.count('*') > 1 or not core.endswith('*'):
                out.append(_e('wildcard_placering',
                              'Wildcard skal staa sidst i termen. Fandt "%s".' % tm.group(0)))
    for m in re.finditer(r'(?:^|\s)([+-])(?:\s|$)', s):
        out.append(_e('operator_uden_term',
                      'Et "%s" efterfulgt af mellemrum har ingen effekt.' % m.group(1)))

    tops = scan(s)
    seen = set()
    for e in tops:
        k = e.get('raw', '').lower()
        if k in seen:
            out.append(_w('dublet', 'Termen %s optraeder flere gange.' % e['raw']))
        seen.add(k)
    plain = [e for e in tops if e['kind'] == 'word' and not e['prefix']]
    stems = [e['text'].rstrip('*').lower() for e in plain if e['text'].endswith('*')]
    for e in plain:
        t = e['text'].lower()
        if t.endswith('*'):
            continue
        for st in stems:
            if st and t.startswith(st):
                out.append(_w('overfloedig_term',
                              'Termen %s daekkes allerede af %s*.' % (e['text'], st)))
                break
    for st in set(stems):
        if len(st) <= 3:
            out.append(_w('kort_wildcard',
                          'Wildcard-stammen "%s*" er kort og kan give bred stoej.' % st))
    if s != s.strip():
        out.append(_w('whitespace', 'Soegestrengen har foranstillet eller efterfoelgende mellemrum.'))
    if any(e['prefix'] == '+' for e in tops) and any(e['prefix'] == '' for e in tops):
        out.append(_w('blandet_operator',
                      'Et + paa topniveau goer termen til krav for hele soegningen, saa de frie '
                      'OR-termer udvider ikke resultatsaettet. Maal det empirisk foer du kalder '
                      'det en fejl. Gaelder ikke plus inde i en gruppe.'))
    return out

# ---------- raadata ----------

TAGRX = re.compile(r'<[^>]+>')
MARKRX = re.compile(r'<mark>(.*?)</mark>', re.I | re.S)


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(TAGRX.sub('', s or ''))).strip()


def marks_of(*fields):
    out, seen = [], set()
    for f in fields:
        for m in MARKRX.findall(f or ''):
            t = clean(m)
            if t and t.lower() not in seen:
                seen.add(t.lower())
                out.append(t)
    return out


def load_posts(paths):
    """Laes et eller flere raa get_media_hits-svar. Dubletter fjernes paa url."""
    posts, seen, meta = [], set(), []
    for p in paths:
        with open(p, encoding='utf-8') as fh:
            data = json.load(fh)
        q = (data.get('_meta') or {}).get('query') or {}
        c = (data.get('_meta') or {}).get('counts') or {}
        meta.append({'fil': p, 'searchterm': q.get('searchterm'), 'total': c.get('total')})
        for post in data.get('posts', []):
            u = post.get('item_url') or ''
            if u and u in seen:
                continue
            seen.add(u)
            posts.append(post)
    return posts, meta


def post_text(p):
    return ' '.join(clean(p.get(k)) for k in ('item_title', 'item_desc', 'item_summary'))


def prepare(paths, out, snippet):
    posts, meta = load_posts(paths)
    rows = []
    for p in posts:
        g = p.get('groupkey') or ''
        src = 'LinkedIn' if g == 'linkedin' else clean(p.get('title'))
        rows.append({
            'i': len(rows) + 1,
            't': clean(p.get('item_title')),
            'm': marks_of(p.get('item_title'), p.get('item_summary'), p.get('item_desc')),
            's': src or g or 'ukendt',
            'g': g,
            'd': (p.get('pubdate') or '')[:10],
            'u': p.get('item_url') or '',
            'x': clean(p.get('item_desc'))[:snippet],
            'rel': None,
        })
    with open(out, 'w', encoding='utf-8') as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    return {'kilder': meta, 'unikke_hits': len(rows), 'ud': out}

# ---------- ekspansioner ----------

TAIL = r'[\w\-]'
VOWELS = set('aeiouyæøåàáâãäèéêëìíîïòóôõöùúûü')


def id_candidate(tok, stem):
    """Ser formen ud som en tilfaeldig tegnfoelge fra et forkortet link.
    Kun en indikation, aldrig en dom. Bekraeft altid manuelt paa konteksten
    foer en form kaldes stoej i rapporten."""
    tail = tok[len(stem):]
    if len(tail) < 4:
        return False
    if is_slug(tok):
        return False
    letters = [c for c in tail if c.isalpha()]
    if any(c.isdigit() for c in tail) and letters:
        return True
    switches = sum(1 for a, b in zip(letters, letters[1:]) if a.isupper() != b.isupper())
    if switches >= 2:
        return True
    v = sum(c.lower() in VOWELS for c in tail)
    return len(tail) >= 5 and v / len(tail) < 0.15


def is_slug(tok):
    """Lang form med flere bindestreger eller understreger: typisk en url-stump."""
    return len(tok) >= 15 and (tok.count('-') + tok.count('_')) >= 2


def _flatten(exprs, prefix='', grp=None):
    """Fold grupper ud til enkeltudtryk. Husk baade operatoren og hvilken gruppe
    udtrykket sad i, for et + inde i en gruppe er kun et krav inden for den
    gruppe, ikke for hele soegningen."""
    out = []
    for e in exprs:
        pre = e.get('prefix') or prefix
        if e['kind'] == 'group':
            out.extend(_flatten(e.get('terms', []), pre,
                                grp or {'raw': e.get('raw'), 'prefix': e.get('prefix') or ''}))
        elif e['kind'] in ('word', 'phrase'):
            out.append((pre, e, grp))
    return out


def probe_regex(e):
    """Regex der ogsaa fanger laengere former end udtrykket selv,
    saa boejninger og sammenskrivninger bliver synlige."""
    if e['kind'] == 'word':
        stem = e['text'].rstrip('*')
        return re.compile(r'\b' + re.escape(stem) + TAIL + '*', re.I | re.U), stem
    ws = [w for w in re.split(r'\W+', e.get('text', '')) if w]
    if not ws:
        return None, ''
    pat = r'\b' + r'\W+'.join(re.escape(w) for w in ws) + TAIL + '*'
    return re.compile(pat, re.I | re.U), ' '.join(ws)


def expansions(term, posts):
    tops = [x for x in scan(term) if x['kind'] != 'dangling']
    flat = _flatten(tops)
    texts = []
    for p in posts:
        texts.append((post_text(p) + ' ' + (p.get('item_url') or ''), p))
    res = []
    cand_posts, pos_posts = {}, {}
    for pre, e, grp in flat:
        rx, stem = probe_regex(e)
        if rx is None:
            continue
        wild = e['kind'] == 'word' and e['text'].endswith('*')
        forms, only, cands = {}, Counter(), set()
        hit_posts = set()
        for n, (txt, p) in enumerate(texts):
            found = {}
            for m in rx.finditer(txt):
                found.setdefault(m.group(0).lower(), m.group(0))
            if not found:
                continue
            hit_posts.add(n)
            for low, orig in found.items():
                d = forms.setdefault(low, {'vis': orig, 'posts': set()})
                d['posts'].add(n)
            if len(found) == 1:
                only[list(found)[0]] += 1
        rows = []
        for low, d in sorted(forms.items(), key=lambda kv: -len(kv[1]['posts'])):
            exact = low == stem.lower() or low.replace(' ', '') == stem.lower().replace(' ', '')
            daekket = wild or exact
            slug = is_slug(low)
            cand = wild and not exact and not slug and id_candidate(low, stem.lower())
            if cand:
                cands |= d['posts']
            rows.append({'form': d['vis'], 'posts': len(d['posts']), 'eneste': only.get(low, 0),
                         'daekket': daekket, 'kandidat': cand, 'slug': slug})
        if pre != '-':
            for n in hit_posts:
                pos_posts.setdefault(n, set())
            for low, d in forms.items():
                for n in d['posts']:
                    pos_posts.setdefault(n, set()).add((e['raw'], low))
            for n in cands:
                cand_posts.setdefault(n, set())
        res.append({'udtryk': ('-' if pre == '-' else '') + e['raw'].lstrip('+-'),
                    'operator': pre or 'or', 'egen': e.get('prefix') or '',
                    'gruppe': grp, 'wildcard': wild,
                    'kind': e['kind'], 'posts': len(hit_posts), 'former': rows})
    # posts der udelukkende hviler paa gennemsynskandidater
    kun_kandidat = []
    for n, pairs in pos_posts.items():
        if not pairs:
            continue
        ok = False
        for raw, low in pairs:
            for r in res:
                if r['udtryk'].lstrip('-') == raw.lstrip('+-'):
                    for f in r['former']:
                        if f['form'].lower() == low and not f['kandidat']:
                            ok = True
        if not ok:
            kun_kandidat.append(n)
    return res, sorted(kun_kandidat)


def rolle(r):
    """Hvad udtrykket betyder i soegningen. Et + inde i en gruppe uden egen
    operator er kun et krav inden for gruppen, som selv er en sideordnet gren."""
    if r['operator'] == '-':
        return 'stopord'
    egen, grp = r.get('egen') or '', r.get('gruppe')
    if not grp:
        return 'obligatorisk' if egen == '+' else 'or'
    navn = grp.get('raw')
    if egen == '+':
        return 'krav i gruppen %s' % navn
    return ('en af flere i den obligatoriske gruppe %s' % navn
            if grp.get('prefix') == '+' else 'en af flere i gruppen %s' % navn)


def md_expansions(res, kun_kandidat, posts, vis=15):
    L = []
    for r in res:
        art = rolle(r)
        L.append('### `%s`  (%s%s, %d hits)' % (r['udtryk'], art,
                                                ', wildcard' if r['wildcard'] else '', r['posts']))
        if r['operator'] == '-':
            laek = [f for f in r['former'] if f['posts']]
            if laek:
                L.append('LAEK: stopordet fanger ikke disse former, som staar i resultatsaettet:')
                for f in laek:
                    L.append('  %-34s %d hits' % (f['form'], f['posts']))
            else:
                L.append('Ingen boejede eller sammenskrevne former sluppet igennem.')
            L.append('')
            continue
        daekket = [f for f in r['former'] if f['daekket']]
        udaekket = [f for f in r['former'] if not f['daekket']]
        top = daekket[:vis] + [f for f in daekket[vis:] if f['kandidat']]
        L.append('| Form | Hits | Eneste form | Status |')
        L.append('|---|---:|---:|---|')
        for f in top:
            st = 'til gennemsyn' if f['kandidat'] else ('url-stump' if f['slug'] else '')
            L.append('| %s | %d | %d | %s |' % (f['form'], f['posts'], f['eneste'], st))
        rest = len(daekket) - len(top)
        if rest > 0:
            L.append('| ... %d flere former, ingen markeret | | | |' % rest)
        if udaekket:
            flere = [f for f in udaekket if f['posts'] >= 2][:10]
            L.append('')
            L.append('Former der IKKE er daekket af udtrykket, %d i alt, mulige daekningshuller:'
                     % len(udaekket))
            for f in flere:
                L.append('  %-34s %d hits' % (f['form'], f['posts']))
            if not flere:
                L.append('  alle med 1 hit, se --json for hele listen')
        L.append('')
    if kun_kandidat:
        L.append('### Hits der udelukkende hviler paa former markeret til gennemsyn: %d'
                 % len(kun_kandidat))
        L.append('Markeringen er en indikation, ikke en dom. Brug inspect paa dem foer du kalder dem stoej.')
        L.append('')
        L.append('| Dato | Kanal | Kilde | URL |')
        L.append('|---|---|---|---|')
        for n in kun_kandidat[:40]:
            p = posts[n]
            L.append('| %s | %s | %s | %s |' % ((p.get('pubdate') or '')[:10], p.get('groupkey'),
                                                clean(p.get('title'))[:34],
                                                (p.get('item_url') or '')[:70]))
    return '\n'.join(L)


# ---------- stikproeve, relevansmarkering og opslag ----------

def read_jsonl(path):
    rows = []
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(rows, path):
    with open(path, 'w', encoding='utf-8') as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + '\n')


def sample(rows, n):
    """Stratificeret udtraek: proportionalt pr. kanal, spredt jaevnt over perioden."""
    by = defaultdict(list)
    for r in rows:
        by[r.get('g') or 'ukendt'].append(r)
    tot, out = len(rows), []
    for g, rs in by.items():
        k = max(1, round(n * len(rs) / tot)) if tot else 0
        rs = sorted(rs, key=lambda r: r.get('d') or '')
        step = max(1, len(rs) // k) if k else 1
        out += [rs[i] for i in range(0, len(rs), step)][:k]
    return sorted(out, key=lambda r: r.get('i') or 0)


def sample_lines(rows, snippet_width=70):
    """Kompakt visning uden fast kolonnebredde, for at holde tokenforbruget nede
    naar der er mange raekker."""
    L = []
    for r in rows:
        kanal = (r.get('g') or '?')[:3]
        kilde = (r.get('s') or '')[:16]
        titel = (r.get('t') or '(uden titel)')[:40]
        snip = (r.get('x') or '')[:snippet_width]
        L.append('%d %s|%s|%s|%s' % (r.get('i') or 0, kanal, kilde, titel, snip))
    return '\n'.join(L)


def parse_ids(s):
    return {int(x) for x in re.split(r'[,\s]+', s or '') if x.strip().isdigit()}


def inspect(posts, ids):
    """Print renset fuldtekst for udvalgte hit-id'er, id = 1-baseret raekkefoelge
    som i prepare/sample. Erstatter ad hoc-kode til at slaa enkelte hits op."""
    L = []
    for i in sorted(ids):
        if i < 1 or i > len(posts):
            L.append('=== %d: findes ikke (kun %d hits)' % (i, len(posts)))
            continue
        p = posts[i - 1]
        L.append('=== %d | %s | %s' % (i, (p.get('pubdate') or '')[:10], clean(p.get('title'))))
        L.append('URL: %s' % (p.get('item_url') or ''))
        L.append('Titel: %s' % clean(p.get('item_title')))
        txt = clean(p.get('item_desc')) or clean(p.get('item_summary'))
        L.append('Tekst: %s' % txt)
        L.append('')
    return '\n'.join(L)


# ---------- matchning ----------

def _word_rx(w):
    w = w.strip()
    if w.endswith('*'):
        return r'\b' + re.escape(w[:-1]) + r'\w*'
    return r'\b' + re.escape(w) + r'\b'


def expr_regex(e):
    if e['kind'] == 'word':
        return _word_rx(e['text']) if e.get('text') else None
    if e['kind'] == 'phrase':
        ws = [w for w in re.split(r'\W+', e.get('text', '')) if w]
        if not ws:
            return None
        if e.get('prox'):
            gap = r'(?:\W+\w+){0,%d}\W+' % e['prox']
            fwd = gap.join(r'\b' + re.escape(w) + r'\b' for w in ws)
            rev = gap.join(r'\b' + re.escape(w) + r'\b' for w in reversed(ws))
            return '(?:%s|%s)' % (fwd, rev)
        return r'\b' + r'\W+'.join(re.escape(w) for w in ws) + r'\b'
    if e['kind'] == 'group':
        subs = [x for x in (expr_regex(t) for t in e.get('terms', [])) if x]
        return '(?:%s)' % '|'.join(subs) if subs else None
    return None


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - hw), min(1.0, c + hw))


def pct(a, b):
    return 0.0 if not b else 100.0 * a / b


def attribute(term, hits, population=None):
    tops = [e for e in scan(term) if e['kind'] != 'dangling']
    pos = [e for e in tops if e['prefix'] != '-']
    neg = [e for e in tops if e['prefix'] == '-']
    pats = []
    for e in pos:
        rx = expr_regex(e)
        pats.append((e['raw'], e['prefix'], re.compile(rx, re.I | re.U) if rx else None))
    per = {lab: {'hits': 0, 'unik': 0, 'stoej': 0, 'relevant': 0, 'usikker': 0,
                 'unik_relevant': 0, 'unik_stoej': 0, 'prefix': pre, 'kilder': Counter()}
           for lab, pre, _ in pats}
    src = defaultdict(lambda: {'hits': 0, 'stoej': 0})
    unattributed, judged, rel, noise, unsure = [], 0, 0, 0, 0
    for h in hits:
        text = ' '.join(str(h.get(k) or '') for k in ('t', 'x'))
        text += ' ' + ' '.join(h.get('m') or [])
        r = h.get('rel')
        if r is None:
            unsure += 1
        else:
            judged += 1
            rel += 1 if r else 0
            noise += 0 if r else 1
        s_ = h.get('s') or h.get('g') or 'ukendt'
        src[s_]['hits'] += 1
        if r == 0:
            src[s_]['stoej'] += 1
        matched = [lab for lab, _pre, rx in pats if rx and rx.search(text)]
        if not matched:
            unattributed.append(h.get('i'))
            continue
        for lab in matched:
            d = per[lab]
            d['hits'] += 1
            if r == 1:
                d['relevant'] += 1
            elif r == 0:
                d['stoej'] += 1
                d['kilder'][s_] += 1
            else:
                d['usikker'] += 1
        if len(matched) == 1:
            d = per[matched[0]]
            d['unik'] += 1
            if r == 1:
                d['unik_relevant'] += 1
            elif r == 0:
                d['unik_stoej'] += 1
    for lab, d in per.items():
        d['stoej_pct'] = pct(d['stoej'], d['stoej'] + d['relevant'])
        if d['hits'] == 0:
            d['anbefaling'] = 'doed'
        elif d['unik'] >= 3 and d['unik_relevant'] == 0 and d['unik_stoej'] > 0:
            d['anbefaling'] = 'fjern'
        elif d['stoej_pct'] >= 50:
            d['anbefaling'] = 'indsnaevr'
        elif d['stoej_pct'] >= 20:
            d['anbefaling'] = 'se efter'
        else:
            d['anbefaling'] = 'ok'
    lo, hi = wilson(noise, judged)
    n = len(hits)
    res = {
        'soegestreng': term,
        'antal_hits_vurderet': n,
        'population': population or n,
        'stikproeve': bool(population and population > n),
        'vurderet': judged, 'relevant': rel, 'stoej': noise, 'usikker': unsure,
        'stoej_pct': pct(noise, judged),
        'stoej_ci95': [round(lo * 100, 1), round(hi * 100, 1)],
        'ikke_attribueret': unattributed,
        'obligatoriske': [{'udtryk': lab, 'daekning_pct': round(pct(per[lab]['hits'], n), 1)}
                          for lab, pre, _ in pats if pre == '+'],
        'stopord': [e['raw'] for e in neg],
        'pr_udtryk': per,
        'kilder': dict(src),
    }
    return res


def md(res):
    L = []
    L.append('**Datagrundlag**: %d hits vurderet%s. Relevante %d, stoej %d, usikre %d.'
             % (res['antal_hits_vurderet'],
                (' som stikproeve af %d' % res['population']) if res['stikproeve'] else '',
                res['relevant'], res['stoej'], res['usikker']))
    if res['vurderet']:
        s = 'Samlet stoejandel: %.1f %%' % res['stoej_pct']
        if res['stikproeve']:
            s += ' (95 %% interval %.1f til %.1f)' % tuple(res['stoej_ci95'])
        L.append(s)
    L.append('')
    L.append('| Udtryk | Hits | Unikke | Stoej | Stoej % | Anbefaling |')
    L.append('|---|---:|---:|---:|---:|---|')
    for lab, d in sorted(res['pr_udtryk'].items(), key=lambda kv: -kv[1]['stoej']):
        L.append('| `%s` | %d | %d | %d | %.0f | %s |'
                 % (lab, d['hits'], d['unik'], d['stoej'], d['stoej_pct'], d['anbefaling']))
    noisy = sorted(((k, v) for k, v in res['kilder'].items() if v['stoej']),
                   key=lambda kv: -kv[1]['stoej'])[:10]
    if noisy:
        L.append('')
        L.append('| Kilde | Hits | Stoej |')
        L.append('|---|---:|---:|')
        for k, v in noisy:
            L.append('| %s | %d | %d |' % (k, v['hits'], v['stoej']))
    if res['obligatoriske']:
        L.append('')
        for o in res['obligatoriske']:
            L.append('Obligatorisk udtryk paa topniveau `%s` matcher %.1f %% af hits '
                     '(forventet naer 100).' % (o['udtryk'], o['daekning_pct']))
    if res['ikke_attribueret']:
        L.append('')
        L.append('Ikke attribueret til noget udtryk: %d hits, indeks %s'
                 % (len(res['ikke_attribueret']),
                    ', '.join(str(x) for x in res['ikke_attribueret'][:25])))
    if res['stopord']:
        L.append('')
        L.append('Stopord i strengen (kan ikke maales paa hentede data, vurder logisk): %s'
                 % ', '.join('`%s`' % x for x in res['stopord']))
    return '\n'.join(L)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p1 = sub.add_parser('lint')
    p1.add_argument('term')
    p1.add_argument('--json', action='store_true')
    p2 = sub.add_parser('attribute')
    p2.add_argument('--term', required=True)
    p2.add_argument('--hits', required=True)
    p2.add_argument('--population', type=int, default=None)
    p2.add_argument('--json', action='store_true')
    p3 = sub.add_parser('prepare')
    p3.add_argument('files', nargs='+')
    p3.add_argument('--out', default='hits.jsonl')
    p3.add_argument('--snippet', type=int, default=160)
    p4 = sub.add_parser('expansions')
    p4.add_argument('--term', required=True)
    p4.add_argument('--raw', nargs='+', required=True)
    p4.add_argument('--vis', type=int, default=15)
    p4.add_argument('--json', action='store_true')
    p5 = sub.add_parser('sample')
    p5.add_argument('--hits', required=True)
    p5.add_argument('--n', type=int, default=120)
    p5.add_argument('--out', default='sample.jsonl')
    p6 = sub.add_parser('mark')
    p6.add_argument('--hits', required=True)
    p6.add_argument('--noise', default='')
    p6.add_argument('--unsure', default='')
    p6.add_argument('--rest', type=int, default=1)
    p7 = sub.add_parser('inspect')
    p7.add_argument('--raw', nargs='+', required=True)
    p7.add_argument('--ids', required=True)
    a = ap.parse_args()

    if a.cmd == 'inspect':
        posts, _meta = load_posts(a.raw)
        print(inspect(posts, parse_ids(a.ids)))
        return

    if a.cmd == 'sample':
        rows = read_jsonl(a.hits)
        sub_rows = sample(rows, a.n)
        write_jsonl(sub_rows, a.out)
        print('Stikproeve: %d af %d hits, skrevet til %s' % (len(sub_rows), len(rows), a.out))
        print(sample_lines(sub_rows))
        return

    if a.cmd == 'mark':
        rows = read_jsonl(a.hits)
        noise, unsure = parse_ids(a.noise), parse_ids(a.unsure)
        for r in rows:
            i = r.get('i')
            r['rel'] = None if i in unsure else (0 if i in noise else a.rest)
        write_jsonl(rows, a.hits)
        print(json.dumps({'fil': a.hits, 'hits': len(rows), 'stoej': len(noise),
                          'usikre': len(unsure),
                          'relevante': len(rows) - len(noise) - len(unsure)}, ensure_ascii=False))
        return

    if a.cmd == 'prepare':
        print(json.dumps(prepare(a.files, a.out, a.snippet), ensure_ascii=False, indent=1))
        return

    if a.cmd == 'expansions':
        posts, meta = load_posts(a.raw)
        res, kun = expansions(a.term, posts)
        if a.json:
            print(json.dumps({'meta': meta, 'udtryk': res, 'kun_kandidat': kun},
                             ensure_ascii=False, indent=1))
            return
        print('Hits i alt: %d' % len(posts))
        print(md_expansions(res, kun, posts, vis=a.vis))
        return

    if a.cmd == 'lint':
        findings = lint(a.term)
        parsed = [{'raw': e['raw'], 'kind': e['kind'], 'prefix': e['prefix']} for e in scan(a.term)]
        if a.json:
            print(json.dumps({'udtryk': parsed, 'fund': findings}, ensure_ascii=False, indent=1))
            return
        print('Udtryk (%d):' % len(parsed))
        for e in parsed:
            print('  %-40s %s%s' % (e['raw'], e['kind'],
                                    ' [%s]' % e['prefix'] if e['prefix'] else ''))
        if not findings:
            print('\nIngen fejl eller advarsler.')
            return
        print('')
        for f in findings:
            print('%-9s %-26s %s' % (f['niveau'], f['kode'], f['besked']))
        return

    hits = []
    with open(a.hits, encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if line:
                hits.append(json.loads(line))
    res = attribute(a.term, hits, a.population)
    print(json.dumps(res, ensure_ascii=False, indent=1) if a.json else md(res))


if __name__ == '__main__':
    main()
