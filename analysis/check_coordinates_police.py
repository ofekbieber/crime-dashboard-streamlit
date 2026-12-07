"""Second, independent check of the coordinates: police stations. Every authority's records name the police
station that handled them; authorities served by the same station are neighbours. A point is flagged when it lies
more than 25 km from the median point of the other authorities of its main station (or, for a station serving
fewer than three authorities, of its police region "מרחב", with 45 km)."""
import json, re, sys, unicodedata
import numpy as np, pandas as pd
loose = lambda v: re.sub('וו', 'ו', re.sub('יי', 'י', re.sub(r"[\s\-‐-―'\"׳״(),]", '', unicodedata.normalize('NFKC', str(v)))))
A = pd.read_csv('/home/claude/unified/analysis/coordinates_check.csv')
if len(sys.argv) > 1:
    fix = {loose(k): v for k, v in json.load(open(sys.argv[1], encoding='utf-8')).items()}
    for i, n in enumerate(A['name']):
        if loose(n) in fix: A.loc[i, ['lat', 'lon']] = fix[loose(n)][:2]
A['key'] = A['status'].eq('מועצה אזורית').map({True: 'R', False: 'S'}) + A['code'].astype(int).astype(str)
raw = pd.read_pickle('/home/claude/work/out/all.pkl'); raw = raw[raw['Year'].astype(str).isin(['2023', '2024'])].copy()
raw['code'] = pd.to_numeric(raw['YeshuvKod'], errors='coerce'); raw['mn'] = raw['municipalName'].fillna('').astype(str).str.strip()
reg = A[A['status'] == 'מועצה אזורית']; non = A[A['status'] != 'מועצה אזורית']
c2k = dict(zip(non['code'], non['key'])); r2k = {loose(n): k for n, k in zip(reg['name'], reg['key'])}
raw['key'] = raw['code'].map(c2k)
rc = raw['mn'].where(raw['mn'].str.startswith('מועצה אזורית')).str.replace('מועצה אזורית', '', regex=False)
raw['key'] = raw['key'].fillna(rc.map(lambda v: r2k.get(loose(v)) if isinstance(v, str) else None))
st = raw.dropna(subset=['key']).groupby('key').agg(station=('PoliceStation', lambda s: s.mode().iloc[0]), merhav=('PoliceMerhav', lambda s: s.mode().iloc[0]))
A = A.merge(st, left_on='key', right_index=True, how='left')
hav = lambda la1, lo1, la2, lo2: 6371 * 2 * np.arcsin(np.sqrt(np.sin(np.radians(la2 - la1) / 2) ** 2 + np.cos(np.radians(la1)) * np.cos(np.radians(la2)) * np.sin(np.radians(lo2 - lo1) / 2) ** 2))
res = []
for i, r in A.iterrows():
    if pd.isna(r['lat']): res.append((np.nan, None)); continue
    for col, lim in [('station', 25), ('merhav', 45)]:
        o = A[(A[col] == r[col]) & (A.index != i) & A['lat'].notna()]
        if len(o) >= 2 or col == 'merhav':
            if not len(o): res.append((np.nan, col)); break
            d = hav(r['lat'], r['lon'], o['lat'].median(), o['lon'].median()); res.append((d if d > lim else -d, col)); break
A['pdist'] = [abs(x[0]) if x[0] == x[0] else np.nan for x in res]; A['pflag'] = [x[0] > 0 if x[0] == x[0] else False for x in res]; A['by'] = [x[1] for x in res]
f = A[A['pflag']].sort_values('pdist', ascending=False)
print('flagged by police station (%d):' % len(f)); print(f[['name', 'status', 'district', 'station', 'by', 'pdist', 'lat', 'lon']].round(2).to_string())
A.to_csv('/home/claude/unified/analysis/coordinates_check_police.csv', index=False)
