"""Local USDA retrieval and deterministic nutrient arithmetic."""
import json, math, re
from nutrition_catalog import lookup, SOURCE

NUTRIENTS={'calories':(1008,2048,2047),'protein':(1003,), 'carbs':(1005,), 'fat':(1004,), 'fiber':(1079,), 'sugar':(2000,1063), 'sodium':(1093,)}
LABELS={'calories':'Calories (kcal)','protein':'Protein (g)','carbs':'Carbohydrates (g)','fat':'Fat (g)','fiber':'Fiber (g)','sugar':'Sugar (g)','sodium':'Sodium (mg)'}
LIMITS={'calories_max':('calories','max'),'protein_min':('protein','min'),'carbs_max':('carbs','max'),'fat_max':('fat','max'),'fiber_min':('fiber','min'),'sodium_max':('sodium','max')}

def words(text): return set(re.findall(r'[a-z0-9]+',text.lower()))-{'and','or','with','of','the','food'}

def match_score(query, desc):
    q,d=words(query),words(desc)
    if not q or not d: return 0
    return 0.85*len(q&d)/len(q)+0.15*len(q&d)/len(q|d)

def nutrient_values(food):
    vals={}
    for n in food.get('foodNutrients',[]):
        ident=n.get('nutrientId'); amount=n.get('value'); unit=str(n.get('unitName','')).upper()
        if type(amount) not in (int,float) or not math.isfinite(amount) or amount<0: continue
        vals[ident]=(amount,unit)
    result={}
    for name,ids in NUTRIENTS.items():
        expected='KCAL' if name=='calories' else 'MG' if name=='sodium' else 'G'
        result[name]=next((vals[i][0] for i in ids if i in vals and vals[i][1]==expected),None)
    return result

def analyze(recipe, source_context=None, resolver=lookup):
    totals={n:0. for n in NUTRIENTS}; counts={n:0 for n in NUTRIENTS}; sources=[]
    missing={n:[] for n in NUTRIENTS}
    for i in recipe['ingredients']:
        try: food=resolver(source_context,i['food_query'])
        except Exception: food=None
        if not food:
            for n in NUTRIENTS: missing[n].append(i['name'])
            sources.append({'ingredient':i['name'],'query':i['food_query'],'grams':i['grams'],'status':'No reliable local nutrition match / dataset unavailable','missing_nutrients':list(NUTRIENTS)})
            continue
        src={'ingredient':i['name'],'query':i['food_query'],'grams':i['grams'],'status':'Estimated match','fdc_id':food['id'],'description':food['description'],'match_score':food['score'],'source':SOURCE,'missing_nutrients':[]}
        if food.get('match_note'): src['match_note']=food['match_note']
        for n in NUTRIENTS:
            v=food['per100'].get(n)
            if type(v) not in (int,float) or not math.isfinite(v) or v<0:
                missing[n].append(i['name']); src['missing_nutrients'].append(n)
            else:
                totals[n]+=v*i['grams']/100; counts[n]+=1
        sources.append(src)
    servings=recipe['servings']
    return {'per_serving':{n:None if missing[n] else v/servings for n,v in totals.items()},
            'known_subtotal':{n:v/servings if counts[n] else None for n,v in totals.items()},
            'missing_by_nutrient':missing,'known_counts':counts,'ingredient_count':len(recipe['ingredients']), 'sources':sources}

def check_targets(result, targets):
    values=result.get('per_serving',{}); checks=[]
    for name,(nutrient,direction) in LIMITS.items():
        if targets.get(name) is None: continue
        goal=targets[name]; actual=values.get(nutrient)
        status='Unknown' if actual is None else 'Meets' if (actual<=goal if direction=='max' else actual>=goal) else 'Misses'
        checks.append({'Nutrient':LABELS[nutrient],'Rule':('≤' if direction=='max' else '≥')+f' {goal:g}','Estimate':actual,'Status':status})
    return checks

def goal_penalty(checks):
    """Prefer fewer failures/unknowns, then smaller relative known misses."""
    severity=sum(2 if c['Status']=='Unknown' else 1 if c['Status']=='Misses' else 0 for c in checks)
    distance=0.0
    for c in checks:
        if c['Status']=='Misses':
            target=float(c['Rule'][2:]); distance+=abs(c['Estimate']-target)/max(target,1)
    return severity,distance
