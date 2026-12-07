"""Compares the two ways the group assigned police records to local authorities, for every year of police data.
  N  (part 2) settlement NAME == CBS authority name, after utils_2.normalize_city_name
  C  (part 1) cities and local councils by settlement CODE == CBS authority code; regional councils by municipalName
Authority list: lamas_2023 (CBS, "נתונים פיזיים ונתוני אוכלוסייה", one row per local authority).
Writes analysis/matching_comparison.json and prints the tables."""
import json, re, unicodedata, sys
import pandas as pd
raw = pd.read_pickle('/home/claude/work/out/all.pkl')
raw['y'] = raw['Year'].astype(int)
raw['code'] = pd.to_numeric(raw['YeshuvKod'], errors='coerce')
raw['ye'] = raw['Yeshuv'].fillna('').astype(str).str.strip()
raw['mn'] = raw['municipalName'].fillna('').astype(str).str.strip()
raw['g'] = raw['StatisticGroupKod'].fillna('').astype(str).str.strip()

def norm(v):   # utils_2.normalize_city_name
    if v is None or (isinstance(v, float) and pd.isna(v)): return None
    v = unicodedata.normalize('NFKC', str(v)); v = re.sub(r'\s+', '', v); v = re.sub(r'[-‐-―]', '', v); v = re.sub(r'[,_"\']', '', v).strip()
    return None if v.lower() in ['nan', 'none', '', 'שםיישוב', 'יישוב', 'שםהרשות', 'total', 'סךהכל', 'כללארצי'] else v
loose = lambda v: None if norm(v) is None else re.sub('וו', 'ו', re.sub('יי', 'י', norm(v).replace('׳', '').replace('״', '')))

L = pd.read_excel('/home/claude/unified/data/sources/lamas_2023.xlsx', sheet_name=1, header=None)
A = pd.DataFrame({'name': L[0].astype(str).str.strip(), 'code': pd.to_numeric(L[1], errors='coerce'), 'status': L[3].astype(str).str.strip()})
A = A[A['code'].notna() & A['status'].isin(['עירייה', 'מועצה מקומית', 'מועצה אזורית'])].reset_index(drop=True)
# CBS numbers regional councils separately from settlements (e.g. 31 is both a regional council and Ofakim): key = status + code
A['key'] = (A['status'].eq('מועצה אזורית').map({True: 'R', False: 'S'}) + A['code'].astype(int).astype(str))
assert A['key'].is_unique
A['n'] = A['name'].map(norm); A['l'] = A['name'].map(loose)
reg = A[A['status'] == 'מועצה אזורית']; nonreg = A[A['status'] != 'מועצה אזורית']
name2code = dict(zip(A['n'], A['key'])); reg_l2code = dict(zip(reg['l'], reg['key'])); code2key = dict(zip(nonreg['code'], nonreg['key']))
status = dict(zip(A['key'], A['status'])); cname = dict(zip(A['key'], A['name']))
print('codes shared by a regional council and a settlement:', sorted(set(reg['code']) & set(nonreg['code'])))
print('authorities in lamas_2023:', A['status'].value_counts().to_dict())

raw['N'] = raw['ye'].map(norm).map(name2code)
raw['rc'] = raw['mn'].where(raw['mn'].str.startswith('מועצה אזורית')).str.replace('מועצה אזורית', '', regex=False).map(lambda v: loose(v) if isinstance(v, str) else None).map(reg_l2code)
raw['C_city'] = raw['code'].map(code2key)
raw['C'] = raw['C_city'].fillna(raw['rc'])
# reasons a record has no authority under C
def reason(r):
    if r['ye'] == '': return 'בלי יישוב'
    if r['mn'] == 'ישוב פלסטיני': return 'יישוב פלסטיני'
    if r['mn'] in ('מקום אחר', 'מקום'): return 'מקום אחר'
    if r['mn'] == 'חסר מעמד מוניציפלי': return 'חסר מעמד מוניציפלי'
    return 'יישוב שאינו בטבלה'
out = {'years': {}}
for y, d in raw.groupby('y'):
    row = {'records': len(d)}
    for m in ['N', 'C']:
        a = d[m].notna()
        row[m] = {'assigned': int(a.sum()), 'authorities': int(d.loc[a, m].nunique()),
                  'by_status': {s: int(d.loc[a, m].map(status).eq(s).sum()) for s in ['עירייה', 'מועצה מקומית', 'מועצה אזורית']},
                  'auth_by_status': {s: int(d.loc[a & d[m].map(status).eq(s), m].nunique()) for s in ['עירייה', 'מועצה מקומית', 'מועצה אזורית']}}
    # disagreements where both assign
    both = d['N'].notna() & d['C'].notna()
    row['both_assigned'] = int(both.sum()); row['both_differ'] = int((both & (d['N'] != d['C'])).sum())
    # N assigns a record to a regional council by a same-named settlement (not the council's records)
    row['N_to_regional_by_name'] = int((d['N'].map(status) == 'מועצה אזורית').sum())
    # C: a record matched by a city code AND by a regional-council municipalName (would be counted twice)
    row['C_double'] = int((d['C_city'].notna() & d['rc'].notna()).sum())
    row['C_unassigned_reasons'] = d.loc[d['C'].isna()].apply(reason, axis=1).value_counts().to_dict()
    out['years'][int(y)] = row
# N-only and C-only settlements (all years)
nonly = raw[raw['N'].notna() & raw['C'].isna()].groupby(['ye', 'N']).size().sort_values(ascending=False)
conly = raw[raw['C'].notna() & raw['N'].isna()].groupby('C').size().sort_values(ascending=False)
differ = raw[raw['N'].notna() & raw['C'].notna() & (raw['N'] != raw['C'])].groupby(['ye', 'N', 'C']).size().sort_values(ascending=False)
out['N_only'] = [[ye, cname[c], int(v)] for (ye, c), v in nonly.head(20).items()]
out['C_only_top'] = [[cname[c], status[c], int(v)] for c, v in conly.head(25).items()]
out['differ'] = [[ye, cname[n], cname[c], int(v)] for (ye, n, c), v in differ.head(20).items()]
# code vs name agreement for C (cities/local councils): police name vs CBS name
ag = raw[raw['C_city'].notna()].groupby('C_city')['ye'].agg(lambda s: s.mode().iloc[0])
out['code_name_mismatch'] = [[cname[c], n] for c, n in ag.items() if loose(n) != loose(cname[c])]
# settlements without municipalName that no method assigns (secondary localities of local councils?)
un = raw[raw['C'].isna() & (raw['ye'] != '') & (raw['mn'] == '')].groupby(['ye', 'code']).size().sort_values(ascending=False)
out['unassigned_named_no_municipal'] = [[ye, int(c) if pd.notna(c) else None, int(v)] for (ye, c), v in un.head(25).items()]
out['authorities'] = A['status'].value_counts().to_dict()
out['unassigned_named_no_municipal_total'] = int(un.sum())
pal = raw[raw['mn'] == 'ישוב פלסטיני'].groupby('ye').size().sort_values(ascending=False)
out['palestinian_top'] = [[k, int(v)] for k, v in pal.head(8).items()]
other = raw[raw['mn'].isin(['מקום אחר', 'מקום'])].groupby('ye').size().sort_values(ascending=False)
out['other_place_top'] = [[k, int(v)] for k, v in other.head(10).items()]
json.dump(out, open('/home/claude/unified/analysis/matching_comparison.json', 'w'), ensure_ascii=False, indent=1)
for y, r in out['years'].items():
    print(y, 'records', r['records'], '| N', r['N']['assigned'], r['N']['authorities'], r['N']['auth_by_status'], '| C', r['C']['assigned'], r['C']['authorities'], r['C']['auth_by_status'],
          '| differ', r['both_differ'], '| N→regional by name', r['N_to_regional_by_name'], '| C double', r['C_double'])
    print('    C unassigned:', r['C_unassigned_reasons'])
print('N only:', out['N_only']); print('C only:', out['C_only_top'][:15]); print('differ:', out['differ'])
print('code/name mismatch:', out['code_name_mismatch'])
print('unassigned, named, no municipal:', out['unassigned_named_no_municipal_total'], out['unassigned_named_no_municipal'][:20])
print('palestinian:', out['palestinian_top']); print('other place:', out['other_place_top'])
