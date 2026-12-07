"""Structured recipe contract shared by generation and cookbook."""
import json, math
from retrieval import normalize

def obj(props):
    return {'type':'object','properties':props,'required':list(props),'additionalProperties':False}
S={'type':'string'}
INGREDIENT_SCHEMA=obj({'name':S,'grams':{'type':'number'},'measure':S,'pantry_name':S,'food_query':S})
RECIPE_SCHEMA=obj({'title':S,'servings':{'type':'integer'},'minutes':{'type':'integer'},'ingredients':{'type':'array','items':INGREDIENT_SCHEMA},'directions':{'type':'array','items':S},'reference_ids':{'type':'array','items':S},'notes':S})

def validate_recipe(r, allowed_refs=None):
    if not isinstance(r,dict) or not isinstance(r.get('title'),str) or not r['title'].strip() or len(r['title'])>200: raise ValueError('Invalid recipe title.')
    for name,maximum in [('servings',24),('minutes',1440)]:
        if type(r.get(name)) is not int or not 1<=r[name]<=maximum: raise ValueError('Invalid '+name)
    if not isinstance(r.get('ingredients'),list) or not 1<=len(r['ingredients'])<=40: raise ValueError('Invalid ingredients.')
    ingredients=[]
    for i in r['ingredients']:
        if not isinstance(i,dict): raise ValueError('Invalid ingredient.')
        for k in ('name','measure','pantry_name','food_query'):
            if not isinstance(i.get(k),str) or len(i[k])>250: raise ValueError('Invalid ingredient text.')
        if not i['name'].strip() or not i['food_query'].strip(): raise ValueError('Missing ingredient name or USDA search term.')
        n=i.get('grams')
        if type(n) not in (float,int) or not math.isfinite(n) or not 0<n<=50000: raise ValueError('Invalid ingredient mass.')
        ingredients.append({k:i[k] for k in ('name','grams','measure','pantry_name','food_query')})
    dirs=r.get('directions'); refs=r.get('reference_ids'); notes=r.get('notes')
    if not isinstance(dirs,list) or not 1<=len(dirs)<=40 or any(not isinstance(x,str) or not x.strip() or len(x)>2000 for x in dirs): raise ValueError('Invalid directions.')
    if not isinstance(refs,list) or len(refs)>30 or any(not isinstance(x,str) for x in refs): raise ValueError('Invalid references.')
    if not isinstance(notes,str) or len(notes)>4000: raise ValueError('Invalid notes.')
    return {'title':r['title'],'servings':r['servings'],'minutes':r['minutes'],'ingredients':ingredients,'directions':dirs,
            'reference_ids':list(dict.fromkeys(x for x in refs if allowed_refs is None or x in allowed_refs)), 'notes':notes}

def render_recipe(recipe, report=None):
    lines=['# '+recipe['title'],f"**Servings:** {recipe['servings']} · **Total time:** {recipe['minutes']} min",'## Ingredients']
    for i in recipe['ingredients']:
        measure=f" ({i['measure']})" if i['measure'] else ''
        lines.append(f"- {i['grams']:g} g {i['name']}{measure}")
    lines+=['## Additional ingredients needed']
    missing=[]
    if report is not None:
        for a in report:
            if a['purchase_g']>1e-7: missing.append(f"- {a['purchase_g']:.2f} g {a['name']}")
            if a['unknown_g']>1e-7: missing.append(f"- Check stock: up to {a['unknown_g']:.2f} g {a['name']}")
    else:
        missing=['- Review inventory before shopping.']
    lines+=missing or ['- None']
    lines+=['## Directions']+[f'{n}. {s}' for n,s in enumerate(recipe['directions'],1)]
    lines+=['## Notes',recipe['notes'] or 'Check ingredient condition and storage before cooking.']
    if recipe['reference_ids']: lines+=['**RecipeNLG reference IDs:** '+', '.join(recipe['reference_ids'])]
    else: lines+=['No RecipeNLG references cited.']
    return '\n\n'.join(lines)
