import math
import unittest
from unittest.mock import patch

from acceptance_sampling import design_sampling_plan


class PlannerTests(unittest.TestCase):
    def test_default_plan_and_candidate_rounding(self):
        plan = design_sampling_plan(0.02, 0.06, 0.05, 0.10)
        self.assertEqual((plan.sample_size, plan.acceptance_number), (197, 7))
        self.assertEqual(len(plan.steps), 7)
        self.assertEqual([row.sample_size for row in plan.candidates], list(range(196, 201)))
        self.assertTrue(all(row.sample_size > plan.acceptance_number for row in plan.candidates))

        def acceptance_probability(mean):
            return math.exp(-mean) * sum(mean**k / math.factorial(k) for k in range(8))

        self.assertAlmostEqual(acceptance_probability(plan.lambda_aql), 0.95)
        self.assertAlmostEqual(acceptance_probability(plan.lambda_lql), 0.10)
        distances = {}
        for row in plan.candidates:
            alpha = 1 - acceptance_probability(row.sample_size * 0.02)
            beta = acceptance_probability(row.sample_size * 0.06)
            self.assertAlmostEqual(row.alpha_actual, alpha)
            self.assertAlmostEqual(row.beta_actual, beta)
            distances[row.sample_size] = abs(alpha / beta - 0.5)
        self.assertEqual(plan.sample_size, min(distances, key=distances.get))

    def test_invalid_plan_inputs(self):
        defaults = (0.02, 0.06, 0.05, 0.10)
        for position, name in enumerate(("AQL", "LQL", "Alpha", "Beta")):
            for value in (-0.1, 0, 1, 2, math.inf, math.nan):
                args = list(defaults)
                args[position] = value
                with self.subTest(name=name, value=value), self.assertRaisesRegex(ValueError, name):
                    design_sampling_plan(*args)
        for lql in (0.02, 0.01):
            with self.subTest(lql=lql), self.assertRaisesRegex(ValueError, "LQL must be greater"):
                design_sampling_plan(0.02, lql, 0.05, 0.1)
        for alpha, beta in ((0.25, 0.75), (0.6, 0.5)):
            with self.subTest(alpha=alpha, beta=beta), self.assertRaisesRegex(ValueError, "sum"):
                design_sampling_plan(0.02, 0.06, alpha, beta)

    def test_tiny_producer_risk_survives_cdf_rounding(self):
        plan = design_sampling_plan(0.02, 0.06, 1e-20, 0.10)
        self.assertEqual(plan.sample_size, 2236)
        self.assertTrue(math.isclose(plan.alpha_actual, 1.0288545651827e-20, rel_tol=1e-10))

    def test_tiny_consumer_risk_still_ranks_candidates(self):
        plan = design_sampling_plan(0.02, 0.06, 0.05, 1e-20)
        self.assertEqual(plan.sample_size, 3116)
        self.assertTrue(all(math.isfinite(row.alpha_beta_ratio) for row in plan.candidates))

    def test_candidate_range_excludes_always_accept_plans(self):
        plan = design_sampling_plan(0.7, 0.8, 0.45, 0.45)
        self.assertEqual(plan.acceptance_number, 3)
        self.assertEqual([row.sample_size for row in plan.candidates], [4, 5])

    def test_candidate_range_can_have_no_sample_larger_than_ac(self):
        with self.assertRaisesRegex(ValueError, "no sample size greater than Ac"):
            design_sampling_plan(0.98, 0.99, 0.001, 0.995)

    def test_reports_total_consumer_risk_underflow(self):
        with patch("acceptance_sampling.planner.poisson_acceptance_probability", return_value=0.0):
            with self.assertRaisesRegex(ValueError, "Consumer risks underflowed"):
                design_sampling_plan(0.00005, 0.725, 0.05, 5e-324)

    def test_huge_sample_size_is_handled_before_enumeration(self):
        with self.assertRaisesRegex(ValueError, "candidate range exceeds"):
            design_sampling_plan(2e-9, 6e-9, 0.05, 0.10)
        with self.assertRaisesRegex(ValueError, "exact floating-point integers"):
            design_sampling_plan(2e-310, 6e-310, 0.05, 0.10)
