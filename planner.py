"""Multi-day meal planning on top of the single-recipe generator.

Each meal is generated against a simulated pantry: after a meal is planned, its
measured ingredients are deducted and the calendar moves forward, so later meals
see what is actually left and which items will have expired by then. The real
pantry is never changed here.
"""
from datetime import timedelta
from inventory import allocate, pantry_days
from retrieval import normalize

MAX_DAYS = 5
MAX_MEALS = 10
MEAL_ORDER = ['Breakfast', 'Lunch', 'Dinner']


def schedule(start, days, meal_types):
    """Ordered (date, meal_type) slots, capped at MAX_DAYS and MAX_MEALS."""
    if not 1 <= days <= MAX_DAYS:
        raise ValueError(f'Plan between 1 and {MAX_DAYS} days.')
    meals = [m for m in MEAL_ORDER if m in meal_types]
    if not meals:
        raise ValueError('Choose at least one meal type.')
    slots = [(start + timedelta(days=d), m) for d in range(days) for m in meals]
    if len(slots) > MAX_MEALS:
        raise ValueError(f'A plan can include up to {MAX_MEALS} meals. Choose fewer days or meal types.')
    return slots


def urgent_used(ledger, recipe, when, window=2):
    """Pantry items this meal uses that are within `window` days of their date."""
    days = pantry_days(ledger, when)
    by_norm = {normalize(n): (n, d) for n, d in days.items()}
    hits = []
    for i in recipe['ingredients']:
        key = normalize(i.get('pantry_name') or i['name'])
        if key in by_norm:
            name, d = by_norm[key]
            if d is not None and d <= window and name not in hits:
                hits.append(name)
    return hits


def plan_meals(inventory, start, days, meal_types, make, avoid=(), on_progress=None):
    """Generate a plan meal by meal.

    `make(ledger, when, meal_type, request, avoid)` must return
    (recipe, nutrition, refs) like app.make_recipe. On a failure the plan built so
    far is returned with an error message so a demo never loses finished meals.
    """
    slots = schedule(start, days, meal_types)
    ledger = [dict(r) for r in inventory]
    used = list(avoid)
    plan = []
    error = None
    for n, (when, meal) in enumerate(slots):
        if on_progress:
            on_progress(n, len(slots), when, meal)
        request = (f'Plan {meal.lower()} for day {(when - start).days + 1} of a {days}-day meal plan. '
                   'Use the soonest-expiring available ingredients first and make it clearly different '
                   'from the other planned meals.')
        try:
            recipe, nutrition, refs = make(ledger, when, meal, request, used[-30:])
        except Exception as exc:  # keep finished meals; surface the failure
            error = f'Stopped at {meal} on {when.isoformat()} ({type(exc).__name__}).'
            break
        rescued = urgent_used(ledger, recipe, when)
        ledger, report = allocate(ledger, recipe, when)
        plan.append({'date': when, 'meal_type': meal, 'recipe': recipe, 'nutrition': nutrition,
                     'report': report, 'refs': refs, 'rescued': rescued})
        used.append(recipe['title'])
    if on_progress:
        on_progress(len(plan), len(slots), None, None)
    return {'meals': plan, 'ledger': ledger, 'error': error, 'requested': len(slots)}


def combined_shopping(plan):
    """Merge every meal's shortages into one list (grams), largest first."""
    buy, check = {}, {}
    for meal in plan:
        for a in meal['report']:
            key = normalize(a['name'])
            if a['purchase_g'] > 1e-7:
                name, g = buy.get(key, (a['name'], 0.0))
                buy[key] = (name, g + a['purchase_g'])
            if a['unknown_g'] > 1e-7:
                name, g = check.get(key, (a['name'], 0.0))
                check[key] = (name, g + a['unknown_g'])
    lines = [f'{g:.0f} g {name}' for name, g in sorted(buy.values(), key=lambda x: -x[1])]
    lines += [f'Check stock: up to {g:.0f} g {name}' for name, g in sorted(check.values(), key=lambda x: -x[1])]
    return lines


def rescued_items(plan):
    """Unique soon-to-expire pantry items the plan uses, in order of first use."""
    seen = []
    for meal in plan:
        for n in meal['rescued']:
            if n not in seen:
                seen.append(n)
    return seen
