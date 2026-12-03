import unittest
from datetime import date
from smart_kitchen import export_pantry,parse_pantry,shopping_items
class SmartKitchenTests(unittest.TestCase):
    def test_roundtrip(self):
        rows=[{'Ingredient':'rice','Expiration':None},{'Ingredient':'milk','Expiration':date(2026,12,8)}]
        self.assertEqual(parse_pantry(export_pantry(rows)),rows)
    def test_invalid(self):
        with self.assertRaises(ValueError): parse_pantry('{"version":1,"pantry":[{"Ingredient":"milk","Expiration":"bad"}]}')
    def test_shopping(self):
        self.assertEqual(shopping_items('# Meal\n## Additional ingredients needed\n- Oil\n- Salt\n## Directions\n- Cook'),['Oil','Salt'])
    def test_none(self):
        self.assertEqual(shopping_items('**Additional ingredients needed:**\n- None\n## Directions'),[])
