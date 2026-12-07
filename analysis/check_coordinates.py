"""Checks every authority's coordinates against an independent CBS figure: lamas_2023 column 4,
"distance from the Tel Aviv district boundary (km)". The distance of a point from the boundary is estimated
as the distance to the nearest Tel Aviv-district authority's point minus 3 km (a typical radius), floored at 0.
A point is flagged when the estimate and the CBS distance differ by more than max(12 km, 25%)."""
import json, re, sys, unicodedata
import numpy as np, pandas as pd
loose = lambda v: re.sub('וו', 'ו', re.sub('יי', 'י', re.sub(r"[\s\-‐-―'\"׳״(),]", '', unicodedata.normalize('NFKC', str(v)))))
L = pd.read_excel('/home/claude/unified/data/sources/lamas_2023.xlsx', sheet_name=1, header=None)
A = pd.DataFrame({'name': L[0].astype(str).str.strip(), 'code': pd.to_numeric(L[1], errors='coerce'), 'district': L[2].astype(str).str.strip(),
                  'status': L[3].astype(str).str.strip(), 'dist_ta': pd.to_numeric(L[4], errors='coerce')})
A = A[A['code'].notna() & A['status'].isin(['עירייה', 'מועצה מקומית', 'מועצה אזורית'])].reset_index(drop=True)
co = pd.read_csv('/home/claude/unified/data/sources/city_coordinates.csv')
cmap = {loose(r['YeshuvRaw']): (r['Lat'], r['Lon']) for _, r in co.iterrows()}
fix = {}
if len(sys.argv) > 1:   # corrections file: name → [lat, lon, source]
    fix = {loose(k): v for k, v in json.load(open(sys.argv[1], encoding='utf-8')).items()}
A['lat'] = [fix[loose(n)][0] if loose(n) in fix else cmap.get(loose(n), (np.nan, np.nan))[0] for n in A['name']]
A['lon'] = [fix[loose(n)][1] if loose(n) in fix else cmap.get(loose(n), (np.nan, np.nan))[1] for n in A['name']]
A['src'] = ['corrected' if loose(n) in fix else ('csv' if loose(n) in cmap else None) for n in A['name']]
hav = lambda la1, lo1, la2, lo2: 6371 * 2 * np.arcsin(np.sqrt(np.sin(np.radians(la2 - la1) / 2) ** 2 + np.cos(np.radians(la1)) * np.cos(np.radians(la2)) * np.sin(np.radians(lo2 - lo1) / 2) ** 2))
ta = A[A['district'].str.startswith('תל אביב') & A['lat'].notna()]
def est(r):
    if pd.isna(r['lat']): return np.nan
    return max(0.0, min(hav(r['lat'], r['lon'], t['lat'], t['lon']) for _, t in ta.iterrows()) - 3)
A['est'] = A.apply(est, axis=1)
A['diff'] = A['est'] - A['dist_ta']
A['flag'] = A['lat'].isna() | (A['diff'].abs() > np.maximum(12, 0.25 * A['dist_ta'].fillna(0)))
print('Tel Aviv district authorities used:', ta['name'].tolist())
print('missing:', A[A['lat'].isna()]['name'].tolist())
f = A[A['flag'] & A['lat'].notna()].sort_values('diff', key=abs, ascending=False)
print('flagged (%d):' % len(f)); print(f[['name', 'status', 'district', 'dist_ta', 'est', 'lat', 'lon', 'src']].round(2).to_string())
ok = A[~A['flag']]
print('agreement on the rest: median |diff| %.1f km, 90th pct %.1f km (n=%d)' % (ok['diff'].abs().median(), ok['diff'].abs().quantile(0.9), len(ok)))
A.to_csv('/home/claude/unified/analysis/coordinates_check.csv', index=False)
