"""Portable personal cookbook, independent of AI and Streamlit."""
import hashlib,json,re
from datetime import date
MAX_RECIPES=200

def title_for(text):
    for line in text.splitlines():
        if line.startswith('#'):
            return line.lstrip('# ').strip('* ')[:150]
    match=re.search(r'\*\*(.+?)\*\*',text)
    return (match.group(1) if match else text.strip().split('\n')[0])[:150] or 'Untitled recipe'

def entry(text, structured=None):
    result={'id':hashlib.sha256(text.strip().encode()).hexdigest()[:24],'title':title_for(text),'recipe':text.strip(),'favorite':False,'notes':'','saved':date.today().isoformat()}
    if structured is not None:
        from structured import validate_recipe
        result['structured']=validate_recipe(structured)
    return result

def parse_book(raw):
    if len(raw)>5_000_000: raise ValueError('Cookbook exceeds 5 MB.')
    obj=json.loads(raw)
    if not isinstance(obj,dict) or obj.get('version')!=1 or not isinstance(obj.get('recipes'),list): raise ValueError('Invalid cookbook format.')
    if len(obj['recipes'])>MAX_RECIPES: raise ValueError('Too many recipes.')
    result={}
    for r in obj['recipes']:
        if not isinstance(r,dict) or not isinstance(r.get('recipe'),str) or not 0<len(r['recipe'])<=30000: raise ValueError('Invalid recipe.')
        x=entry(r['recipe'],r.get('structured'))
        for field,limit in [('title',150),('notes',4000),('saved',30)]:
            if isinstance(r.get(field),str): x[field]=r[field][:limit]
        x['favorite']=r.get('favorite') is True
        result[x['id']]=x
    return list(result.values())

def export_book(book):
    return json.dumps({'version':1,'recipes':book},ensure_ascii=False,indent=2)

def context(book):
    return [{'title':r['title'],'favorite':r['favorite'],'recipe':r['recipe'][:2500]} for r in sorted(book,key=lambda r:not r['favorite'])[:8]]
