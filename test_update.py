import unittest
from update import parse
class Tests(unittest.TestCase):
    def test_chase(self):
        html='<h2>Maximize your spend with rotating 5%</h2><h3>OCT-DEC</h3>2026 CURRENT Quarter<ul><li>Grocery Stores (excluding Walmart® and Target®)*</li><li>Dining</li><li>American Red Cross®</li></ul>Activate starting September 15<h3>JAN-MAR</h3>2027 NEXT Quarter<ul><li>Coming Soon</li></ul>Activate starting December 15'
        self.assertEqual(parse(html,'flex'),{'2026-Q4':['american red cross','dining','groceries']})
    def test_discover(self):
        html='<h2>October to December 2026 Oct (October)-Dec (December)</h2><h3>Restaurants, Entertainment and Utilities</h3><h2>January to March 2027</h2><h3>Grocery Stores, Home Improvement Stores and Department Stores</h3><h2>April to June 2027</h2><h3>Coming Soon</h3>'
        self.assertEqual(parse(html,'discover')['2027-Q1'],['department stores','groceries','home improvement'])
    def test_unknown(self):
        with self.assertRaises(ValueError): parse('<h2>January to March 2027</h2><h3>Restaurants and Mystery Stores</h3>','discover')
    def test_empty(self):
        with self.assertRaises(ValueError): parse('<h1>Access denied</h1>','discover')
