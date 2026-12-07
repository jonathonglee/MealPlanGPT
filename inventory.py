"""Mass-based, expiry-aware inventory. No guessed stock quantities."""
from datetime import date
from math import isfinite
from retrieval import normalize

FACTORS = {'g': 1, 'kg': 1000, 'oz': 28.349523125, 'lb': 453.59237}

def grams(quantity, unit):
    if quantity is None:
        return None
    if isinstance(quantity, bool) or unit not in FACTORS:
        raise ValueError('Use g, kg, oz or lb for inventory quantities.')
    n = float(quantity) * FACTORS[unit]
    if not isfinite(n) or n < 0:
        raise ValueError('Quantity must be finite and nonnegative.')
    return n

def active(row, when):
    return (row['Expiration'] is None or row['Expiration'] >= when) and row.get('Quantity') != 0

def pantry_days(rows, when):
    result = {}
    names = {}
    for r in rows:
        if not active(r, when): continue
        n = r['Ingredient']; norm = normalize(n)
        d = None if r['Expiration'] is None else (r['Expiration']-when).days
        if norm not in names:
            names[norm] = n; result[n] = d
        elif d is not None and (result[names[norm]] is None or d < result[names[norm]]):
            result[names[norm]] = d
    return result

def stock_context(rows, when):
    return [{'name':r['Ingredient'], 'grams':grams(r.get('Quantity'), r.get('Unit','g')),
             'days_remaining':None if r['Expiration'] is None else (r['Expiration']-when).days}
            for r in rows if active(r,when)]

def allocate(rows, recipe, when):
    """Return a new stock ledger and per-ingredient allocation. Unknown stock is never deducted."""
    ledger = [dict(r) for r in rows]; report = []
    for ingredient in recipe['ingredients']:
        name = ingredient['name']; needed = ingredient['grams']; remaining = needed
        # AI-proposed pantry alias is accepted only if present verbatim (normalized).
        alias = ingredient.get('pantry_name') or name
        matching = [r for r in ledger if normalize(r['Ingredient']) == normalize(alias) and active(r,when)]
        matching.sort(key=lambda r: r['Expiration'] or date.max)
        for r in matching:
            available = grams(r.get('Quantity'), r.get('Unit','g'))
            if available is None: continue
            used = min(available, remaining)
            r['Quantity'] = max(0, (available-used)/FACTORS[r.get('Unit','g')]); remaining -= used
            if remaining < 1e-7: remaining = 0; break
        uncertain = remaining if any(r.get('Quantity') is None for r in matching) else 0
        report.append({'name':name,'pantry_name':alias,'required_g':needed,'allocated_g':needed-remaining,
                       'unknown_g':uncertain,'purchase_g':remaining-uncertain})
    return ledger, report

