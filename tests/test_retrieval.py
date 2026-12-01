import unittest
from retrieval import rank,matches
class TestRetrieval(unittest.TestCase):
    def test_urgency(self):
        rows=[{'title':'Rice','ner':['rice']},{'title':'Spinach','ner':['spinach']}]
        self.assertEqual(rank(rows,{'rice':180,'spinach':1})[0]['recipe']['title'],'Spinach')
    def test_expired(self):
        self.assertEqual(rank([{'title':'Egg','ner':['egg']}],{'egg':-1}),[])
    def test_phrase(self):
        self.assertTrue(matches('chicken','chicken breast')); self.assertFalse(matches('rice','licorice'))
    def test_unknown(self):
        self.assertTrue(rank([{'title':'Rice','ner':['rice']}],{'rice':None}))
if __name__=='__main__': unittest.main()
