"""Tests for every-model."""
import os, tempfile, unittest
from every_model.core import EveryModel, DataSource

class TestEveryModel(unittest.TestCase):
    def setUp(self):
        self.db = os.path.join(tempfile.mkdtemp(), "test.db")
        self.em = EveryModel(self.db)

    def test_sources_seeded(self):
        sources = self.em.list_sources()
        self.assertTrue(len(sources) >= 10)

    def test_sources_filter_free(self):
        free = self.em.list_sources(access_filter="free")
        self.assertTrue(all(s["access"] == "free" for s in free))

    def test_stats_empty(self):
        s = self.em.stats()
        self.assertEqual(s["total_vehicles"], 0)
        self.assertTrue(s["total_sources"] > 0)

    def test_search_empty(self):
        results = self.em.search("toyota")
        self.assertEqual(len(results), 0)

class TestCLI(unittest.TestCase):
    def test_sources(self):
        from every_model.cli import main
        main(["sources"])

    def test_stats(self):
        from every_model.cli import main
        main(["stats"])

if __name__ == "__main__":
    unittest.main()
