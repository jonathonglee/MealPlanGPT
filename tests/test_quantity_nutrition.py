import unittest
from datetime import date,timedelta
from unittest.mock import patch
from inventory import grams,allocate,pantry_days
from structured import validate_recipe,render_recipe
from nutrition import analyze,check_targets,nutrient_values,NUTRIENTS,match_score
from smart_kitchen import export_pantry,parse_pantry
from cookbook import entry,export_book,parse_book

TODAY=date(2026,12,7)
def batch(q,days=1,name='Chicken',unit='g'):
    return {'Ingredient':name,'Expiration':None if days is None else TODAY+timedelta(days=days),'Quantity':q,'Unit':unit}
def recipe(q=200,name='Chicken',servings=2):
    return {'title':'Chicken bowl','servings':servings,'minutes':20,'ingredients':[{'name':name,'grams':q,'measure':'','pantry_name':name,'food_query':'chicken breast raw'}],'directions':['Cook thoroughly.'],'reference_ids':['1','fake'],'notes':''}
def mock_food(key,query):
    return {'id':123,'description':'Chicken breast raw','score':1.,'per100':{'calories':120,'protein':23,'carbs':0,'fat':3,'fiber':0,'sugar':0,'sodium':50}}

class InventoryTests(unittest.TestCase):
    def test_units(self): self.assertAlmostEqual(grams(1,'lb'),453.59237)
    def test_fifo(self):
        original=[batch(100,3),batch(100,1)]
        ledger,report=allocate(original,recipe(150),TODAY)
        self.assertEqual([r['Quantity'] for r in ledger],[50,0]); self.assertEqual(original[0]['Quantity'],100); self.assertEqual(report[0]['purchase_g'],0)
    def test_expired_and_shortage(self):
        ledger,r=allocate([batch(200,-1),batch(50)],recipe(),TODAY)
        self.assertEqual(r[0]['purchase_g'],150); self.assertEqual(ledger[0]['Quantity'],200)
    def test_unknown(self):
        ledger,r=allocate([batch(None),batch(50)],recipe(),TODAY)
        self.assertEqual(r[0]['unknown_g'],150); self.assertEqual(r[0]['purchase_g'],0); self.assertIsNone(ledger[0]['Quantity'])
    def test_pantry_dates(self):
        self.assertEqual(pantry_days([batch(0),batch(20,3),batch(30,1),batch(20,-1)],TODAY),{'Chicken':1})
    def test_import_multiple_batches(self):
        original=[batch(200,1),batch(300,2)]; self.assertEqual(parse_pantry(export_pantry(original)),original)
    def test_bad_quantity(self):
        with self.assertRaises(ValueError): grams(float('nan'),'g')

class StructuredTests(unittest.TestCase):
    def test_reference_filter(self): self.assertEqual(validate_recipe(recipe(),{'1'})['reference_ids'],['1'])
    def test_invalid_weight(self):
        with self.assertRaises(ValueError): validate_recipe(recipe(-1))
    def test_render(self): self.assertIn('200 g Chicken',render_recipe(recipe()))
    def test_cookbook_roundtrip(self):
        r=entry(render_recipe(recipe()),recipe()); self.assertEqual(parse_book(export_book([r])),[r])

class NutritionTests(unittest.TestCase):
    def test_per_serving(self):
        n=analyze(recipe(300), 'test',mock_food)['per_serving']; self.assertEqual(n['calories'],180); self.assertEqual(n['protein'],34.5)
    def test_limits(self):
        n=analyze(recipe(300),'test',mock_food)
        self.assertEqual([x['Status'] for x in check_targets(n,{'calories_max':180,'protein_min':30,'carbs_max':5})],['Meets']*3)
        self.assertEqual(check_targets(n,{'protein_min':40})[0]['Status'],'Misses')
    def test_missing_not_zero(self):
        n=analyze(recipe(), 'test',lambda *a:None)
        self.assertIsNone(n['per_serving']['carbs']); self.assertEqual(check_targets(n,{'carbs_max':10})[0]['Status'],'Unknown')
    def test_missing_specific_nutrient(self):
        def food(*a):
            f=mock_food(*a); f['per100']['sodium']=None; return f
        r=analyze(recipe(),'test',food); self.assertIsNone(r['per_serving']['sodium']); self.assertEqual(r['per_serving']['protein'],23)
    def test_nutrient_units(self):
        v=nutrient_values({'foodNutrients':[{'nutrientId':1008,'value':400,'unitName':'kJ'},{'nutrientId':1003,'value':23,'unitName':'G'}]})
        self.assertIsNone(v['calories']); self.assertEqual(v['protein'],23)
    def test_penalty(self):
        from nutrition import goal_penalty
        n=analyze(recipe(300),'test',mock_food)
        self.assertLess(goal_penalty(check_targets(n,{'protein_min':30})),goal_penalty(check_targets(n,{'protein_min':40})))
    def test_smaller_miss_preferred(self):
        from nutrition import goal_penalty
        self.assertLess(goal_penalty(check_targets({'per_serving':{'calories':850}},{'calories_max':800})),goal_penalty(check_targets({'per_serving':{'calories':1000}},{'calories_max':800})))

if __name__=='__main__': unittest.main()
