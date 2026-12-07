"""Synthetic CSV fixture tests; no live download or actual food data is implied."""
import tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from nutrition_catalog import build_index, candidates, lookup, nutrition_context, score, SOURCE
from nutrition import analyze, check_targets

class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        path=Path(self.tmp.name)/'fixture.zip'
        with zipfile.ZipFile(path,'w') as z:
            z.writestr('fixture/food.csv','fdc_id,data_type,description\n1,sr_legacy_food,"Chicken, breast, raw"\n2,sr_legacy_food,"Chicken, breast, cooked, roasted"\n3,branded_food,Other\n')
            z.writestr('fixture/nutrient.csv','id,unit_name\n1008,KCAL\n1003,G\n1005,G\n1093,MG\n2000,G\n2048,KCAL\n1004,MG\n')
            z.writestr('fixture/food_nutrient.csv','fdc_id,nutrient_id,amount\n1,1008,120\n1,2048,999\n1,1003,23\n1,1005,0\n1,1004,9\n1,1093,50\n2,1008,165\n2,1003,31\n3,1008,10\n')
        self.rows=build_index(path)
        self.patcher=patch('nutrition_catalog.catalog_status',return_value=(self.rows,None)); self.patcher.start();self.addCleanup(self.patcher.stop)
        candidates.cache_clear(); self.addCleanup(candidates.cache_clear)
    def test_extract_and_filter(self):
        self.assertEqual(len(self.rows),2); self.assertEqual(self.rows[0]['per100']['calories'],120)
    def test_unit_mismatch_not_zero(self):
        self.assertIsNone(self.rows[0]['per100']['fat']);self.assertEqual(self.rows[0]['per100']['carbs'],0)
    def test_raw_and_cooked(self):
        self.assertEqual(lookup(None,'chicken breast raw')['id'],1);self.assertEqual(lookup(None,'chicken breast roasted')['id'],2)
    def test_no_unrelated_match(self): self.assertIsNone(lookup(None,'chicken broth raw'))
    def test_grounding_context(self):
        x=nutrition_context(['chicken breast raw'])[0]['candidates'][0]; self.assertEqual(x['fdc_id'],1);self.assertEqual(x['per_100g']['protein'],23)
    def test_keyless_calculation(self):
        r=analyze({'servings':2,'ingredients':[{'name':'Chicken','food_query':'chicken breast raw','grams':300}]})
        self.assertEqual(r['per_serving']['calories'],180); self.assertEqual(r['per_serving']['protein'],34.5)
        self.assertEqual(r['sources'][0]['source'],SOURCE);self.assertEqual(check_targets(r,{'protein_min':30})[0]['Status'],'Meets')
    def test_unknown_on_missing_record(self):
        r=analyze({'servings':1,'ingredients':[{'name':'Unmatched','food_query':'xyzzy','grams':100}]})
        self.assertEqual(check_targets(r,{'calories_max':800})[0]['Status'],'Unknown')
    def test_qualifier_rejection(self): self.assertEqual(score('salted butter','butter unsalted'),0)
