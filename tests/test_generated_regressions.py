import unittest
from tools.fuzz_static import run
class GeneratedRegressions(unittest.TestCase):
    def test_seeded_literal_mutations_and_noise(self):
        report=run(20261223,100,200)
        self.assertEqual(report['failures'],[])
        self.assertEqual(report['stats'],{'valid':100,'mutated':100,'ignored_data':10,'noise':200})
