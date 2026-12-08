import unittest
from datetime import date, timedelta
from planner import schedule, plan_meals, combined_shopping, rescued_items, MAX_MEALS

START = date(2026, 12, 8)


def ing(name, grams, pantry=''):
    return {'name': name, 'grams': grams, 'measure': '', 'pantry_name': pantry, 'food_query': name}


def recipe(title, *ings):
    return {'title': title, 'servings': 2, 'minutes': 30, 'ingredients': list(ings),
            'directions': ['Cook.'], 'reference_ids': [], 'notes': ''}


def pantry():
    return [{'Ingredient': 'chicken breast', 'Expiration': START + timedelta(days=1), 'Quantity': 600, 'Unit': 'g'},
            {'Ingredient': 'spinach', 'Expiration': START, 'Quantity': 200, 'Unit': 'g'},
            {'Ingredient': 'rice', 'Expiration': None, 'Quantity': None, 'Unit': 'g'}]


class FakeMaker:
    """Records what each call saw and returns a recipe using the chicken."""
    def __init__(self, fail_on=None):
        self.calls = []; self.fail_on = fail_on

    def __call__(self, ledger, when, meal, request, avoid):
        self.calls.append({'ledger': [dict(r) for r in ledger], 'when': when, 'meal': meal, 'avoid': list(avoid)})
        if self.fail_on is not None and len(self.calls) == self.fail_on:
            raise RuntimeError('boom')
        n = len(self.calls)
        return recipe(f'Meal {n}', ing('chicken breast', 400, 'chicken breast'), ing('spinach', 150, 'spinach'),
                      ing('rice', 200, 'rice'), ing('lemon', 50)), None, []


class PlannerTests(unittest.TestCase):
    def test_schedule_orders_meals_and_days(self):
        slots = schedule(START, 2, ['Dinner', 'Breakfast'])
        self.assertEqual(slots, [(START, 'Breakfast'), (START, 'Dinner'),
                                 (START + timedelta(days=1), 'Breakfast'), (START + timedelta(days=1), 'Dinner')])

    def test_schedule_limits(self):
        with self.assertRaises(ValueError): schedule(START, 0, ['Dinner'])
        with self.assertRaises(ValueError): schedule(START, 6, ['Dinner'])
        with self.assertRaises(ValueError): schedule(START, 2, [])
        with self.assertRaises(ValueError): schedule(START, 4, ['Breakfast', 'Lunch', 'Dinner'])
        self.assertEqual(len(schedule(START, 5, ['Lunch', 'Dinner'])), MAX_MEALS)

    def test_later_meals_see_depleted_pantry_and_later_dates(self):
        maker = FakeMaker()
        result = plan_meals(pantry(), START, 3, ['Dinner'], maker)
        self.assertEqual([c['when'] for c in maker.calls], [START + timedelta(days=d) for d in range(3)])
        chicken = [next(r['Quantity'] for r in c['ledger'] if r['Ingredient'] == 'chicken breast') for c in maker.calls]
        self.assertEqual(chicken, [600, 200, 0])
        spinach = [next(r['Quantity'] for r in c['ledger'] if r['Ingredient'] == 'spinach') for c in maker.calls]
        self.assertEqual(spinach[:2], [200, 50])  # day 2 spinach is past date, so not deducted again
        self.assertEqual(len(result['meals']), 3)
        self.assertIsNone(result['error'])

    def test_original_pantry_unchanged(self):
        inv = pantry(); before = [dict(r) for r in inv]
        plan_meals(inv, START, 2, ['Dinner'], FakeMaker())
        self.assertEqual(inv, before)

    def test_avoid_titles_accumulate(self):
        maker = FakeMaker()
        plan_meals(pantry(), START, 3, ['Dinner'], maker, avoid=['Old meal'])
        self.assertEqual(maker.calls[2]['avoid'], ['Old meal', 'Meal 1', 'Meal 2'])

    def test_rescued_items_only_counts_urgent_valid_stock(self):
        result = plan_meals(pantry(), START, 3, ['Dinner'], FakeMaker())
        self.assertEqual(result['meals'][0]['rescued'], ['chicken breast', 'spinach'])
        self.assertEqual(result['meals'][1]['rescued'], ['chicken breast'])  # spinach expired by day 2
        self.assertEqual(result['meals'][2]['rescued'], [])  # chicken used up and past date
        self.assertEqual(rescued_items(result['meals']), ['chicken breast', 'spinach'])

    def test_combined_shopping_merges_across_meals(self):
        result = plan_meals(pantry(), START, 3, ['Dinner'], FakeMaker())
        lines = combined_shopping(result['meals'])
        self.assertIn('150 g lemon', lines)
        self.assertIn('600 g chicken breast', lines)  # 200 short on day 2, 400 on day 3 (past date)
        self.assertTrue(any(l.startswith('Check stock') and 'rice' in l for l in lines))

    def test_failure_keeps_finished_meals(self):
        result = plan_meals(pantry(), START, 3, ['Dinner'], FakeMaker(fail_on=2))
        self.assertEqual(len(result['meals']), 1)
        self.assertIn('Stopped at Dinner', result['error'])

    def test_progress_callback(self):
        seen = []
        plan_meals(pantry(), START, 2, ['Dinner'], FakeMaker(), on_progress=lambda *a: seen.append(a[:2]))
        self.assertEqual(seen, [(0, 2), (1, 2), (2, 2)])


if __name__ == '__main__':
    unittest.main()
