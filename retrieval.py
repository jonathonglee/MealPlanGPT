"""RecipeNLG loading and expiration-aware lexical retrieval."""
import ast, json, re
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

def load_recipes():
    path=Path(__file__).parent/'data'/'recipes.json'
    if path.exists():
        rows=json.loads(path.read_text(encoding='utf-8'))
        if not rows: raise ValueError('Empty recipe index.')
        return rows
    import kagglehub
    folder=Path(kagglehub.dataset_download('luigimatteo/recipenlg'))
    files=list(folder.rglob('*.csv'))
    if not files: raise FileNotFoundError('RecipeNLG CSV not found; see README for manual preparation.')
    return load_csv(next((p for p in files if 'full_dataset' in p.name.lower()),files[0]))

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
