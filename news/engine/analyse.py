"""What the network analyst (N9) works with, counted by the program without any AI: which reports tell the same event, and for the chosen events the trend over
time, the sources, the clusters and the central ones. Influence is counted as in OmniDeck (EventNetwork.cs): the strength of all ties
of a node plus the number of sources that tell it. The same day always gives the same numbers."""
import math, subprocess, tempfile
from collections import Counter, defaultdict
import numpy as np
import networkx as nx
from core import *

NEAR = 0.70      # cosine from which two reports may tell the same event
SOCIAL = 0.55    # posts are shorter and looser
RELEASE = 0.60   # an official release that belongs to an event


def vectors(texts):
    with tempfile.TemporaryDirectory(prefix='ainews_') as t:
        a, b = Path(t) / 'texts.json', Path(t) / 'v.npy'
        a.write_text(json.dumps(texts, ensure_ascii=False), encoding='utf-8')
        r = subprocess.run([str(MEDIA_PY), '-I', '-B', '-X', 'utf8', str(HERE / 'embed.py'), str(a), str(b)], capture_output=True, timeout=1800, creationflags=NO_WINDOW)
        if r.returncode or not b.is_file():
            raise RuntimeError('语义模型没有完成：' + r.stderr.decode('utf-8', 'replace')[-400:])
        return np.load(b)


def groups(v, near=NEAR):
    """Reports that lie close together form a graph; its communities by modularity are the events."""
    from sklearn.neighbors import NearestNeighbors
    g = nx.Graph()
    g.add_nodes_from(range(len(v)))
    if len(v) > 1:
        dist, idx = NearestNeighbors(n_neighbors=min(40, len(v)), metric='cosine', algorithm='brute').fit(v).kneighbors(v)
        for i in range(len(v)):
            for d, j in zip(dist[i], idx[i]):
                if i != j and 1 - d >= near:
                    g.add_edge(i, int(j), weight=float(1 - d))
    out = []
    for part in nx.connected_components(g):
        if len(part) < 3:
            continue
        for c in nx.community.louvain_communities(g.subgraph(part), weight='weight', resolution=1.0 if len(part) < 60 else 1.6, seed=7):
            if len(c) >= 3:
                mid = v[list(c)].mean(0)
                mid /= np.linalg.norm(mid)
                keep = [i for i in c if v[i] @ mid >= near - 0.08]
                if len(keep) >= 3:
                    out.append(sorted(keep, key=lambda i: -float(v[i] @ mid)))
    return out


def nearest(v, mids, most, least=RELEASE):
    """The rows of v that lie closest to any of the middles, best first."""
    if not len(v):
        return []
    near = (v @ mids.T).max(1)
    return [int(i) for i in np.argsort(-near)[:most] if near[i] >= least]


def cluster(day, note=lambda t: None):
    cfg, items, posts = config(), get(day, 'items.json'), get(day, 'social.json', [])
    more, _ = __import__('collect').read_pages(day)
    posts = [p for p in posts + more if p.get('text')]
    papers = get(day, 'official.json', [])
    note(f'比较 {len(items)} 条新闻的内容')
    v = vectors([f'{x["title"]}. {x["text"][:160]}' for x in items] + [p['text'][:300] for p in posts] + [f'{x["title"]}. {x["text"][:160]}' for x in papers])
    vi, vp, vo = v[:len(items)], v[len(items):len(items) + len(posts)], v[len(items) + len(posts):]
    np.save(folder(day) / 'vectors.npy', vi)
    np.save(folder(day) / 'official.npy', vo)
    found, end = [], utc(get(day, 'collect.json')['end'])
    last = (previous(day) or (None, None))[1]   # what the edition before this one could not know yet
    fresh = lambda r: bool(last) and utc(r['time']) > last
    parts, missed = [list(c) for c in groups(vi)], {}
    for i, x in enumerate(items):
        if x.get('event'):
            missed.setdefault(x['event'], []).append(i)
    added = {}   # what the search editor (N8) found because few media tell it: it always reaches the chief editor, however few they are
    for event, own in missed.items():
        home = max(range(len(parts)), key=lambda n: len(set(parts[n]) & set(own)), default=None)
        if home is None or len(set(parts[home]) & set(own)) * 2 < len(own):
            parts.append(own)
            home = len(parts) - 1
        added.setdefault(home, event)
    for n, c in enumerate(parts):
        rows = [items[i] for i in c]
        outlets = {(r['country'], r['outlet']) for r in rows}
        if len(outlets) < 3 and n not in added:
            continue
        mid = vi[c].mean(0)
        mid /= np.linalg.norm(mid)
        near = [k for k in np.where(vp @ mid >= SOCIAL)[0]] if len(vp) else []
        countries, conts = {r['country'] for r in rows}, {r['continent'] for r in rows}
        late = sum((end - utc(r['time'])).total_seconds() < 6 * 3600 for r in rows)
        speed = late / max(len(rows) / 4, 1)
        apps = {posts[k]['platform'] for k in near}
        score = math.log2(1 + len(outlets)) * 2 + math.log2(1 + len(countries)) * 2 + len(conts) + min(speed, 3) * 0.5 + len(apps) * 0.6
        found.append(dict(rows=c, score=round(score, 2), outlets=len(outlets), countries=len(countries), continents=sorted(conts), social=sorted(apps), speed=round(speed, 2), trend=trend([utc(r['time']) for r in rows], end), mid=mid, added=added.get(n)))
    found.sort(key=lambda x: (-x['score'], x['rows'][0]))
    top, out = found[:cfg['candidates']], []
    top += [f for f in found[cfg['candidates']:] if f['added']]
    for n, f in enumerate(top):
        rows, picked, seen = [items[i] for i in f['rows']], [], Counter()
        for r in sorted(rows, key=lambda r: (not fresh(r), not r['world'], r['lang'] not in ('en', 'zh'))):
            if seen[r['continent']] < 2 and seen['all'] < 9:
                picked.append(r)
                seen[r['continent']] += 1
                seen['all'] += 1
        out.append(dict({k: f[k] for k in ('score', 'outlets', 'countries', 'continents', 'social', 'speed', 'trend')}, id=f'c{n + 1:02d}', reports=len(rows), **(dict(fresh=sum(map(fresh, rows))) if last else {}), items=[r['id'] for r in rows],
                        samples=[{k: r[k] for k in ('title', 'text', 'outlet', 'country', 'lang', 'time', 'url')} for r in picked],
                        **(dict(added=f['added']) if f['added'] else {}),
                        official=[{k: papers[i][k] for k in ('body', 'country', 'title', 'url')} for i in nearest(vo, f['mid'][None], 3)],
                        close=[f'c{m + 1:02d}' for m, g in enumerate(top) if m != n and float(f['mid'] @ g['mid']) >= 0.62]))
    if len(out) < cfg['events'][0]:
        raise ValueError('候选事件太少，请检查检索结果')
    put(day, 'candidates.json', out)
    return f'从 {len(found)} 个事件中列出 {len(out)} 个候选'


# ---------------------------------------------------------------- the chosen events

def trend(times, end, hours=24):
    bins = [0] * hours
    for t in times:
        n = int((end - t).total_seconds() // 3600)
        if 0 <= n < hours:
            bins[hours - 1 - n] += 1
    last, before = sum(bins[-6:]), sum(bins[-12:-6])
    state = 'rising' if last > before * 1.25 and last - before >= 2 else 'falling' if last < before * 0.75 and before - last >= 2 else 'steady'
    return dict(hours=bins, peak=max(range(hours), key=lambda i: bins[i]), last6=last, before6=before, state=state)


def network(events, texts):
    """Events and the actors in them. A tie is as strong as the number of reports of the event that name the actor (at least 1: the editor saw it)."""
    g, names = nx.Graph(), {}
    for e in events:
        g.add_node(e['id'], kind='event', name=e['title'], sources=e['n'])
    for e in events:
        for a in e['actors']:
            key = 'a:' + a['en'].strip().lower()
            words = [w.lower() for w in [a['en'], a.get('zh'), *(a.get('also') or [])] if w and len(w) > 1]
            hits = sum(any(w in t for w in words) for t in texts[e['id']])
            if key not in g:
                g.add_node(key, kind='actor', name=dict(en=a['en'], zh=a.get('zh') or a['en']), what=a.get('kind'), sources=0)
            g.nodes[key]['sources'] += 1
            g.add_edge(e['id'], key, weight=max(hits, 1))
    influence = {n: g.nodes[n]['sources'] + int(g.degree(n, weight='weight')) for n in g}
    parts = nx.community.greedy_modularity_communities(g.subgraph([n for n in g if g.degree(n)]), weight='weight') if g.number_of_edges() else []
    parts = sorted(parts, key=lambda p: (-sum(influence[n] for n in p), min(p)))
    group = {n: k for k, p in enumerate(parts) for n in p}
    low, high = min(influence.values()), max(influence.values())
    nodes = [dict(id=n, kind=g.nodes[n]['kind'], name=g.nodes[n]['name'], what=g.nodes[n].get('what'), influence=influence[n], weight=round((influence[n] - low) / (high - low), 3) if high > low else 0.5, group=group.get(n)) for n in g]
    nodes.sort(key=lambda n: (-n['influence'], n['id']))
    return dict(nodes=nodes, ties=[dict(a=a, b=b, strength=d['weight']) for a, b, d in sorted(g.edges(data=True))],
                groups=[max(p, key=lambda n: (g.nodes[n]['kind'] == 'actor', influence[n], n)) for p in parts])


def measure(day, note=lambda t: None):
    items, posts = {x['id']: x for x in get(day, 'items.json')}, get(day, 'social.json', [])
    order = list(items)
    vi, cand, chosen = np.load(folder(day) / 'vectors.npy'), {c['id']: c for c in get(day, 'candidates.json')}, get(day, 'events.json')['events']
    more, pages = __import__('collect').read_pages(day)
    posts = [p for p in posts + more if p.get('text')]
    vp, end = vectors([p['text'][:300] for p in posts]) if posts else np.zeros((0, 384)), utc(get(day, 'collect.json')['end'])
    papers, kept = get(day, 'official.json', []), folder(day) / 'official.npy'
    vo = np.load(kept) if papers and kept.is_file() else np.zeros((0, 384))
    place, out, texts = {k: i for i, k in enumerate(order)}, [], {}
    for e in chosen:
        ids = list(dict.fromkeys(i for c in e['candidates'] for i in cand[c]['items']))
        rows = sorted((items[i] for i in ids), key=lambda r: r['time'])
        outlets = {(r['country'], r['outlet']) for r in rows}
        by = lambda k: dict(Counter({x: len({(r['country'], r['outlet']) for r in rows if r[k] == x}) for x in {r[k] for r in rows}}).most_common())
        mids = np.array([m / np.linalg.norm(m) for c in e['candidates'] for m in [vi[[place[i] for i in cand[c]['items']]].mean(0)]])
        near = np.where((vp @ mids.T).max(1) >= SOCIAL)[0] if len(vp) else []
        texts[e['id']] = [f'{r["title"]} {r["text"]}'.lower() for r in rows]
        out.append(dict(id=e['id'], title=e['title'], actors=e['actors'], n=len(outlets), reports=len(rows), outlets=len(outlets), countries=by('country'), continents=by('continent'), languages=by('lang'),
                        trend=trend([utc(r['time']) for r in rows], end), first=[{k: r[k] for k in ('outlet', 'country', 'time', 'title', 'url')} for r in rows[:5]],
                        social=dict(Counter(posts[k]['platform'] for k in near).most_common()), posts=[{f: posts[k].get(f) for f in ('platform', 'text', 'url')} for k in [k for k in near if not posts[k].get('voice')][:12]],
                        voices=[{f: posts[k].get(f) for f in ('voice', 'who', 'platform', 'text', 'url', 'time')} for k in nearest(vp, mids, 60, SOCIAL) if posts[k].get('voice')][:12],
                        official=[{f: papers[k][f] for f in ('body', 'country', 'kind', 'title', 'text', 'url', 'time')} for k in nearest(vo, mids, 12)],
                        links=[{k: r[k] for k in ('outlet', 'country', 'lang', 'title', 'url', 'time')} for r in sorted(rows, key=lambda r: (not r['world'], r['time']))[:40]]))
    net = network(out, texts)
    rank = {n['id']: n for n in net['nodes']}
    for e in out:
        e.update(influence=rank[e['id']]['influence'], group=rank[e['id']]['group'])
        e.pop('n')
    put(day, 'metrics.json', dict(end=end.isoformat(), events=out, network=net, pages=pages))
    return f'{len(out)} 件大事，{len(net["groups"])} 个聚类，影响最大：{out and max(out, key=lambda e: e["influence"])["title"]["zh"]}'
