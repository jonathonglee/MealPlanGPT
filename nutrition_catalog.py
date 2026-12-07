"""Key-free local USDA SR Legacy nutrition retrieval (April 2018 CSV release)."""
import csv, io, json, math, re, zipfile, tempfile, os
from pathlib import Path
from urllib.request import Request, urlopen
from functools import lru_cache
from retrieval import local_only

SOURCE_URL = 'https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip'
SOURCE = 'USDA FoodData Central, SR Legacy, April 2018'
DATA = Path(__file__).parent / 'data'
INDEX = DATA / 'nutrition_sr_legacy.json'
ARCHIVE = DATA / 'FoodData_Central_sr_legacy_food_csv_2018-04.zip'
IDS = {'calories': (1008,2048,2047), 'protein': (1003,), 'carbs': (1005,), 'fat': (1004,), 'fiber': (1079,), 'sugar': (2000,1063), 'sodium': (1093,)}
UNITS = {n: ('KCAL' if n=='calories' else 'MG' if n=='sodium' else 'G') for n in IDS}

def _read_csv(archive, filename):
    names=[n for n in archive.namelist() if n.rsplit('/',1)[-1]==filename]
    if len(names)!=1: raise ValueError('Expected one '+filename+' in USDA archive.')
    with archive.open(names[0]) as raw, io.TextIOWrapper(raw,encoding='utf-8-sig',newline='') as text:
        yield from csv.DictReader(text)

def build_index(path):
    """Extract only the necessary per-100g nutrients, without extracting the zip to disk."""
    wanted={i:n for n,ids in IDS.items() for i in ids}
    with zipfile.ZipFile(path) as z:
        units={int(r['id']):r['unit_name'].upper() for r in _read_csv(z,'nutrient.csv') if r['id'].isdigit()}
        foods={int(r['fdc_id']):{'id':int(r['fdc_id']),'description':r['description'],'per100':{},'type':'SR Legacy'} for r in _read_csv(z,'food.csv') if r['data_type']=='sr_legacy_food'}
        priorities={}
        for r in _read_csv(z,'food_nutrient.csv'):
            try:
                fid,i=int(r['fdc_id']),int(r['nutrient_id']); amount=float(r['amount'])
            except (ValueError,TypeError): continue
            n=wanted.get(i)
            if fid not in foods or n is None or units.get(i)!=UNITS[n] or not math.isfinite(amount) or amount<0: continue
            priority=IDS[n].index(i)
            if priority<priorities.get((fid,n),100):
                foods[fid]['per100'][n]=amount; priorities[fid,n]=priority
    rows=[f for f in foods.values() if f['per100']]
    if not rows: raise ValueError('No SR Legacy foods with nutrient data.')
    for row in rows: row['per100']={n:row['per100'].get(n) for n in IDS}
    return rows

def download_archive(path=ARCHIVE):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
            temp=Path(f.name)
            with urlopen(Request(SOURCE_URL,headers={'User-Agent':'MealPlanGPT/8.2'}),timeout=30) as response:
                total=0
                while True:
                    chunk=response.read(256*1024)
                    if not chunk: break
                    total+=len(chunk)
                    if total>30_000_000: raise ValueError('Unexpected USDA archive size.')
                    f.write(chunk)
        if not zipfile.is_zipfile(temp): raise ValueError('USDA download was not a ZIP archive.')
        os.replace(temp,path)
    finally:
        if temp is not None and temp.exists(): temp.unlink()
    return path

def write_index(rows,path=INDEX):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
            temp=Path(f.name); json.dump({'source':SOURCE,'foods':rows},f,ensure_ascii=False,separators=(',',':'))
        os.replace(temp,path)
    finally:
        if temp is not None and temp.exists(): temp.unlink()

@lru_cache(maxsize=1)
def catalog_status():
    """Cache success or failure per process. Explicit retry clears the cache."""
    try:
        if INDEX.exists():
            obj=json.loads(INDEX.read_text(encoding='utf-8'))
            if obj.get('source')!=SOURCE or not obj.get('foods'): raise ValueError('Invalid nutrition index.')
            rows=obj['foods']
        else:
            if local_only() and not ARCHIVE.exists():
                raise FileNotFoundError("Prepared USDA index or archive missing; see data/README.md.")
            rows=build_index(ARCHIVE if ARCHIVE.exists() else download_archive())
            try: write_index(rows)
            except OSError: pass # in-memory retrieval still works
        return rows,None
    except Exception as e:
        return [],type(e).__name__

# Conservative lexical retrieval with curated common-food aliases. Aliases select
# records in the actual local USDA catalog; nutrient numbers are never hardcoded.
ALIASES={'uncooked':'raw','dry':'raw','dried':'dried','carrots':'carrot','onions':'onion','eggs':'egg','tomatoes':'tomato','potatoes':'potato','beans':'bean','peppers':'pepper','apples':'apple','bananas':'banana','mushrooms':'mushroom','breasts':'breast','leaves':'leaf','cloves':'clove','broilers':'broiler','fryers':'fryer','tenders':'tender','tenderloins':'tenderloin','grounded':'ground','sugars':'sugar','oils':'oil'}
STOP={'and','or','with','of','the','food','fresh','generic','plain','large','small','medium','chopped','sliced','minced','diced','whole','pieces'}
COOKED={'cooked','boiled','roasted','fried','grilled','baked','steamed','broiled','braised','stewed','sauteed','poached','toasted'}
PROCESSED={'breaded','breading','battered','batter','nugget','nuggets','patty','patties','deli','luncheon','smoked','rotisserie','seasoned','marinated','sauce','mix','restaurant','fast','babyfood','flavored','sweetened'}

def tokens(text):
    return {ALIASES.get(w,w) for w in re.findall(r'[a-z0-9]+',text.lower()) if w not in STOP}

# Verified SR Legacy identifiers, used only for compatible generic queries.
# Raw, boneless skinless chicken is the explicit default for unspecified breast.
COMMON_RECORDS={171077:'Chicken, broiler or fryers, breast, skinless, boneless, meat only, raw',
                171413:'Oil, olive, salad or cooking',
                170931:'Spices, pepper, black',
                173647:'Beverages, water, tap, drinking',
                169655:'Sugars, granulated',
                172336:'Oil, canola'}

def common_record_id(query):
    q=tokens(query)
    if 'sugar' in q and q<={'sugar','white','granulated','table','refined','regular'}:
        return 169655
    if 'oil' in q and q<={'oil','cooking','vegetable','neutral','canola','refined','regular'}:
        return 172336
    if {'chicken','breast'}<=q and q<={'chicken','breast','raw','boneless','skinless','meat','only','broiler','fryer'}:
        return 171077
    if {'olive','oil'}<=q and q<={'olive','oil','extra','virgin','light','cooking','salad','raw','pure'}:
        return 171413
    if {'black','pepper'}<=q and q<={'black','pepper','ground','cracked','spice','spices','raw','dried','powder'}:
        return 170931
    if 'water' in q and q<={'water','tap','drinking','cold','warm','hot','raw','boiling','boiled','beverages','for','cooking'}:
        return 173647
    return None

def score(query,description):
    q,d=tokens(query),tokens(description)
    if not q or not d: return 0.
    if 'raw' in q and ('raw' not in d or d&COOKED): return 0.
    if q&COOKED and ('raw' in d or not d&COOKED): return 0.
    if q&COOKED and 'cooked' not in q and not (q&COOKED&d): return 0.
    # Oils must not be replaced by spreads, dressings, or mixed dishes.
    if 'oil' in q and not q&{'spread','margarine','dressing','mayonnaise'}:
        if d&{'spread','margarine','dressing','mayonnaise','shortening','butter','spray'}: return 0.
        if not re.match(r'^\s*oil\s*[, ]',description,re.I): return 0.
    # Never substitute breaded, seasoned, or other processed foods for plain food.
    if (d&PROCESSED)-q: return 0.
    if {'chicken','breast'}<=q and ((d&{'tender','tenderloin'})-q): return 0.
    for qualifier in ('salted','unsalted','canned','frozen','dried','sweetened','unsweetened','skinless','boneless'):
        if qualifier in q and qualifier not in d: return 0.
    if ('unsalted' in d and 'salted' in q) or ('salted' in d and 'unsalted' in q): return 0.
    if 'skinless' in q and 'skin' in d: return 0.
    if not q<=d: return 0.
    extras=d-q
    return .85+.15*len(q)/len(d) - .035*len(extras&{'fried','canned','frozen','dried','salted','skin','added','solution'})

@lru_cache(maxsize=4096)
def candidates(query,limit=3):
    rows,_=catalog_status()
    preferred=common_record_id(query)
    if preferred is not None:
        # Require the record to actually exist and agree with its known description.
        # If missing, continue ordinary retrieval, without inventing values.
        expected=tokens(COMMON_RECORDS[preferred])
        match=next((r for r in rows if r['id']==preferred and tokens(r['description'])==expected),None)
        if match is not None:
            proxy = preferred==172336 and 'canola' not in tokens(query)
            return [{**match,'score':1.0,'match_method':'generic ingredient proxy' if proxy else 'generic ingredient alias',
                     'match_note':'Unspecified cooking oil estimated using canola oil; actual oil may differ.' if proxy else ''}][:limit]
        if preferred in (169655,172336): return []
    scored=[]
    for row in rows:
        s=score(query,row['description'])
        if s>=.72:
            scored.append((s, sum(v is not None for v in row['per100'].values()),row))
    scored.sort(key=lambda item:(item[0],item[1]),reverse=True)
    return [{**r,'score':round(s,3),'match_method':'lexical'} for s,_,r in scored[:limit]]

def lookup(_unused,query):
    rows=candidates(query,5)
    if not rows: return None
    first=rows[0]
    if first.get('match_method') in ('generic ingredient alias','generic ingredient proxy'): return first
    # Reject ambiguous matches when the query omits preparation state and the top candidates disagree materially.
    q=tokens(query)
    if not (q&COOKED or 'raw' in q):
        top=[r for r in rows if first['score']-r['score']<=.03]
        energy=[r['per100'].get('calories') for r in top if r['per100'].get('calories') is not None]
        if energy and max(energy)-min(energy)>max(30,min(energy)*.30): return None
    return first

def nutrition_context(ingredient_names,limit=12):
    """Supply actual retrieved candidate nutrient records to the LLM, not inferred values."""
    return [{'ingredient':name,'candidates':[{'fdc_id':r['id'],'description':r['description'],'per_100g':r['per100']} for r in candidates(name,2)]} for name in list(ingredient_names)[:limit]]

def retry_catalog():
    candidates.cache_clear(); catalog_status.cache_clear()
    return catalog_status()

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description='Prepare local USDA SR Legacy nutrient retrieval index (no key).')
    p.add_argument('archive',nargs='?',type=Path,help='Optional downloaded official CSV ZIP')
    args=p.parse_args()
    rows=build_index(args.archive or (ARCHIVE if ARCHIVE.exists() else download_archive()))
    write_index(rows)
    print(f'Prepared {len(rows)} USDA food records in {INDEX}')
