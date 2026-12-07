"""RecipeNLG loading and expiration-aware lexical retrieval."""
import ast, json, re, os, tempfile
from pathlib import Path

def normalize(s):
    return ' '.join(re.findall(r'[a-z0-9]+', str(s).lower()))

def matches(a,b):
    a,b=normalize(a),normalize(b)
    return bool(a and b and (a==b or (len(a)>3 and f' {a} ' in f' {b} ') or (len(b)>3 and f' {b} ' in f' {a} ')))

def parse_list(v):
    if isinstance(v,list): return [str(x) for x in v]
    try:
        x=ast.literal_eval(str(v)); return [str(y) for y in x] if isinstance(x,list) else []
    except (ValueError,SyntaxError): return []

def load_csv(path, limit=100000):
    import pandas as pd
    df=pd.read_csv(path,nrows=limit,low_memory=False).fillna('')
    df.columns=[str(c).strip().lower() for c in df.columns]
    if not {'title','ingredients','directions','ner'} <= set(df.columns): raise ValueError('Expected RecipeNLG title, ingredients, directions, NER columns.')
    rows=[]
    for i,r in df.iterrows():
        item={'id':str(i),'title':str(r.title),'ingredients':parse_list(r.ingredients),'directions':parse_list(r.directions),'ner':parse_list(r.ner),'link':str(r.get('link',''))}
        if item['title'] and item['ner'] and item['directions']: rows.append(item)
    if not rows: raise ValueError('No usable recipes.')
    return rows

RECIPE_INDEX = Path(__file__).resolve().parent / 'data' / 'recipes.json'

def local_only():
    return os.getenv('MEALPLAN_LOCAL_ONLY', '').strip().lower() in ('1', 'true', 'yes')

def recipe_index_path():
    # A trusted deployment may mount an authorized private index outside the repo.
    return Path(os.environ['RECIPE_INDEX_PATH']).expanduser() if os.getenv('RECIPE_INDEX_PATH') else RECIPE_INDEX

def read_recipe_index(path):
    rows = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(rows, list) or not rows or any(
        not isinstance(r, dict) or not {'id','title','ingredients','directions','ner'} <= r.keys()
        or not isinstance(r['title'], str) or not all(isinstance(r[k], list) and all(isinstance(v,str) for v in r[k]) for k in ('ingredients','directions','ner'))
        or not r['ner'] or not r['directions'] for r in rows):
        raise ValueError('Invalid recipe index; regenerate using prepare_data.py.')
    return rows

def write_recipe_index(rows, path):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
            temp = Path(f.name)
            json.dump(rows, f, ensure_ascii=False, separators=(',', ':'))
        os.replace(temp, path)
    finally:
        if temp is not None and temp.exists(): temp.unlink()

def kaggle_csv():
    import kagglehub
    folder = Path(kagglehub.dataset_download('luigimatteo/recipenlg'))
    files = sorted(folder.rglob('*.csv'))
    if not files: raise FileNotFoundError('RecipeNLG CSV not found; see README.')
    return next((p for p in files if 'full_dataset' in p.name.lower()), files[0])

def load_recipes():
    path = recipe_index_path()
    if path.exists(): return read_recipe_index(path)
    if local_only() or os.getenv('RECIPE_INDEX_PATH'):
        raise FileNotFoundError('Prepared RecipeNLG index missing; see data/README.md.')
    rows = load_csv(kaggle_csv())
    # Persist the processed index on this server; never require write access to generate.
    try: write_recipe_index(rows, path)
    except OSError: print('RecipeNLG index could not be saved; using in-memory rows.', flush=True)
    return rows

def rank(recipes, pantry, excluded=(), k=5):
    # pantry maps ingredient to days remaining, or None for unknown.
    pantry={n:d for n,d in pantry.items() if d is None or d>=0}
    excluded={normalize(x) for x in excluded}
    results=[]
    for r in recipes:
        if normalize(r['title']) in excluded: continue
        found=set(); missing=[]
        for ing in r['ner']:
            hits=[n for n in pantry if matches(ing,n)]
            if hits: found.add(min(hits,key=lambda n: pantry[n] if pantry[n] is not None else 100000))
            else: missing.append(ing)
        if not found: continue
        urgency=sum(1/(1+pantry[n]) for n in found if pantry[n] is not None)
        score=4*urgency+2*len(found)/max(1,len(pantry))-.2*len(missing)
        results.append({'recipe':r,'score':round(score,3),'matched':sorted(found),'missing':missing})
    return sorted(results,key=lambda x:x['score'],reverse=True)[:k]
