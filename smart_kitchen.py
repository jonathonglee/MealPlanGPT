"""Portable pantry and shopping-list helpers."""
import json,re
from datetime import date

def export_pantry(rows):
    return json.dumps({'version':2,'pantry':[{'Ingredient':r['Ingredient'],'Expiration':r['Expiration'].isoformat() if r['Expiration'] else None, **({'Quantity':r.get('Quantity'),'Unit':r.get('Unit','g')} if 'Quantity' in r else {})} for r in rows]},indent=2)

def parse_pantry(raw):
    from inventory import grams, FACTORS
    if len(raw)>1_000_000: raise ValueError('Pantry file too large.')
    obj=json.loads(raw)
    if not isinstance(obj,dict) or obj.get('version') not in (1,2) or not isinstance(obj.get('pantry'),list) or len(obj['pantry'])>500: raise ValueError('Invalid pantry file.')
    result=[]; seen=set()
    for r in obj['pantry']:
        if not isinstance(r,dict) or not isinstance(r.get('Ingredient'),str): raise ValueError('Invalid ingredient.')
        n=r['Ingredient'].strip(); d=r.get('Expiration')
        if not n or len(n)>150 or (d is not None and not isinstance(d,str)): raise ValueError('Invalid pantry entry.')
        d=date.fromisoformat(d) if d is not None else None
        item={'Ingredient':n,'Expiration':d}
        if 'Quantity' in r:
            q=r['Quantity']; u=r.get('Unit','g')
            if u not in FACTORS or (q is not None and type(q) not in (int,float)): raise ValueError('Invalid quantity or unit.')
            grams(q,u); item.update(Quantity=q,Unit=u)
        if obj['version']==1 and n.casefold() in seen: continue
        seen.add(n.casefold()); result.append(item)
    return result

def shopping_items(text):
    active=False; items=[]
    for line in text.splitlines():
        s=line.strip(); heading=s.strip('#* :').casefold()
        if re.match(r'^(additional ingredients needed|missing ingredients|shopping list)\b',heading): active=True; continue
        if active:
            if s.startswith('#') or (s.startswith('**') and not s.startswith('**-')) or re.match(r'^(directions|steps|expiration priorities|instructions)\b',heading): break
            m=re.match(r'^[-*•]\s+(.+)',s)
            if m:
                item=m.group(1).strip().replace('**','')
                if item.casefold().rstrip('.') not in ('none','none needed','no additional ingredients needed','n/a'): items.append(item[:250])
    return list(dict.fromkeys(items))[:50]
