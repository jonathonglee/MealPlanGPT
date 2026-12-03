import unittest
from cookbook import entry,export_book,parse_book,context
class CookbookTests(unittest.TestCase):
    def test_roundtrip(self):
        r=entry('# Rice bowl\nDirections'); r['favorite']=True; r['notes']='Less salt'
        self.assertEqual(parse_book(export_book([r]).encode()),[r])
    def test_duplicate(self):
        r=entry('# Rice'); self.assertEqual(len(parse_book(export_book([r,r]).encode())),1)
    def test_invalid(self):
        with self.assertRaises(ValueError): parse_book(b'{}')
    def test_context(self):
        a=entry('A'); b=entry('B'); b['favorite']=True
        self.assertEqual(context([a,b])[0]['title'],'B')
