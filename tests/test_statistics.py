import math
import unittest

from scipy.optimize import brentq
from scipy.stats import poisson

from acceptance_sampling.statistics import (
    operating_ratio_for_ac,
    poisson_acceptance_probability,
    safe_ratio,
    select_acceptance_number,
    solve_np_value,
)


class StatisticsTests(unittest.TestCase):
    def test_zero_acceptance_number_has_closed_form(self):
        self.assertAlmostEqual(solve_np_value(0, 0.95), -math.log(0.95), places=14)
        self.assertAlmostEqual(solve_np_value(0, 0.10), -math.log(0.10), places=14)
        self.assertAlmostEqual(operating_ratio_for_ac(0, 0.05, 0.10), 44.8905674804)

    def test_np_values_match_independent_cdf_roots(self):
        for ac in (1, 7, 25):
            for probability in (0.95, 0.10):
                with self.subTest(ac=ac, probability=probability):
                    expected = brentq(lambda mean: poisson.cdf(ac, mean) - probability, 0, 100)
                    self.assertAlmostEqual(solve_np_value(ac, probability), expected, places=10)

    def test_inverse_preserves_probability_near_one(self):
        probability = math.nextafter(1.0, 0.0)
        self.assertTrue(math.isclose(solve_np_value(0, probability), -math.log(probability), rel_tol=1e-13))

    def test_acceptance_probability(self):
        self.assertEqual(poisson_acceptance_probability(2, 0), 1.0)
        self.assertAlmostEqual(poisson_acceptance_probability(2, 3), math.exp(-3) * (1 + 3 + 9 / 2))

    def test_selects_nearest_or_row_and_handles_table_ends(self):
        ac, ratio = select_acceptance_number(3.0, 0.05, 0.10)
        self.assertEqual(ac, 7)
        self.assertAlmostEqual(ratio, 2.9569049148294306)
        self.assertEqual(select_acceptance_number(100, 0.05, 0.10)[0], 0)
        self.assertEqual(select_acceptance_number(1.00005, 0.05, 0.10)[0], 500)

    def test_invalid_statistics_inputs(self):
        for ac in (-1, 1.5, True):
            with self.subTest(ac=ac), self.assertRaises(ValueError):
                solve_np_value(ac, 0.95)
            with self.subTest(ac=ac), self.assertRaises(ValueError):
                poisson_acceptance_probability(ac, 3)
        for value in (-1, math.inf, math.nan):
            with self.subTest(mean=value), self.assertRaises(ValueError):
                poisson_acceptance_probability(1, value)
        for value in (0, 1, math.nan):
            with self.subTest(probability=value), self.assertRaises(ValueError):
                solve_np_value(1, value)
        for value in (0.9, 1, math.nan):
            with self.subTest(ratio=value), self.assertRaises(ValueError):
                select_acceptance_number(value, 0.05, 0.1)
        with self.assertRaises(ValueError):
            select_acceptance_number(3, 0.05, 0.1, max_ac=-1)

    def test_ratio_preserves_small_nonzero_denominator(self):
        self.assertAlmostEqual(safe_ratio(1e-20, 2e-21), 5.0)
        self.assertEqual(safe_ratio(1, 0), math.inf)
