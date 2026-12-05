"""Mosaic the KP UC polygons into a tehsil layer (TEO) for the zero-dose tehsil map.

The province's UC shapefile (PK_Admin4-KP_UCs, 23-Oct-2021) carries the polio UC
attribute table. Each polygon is joined to the dashboard's UC list by normalised
district + UC name (South Waziristan's one dbf district resolves to its two
dashboard districts by UC). Matched polygons carry the dashboard's district and
tehsil names, so the runtime can shade every UC polygon by its current tehsil
aggregate; unmatched polygons are kept, flagged u:-1, and drawn grey.

The tehsil tessellation is a mosaic of the UC polygons rather than a dissolved
boundary: no GIS union library is available here, so the runtime fills each UC
polygon with its tehsil colour and strokes it in the same colour. The rings are
kept whole - only vertex coordinates are rounded to the viewBox grid - because
simplified rings pull away from shared edges and leave white slivers inside a
tehsil. The build asserts its own honesty: record count, match rate, per-district
coverage and a non-empty path per polygon.

Usage:  python _refresh/extract_kpte.py            # report only
        python _refresh/extract_kpte.py --emit     # write _refresh/out/kpte.json
"""
import argparse
import collections
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashpatch
import kpgis as G
import srcutil

UC_DIR = r'D:\extra tasks\KP UC Shapefile\KP UC Shapefile'
UC_SHP = os.path.join(UC_DIR, 'PK_Admin4-KP_UCs_23OCt21.shp')
UC_DBF = os.path.join(UC_DIR, 'PK_Admin4-KP_UCs_23OCt21.dbf')

VB_H = 1000.0
MIN_MATCH = 1370       # of 1414 records; the rest are pre-2021 splits, drawn grey


def norm(s):
    return re.sub(r'[^A-Z0-9]', '', str(s or '').upper())


def adv_units(text):
    adv = json.loads(dashpatch.get_payload(text, 'ADV'))
    by = collections.defaultdict(list)      # (district family, UC) -> ADV indices
    allby = collections.defaultdict(list)   # UC -> ADV indices in every district
    for i, u in enumerate(adv['u']):
        d = norm(adv['ds'][u[0]])
        fam = 'WAZIRS' if d.startswith('WAZIRS') else d
        by[(fam, norm(u[2]))].append(i)
        allby[norm(u[2])].append(i)
    return adv, by, allby


def project(bb):
    lon0, lat0, lon1, lat1 = bb
    k = math.cos(math.radians((lat0 + lat1) / 2.0))
    sc = VB_H / (lat1 - lat0)
    w = (lon1 - lon0) * k * sc
    return (lambda lon, lat: (round((lon - lon0) * k * sc, 1), round((lat1 - lat) * sc, 1))), round(w, 1)


def anchor(rings, fn):
    big = max(rings, key=lambda r: abs(G.ring_area(r)))
    c = G.centroid(big)
    if not G.inside(c, big):
        c = next((p for p in big if G.inside(p, big)), big[0])
    return fn(*c)


def ring_pts(ring, fn):
    src = ring[:-1] if ring[0] == ring[-1] else ring
    pts = []
    for lon, lat in src:
        x, y = fn(lon, lat)
        xy = (int(round(x)), int(round(y)))
        if not pts or pts[-1] != xy:
            pts.append(xy)
    return pts


def ring_path(pts):
    if len(pts) < 3:
        return ''
    return 'M' + ' '.join('%d %d' % p for p in pts) + 'Z'


def boundary(int_rings):
    """Dissolved outline of a set of tiles: an edge shared by two tiles cancels.

    Edges are keyed by their undirected integer endpoints. A tiling edge appears
    twice (once per neighbour) and drops out; a count left odd is kept, which
    also covers T-junctions where one side splits an edge in two.
    """
    c = collections.Counter()
    for pts in int_rings:
        n = len(pts)
        if n < 2:
            continue
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            if a == b:
                continue
            c[(a, b) if a < b else (b, a)] += 1
    segs = [e for e, k in c.items() if k % 2]
    return ''.join('M%d %d %d %d' % (e[0][0], e[0][1], e[1][0], e[1][1]) for e in segs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--emit', action='store_true')
    args = ap.parse_args()

    text = open(os.path.join(srcutil.repo_root(), 'index.html'), encoding='utf-8').read()
    adv, by, allby = adv_units(text)
    rows = G.read_dbf(UC_DBF)
    shapes = G.read_shp(UC_SHP)
    if len(rows) != len(shapes):
        raise SystemExit('ERR dbf %d vs shp %d records' % (len(rows), len(shapes)))

    # Share the district layer's projection so the tehsil mosaic overlays KPGEO exactly.
    kpg = json.loads(dashpatch.get_payload(text, 'KPGEO'))
    bb = kpg['bb']
    fn, vb_w = project(bb)
    if abs(vb_w - kpg['vb'][0]) > 0.1:
        raise SystemExit('ERR viewBox width %s vs district %s' % (vb_w, kpg['vb'][0]))

    out, matched, per_d = [], 0, collections.Counter()
    teh_rings = collections.defaultdict(list)    # (d,t) -> integer rings of its matched UCs
    teh_w = collections.defaultdict(lambda: [0.0, 0.0, 0.0])   # area-weighted label anchor
    for r, sh in zip(rows, shapes):
        fam = norm(r['District'])
        hit = by.get((fam, norm(r['UC'])))
        u = hit[0] if hit else -1
        cand = []
        for i in allby.get(norm(r['UC']), []):
            dt = (adv['ds'][adv['u'][i][0]], adv['u'][i][1])
            if dt not in cand:
                cand.append(dt)
        if u >= 0:
            d, t = adv['ds'][adv['u'][u][0]], adv['u'][u][1]
            matched += 1
            per_d[d] += 1
        else:
            d, t = r['District'], r['Tehsil']

        rings = [x for x in sh if len(x) > 2]
        ints = [ring_pts(x, fn) for x in rings]
        ints = [x for x in ints if len(x) > 2]
        path = ''.join(ring_path(x) for x in ints)
        if not path:
            raise SystemExit('ERR %s/%s collapsed to nothing' % (r['District'], r['UC']))
        mid = math.radians(G.centroid(rings[0])[1])
        km2 = abs(sum(G.ring_area(x) for x in rings)) * (111.320 * math.cos(mid)) * 111.320
        ax, ay = anchor(rings, fn)
        row = {'p': path, 'd': d, 't': t, 'n': norm(adv['u'][u][2]) if u >= 0 else norm(r['UC']),
               'x': ax, 'y': ay, 'a': round(km2)}
        if len(cand) > 1:
            # Only a split of the same district is a real alternative (BAR SWAT for SWAT).
            # A UC name repeated in a distant district (DRABAN in D.I. Khan and Peshawar) is a
            # different place; a name match there must never repaint this polygon.
            alt = [(a, b) for a, b in cand if a != d and re.sub(r'^BAR\s+', '', a) == re.sub(r'^BAR\s+', '', d)]
            if alt:
                row['al'] = [[d, t]] + alt
        out.append(row)
        if u >= 0:
            teh_rings[(d, t)].extend(ints)
            w = teh_w[(d, t)]
            w[0] += ax * km2
            w[1] += ay * km2
            w[2] += km2

    if matched < MIN_MATCH:
        raise SystemExit('ERR only %d of %d UC polygons matched the dashboard' % (matched, len(rows)))

    dteh = collections.defaultdict(set)
    for u in adv['u']:
        dteh[adv['ds'][u[0]]].add(u[1])
    have = set(d for d, _ in teh_rings)
    # BAR SWAT is a reporting split of SWAT's lower tehsils; the 23-Oct-2021 UC layer keeps one
    # SWAT district, so its UCs join to SWAT and the lower tehsils have no polygons of their own.
    # Clone those outlines under the split district so the scoped map still draws them.
    clone_of = {}
    for d2 in set(dteh) - have:
        for d1 in have:
            if dteh[d2] <= dteh[d1]:
                clone_of[d2] = d1
                break

    covered = set(per_d)
    for row in out:
        for a, _ in row.get('al', []):
            covered.add(a)
    want = set(adv['ds']) - {''} - set(clone_of)
    if want - covered:
        raise SystemExit('ERR districts with no polygon: %s' % ', '.join(sorted(want - covered)))

    trows = []
    for (d, t), rr in teh_rings.items():
        b = boundary(rr)
        if not b:
            continue
        w = teh_w[(d, t)]
        trows.append({'d': d, 't': t, 'b': b,
                      'x': round(w[0] / w[2], 1) if w[2] else 0,
                      'y': round(w[1] / w[2], 1) if w[2] else 0, 'a': round(w[2])})
    for d2, d1 in clone_of.items():
        for row in [x for x in trows if x['d'] == d1]:
            if row['t'] in dteh[d2]:
                q = dict(row)
                q['d'] = d2
                trows.append(q)
    trows.sort(key=lambda o: -o['a'])
    if len(trows) < 100:
        raise SystemExit('ERR only %d tehsil outlines dissolved' % len(trows))

    payload = {'src': os.path.basename(UC_SHP), 'asof': '23-Oct-2021',
               'bb': [round(x, 4) for x in bb], 'vb': [vb_w, int(VB_H)],
               'n': len(out), 'm': matched, 'd': out, 't': trows}
    js = srcutil.dumps(payload)
    print('TEO: %d polygons, %d matched, %d unmatched, %d tehsils, %d bytes'
          % (len(out), matched, len(out) - matched, len(trows), len(js.encode('utf-8'))))
    print('per-district polygons:', ', '.join('%s=%d' % kv for kv in sorted(per_d.items())))
    if args.emit:
        dest = os.path.join(srcutil.OUT, 'kpte.json')
        srcutil.write_text(dest, js)
        print('wrote', dest)


if __name__ == '__main__':
    main()
