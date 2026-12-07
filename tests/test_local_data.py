import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import retrieval as r
import nutrition_catalog as n

ROWS=[{'id':'1','title':'Test','ingredients':['rice'],'directions':['cook'],'ner':['rice']}]
class LocalDataTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'recipes.json'
        self.addCleanup(n.catalog_status.cache_clear); n.catalog_status.cache_clear()
    def test_local_recipe_no_download(self):
        r.write_recipe_index(ROWS,self.path)
        with patch.object(r,'RECIPE_INDEX',self.path),patch.dict(os.environ,{},clear=True),patch.object(r,'kaggle_csv',side_effect=AssertionError('download')):
            self.assertEqual(r.load_recipes(),ROWS)
    def test_download_persists(self):
        with patch.object(r,'RECIPE_INDEX',self.path),patch.dict(os.environ,{},clear=True),patch.object(r,'kaggle_csv',return_value='fake'),patch.object(r,'load_csv',return_value=ROWS):
            self.assertEqual(r.load_recipes(),ROWS)
            self.assertEqual(r.read_recipe_index(self.path),ROWS)
    def test_local_only_missing(self):
        with patch.object(r,'RECIPE_INDEX',self.path),patch.dict(os.environ,{'MEALPLAN_LOCAL_ONLY':'1'},clear=True),patch.object(r,'kaggle_csv',side_effect=AssertionError('download')):
            with self.assertRaises(FileNotFoundError): r.load_recipes()
    def test_private_path_no_fallback(self):
        with patch.dict(os.environ,{'RECIPE_INDEX_PATH':str(self.path)},clear=True),patch.object(r,'kaggle_csv',side_effect=AssertionError('download')):
            with self.assertRaises(FileNotFoundError): r.load_recipes()
    def test_bad_index(self):
        self.path.write_text('[]')
        with self.assertRaises(ValueError): r.read_recipe_index(self.path)
    def test_nutrition_local_only(self):
        with patch.object(n,'INDEX',self.path),patch.object(n,'ARCHIVE',self.path.with_suffix('.zip')),patch.dict(os.environ,{'MEALPLAN_LOCAL_ONLY':'1'},clear=True),patch.object(n,'download_archive',side_effect=AssertionError('download')):
            self.assertEqual(n.catalog_status(),([], 'FileNotFoundError'))
    def test_nutrition_prepared(self):
        foods=[{'id':1,'description':'test','per100':{'calories':1}}]
        self.path.write_text(json.dumps({'source':n.SOURCE,'foods':foods}))
        with patch.object(n,'INDEX',self.path),patch.dict(os.environ,{'MEALPLAN_LOCAL_ONLY':'1'},clear=True),patch.object(n,'download_archive',side_effect=AssertionError('download')):
            self.assertEqual(n.catalog_status(),(foods,None))
