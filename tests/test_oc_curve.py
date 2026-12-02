import math
import unittest

import numpy as np
from scipy.stats import poisson

from acceptance_sampling.oc_curve import oc_curve


class OCCurveTests(unittest.TestCase):
    def test_curve_matches_poisson_and_contains_endpoints(self):
        rates, probabilities = oc_curve(197, 7, 0.06, 4)
        np.testing.assert_allclose(rates, [0, 0.02, 0.04, 0.06])
        self.assertEqual(probabilities[0], 1.0)
        self.assertTrue(np.all(np.diff(probabilities) < 0))
        np.testing.assert_allclose(probabilities, poisson.cdf(7, 197 * rates))
        self.assertAlmostEqual(probabilities[-1], 0.09766745779613066)

    def test_invalid_curve_inputs(self):
        invalid = {
            "sample_size": (0, 2.5, math.inf, 2**53),
            "acceptance_number": (-1, 0.5, 10),
            "max_defective_rate": (0, 1, math.nan),
            "points": (0, 1, 2.5, True),
        }
        for key, values in invalid.items():
            for value in values:
                args = {"sample_size": 10, "acceptance_number": 1}
                args[key] = value
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    oc_curve(**args)
