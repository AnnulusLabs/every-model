import unittest
from every_model.core import EveryModel

class TestSmoke(unittest.TestCase):
    def test_import(self):
        em = EveryModel(":memory:")
        self.assertIsNotNone(em)

if __name__ == "__main__":
    unittest.main()
