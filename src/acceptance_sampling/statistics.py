"""Statistical building blocks for the classical table-based method.

Important
---------
This project intentionally reproduces the *classical* calculation route that
was traditionally performed with Operating-Ratio and nP tables.  The tables
are not stored as Excel files; instead, their values are generated from the
same Poisson equations using SciPy.

A modern solver could jump directly to a final sampling plan.  We deliberately
do not do that here because the educational goal is to expose every
intermediate quantity that a student would otherwise look up in the tables.
"""

from __future__ import annotations

import math
from numbers import Integral

from scipy.special import gammainccinv, gammaincinv
from scipy.stats import poisson


def poisson_acceptance_probability(ac: int, mean: float) -> float:
    """Return P(X <= ac) for X ~ Poisson(mean)."""
    _validate_acceptance_number(ac)
    if not math.isfinite(mean) or mean < 0:
        raise ValueError("Poisson mean must be finite and non-negative.")
    return float(poisson.cdf(ac, mean))


def solve_np_value(ac: int, probability_of_acceptance: float) -> float:
    """Reconstruct an nP-table value from the Poisson equation.

    The classical nP table gives λ = n·p for a selected acceptance number Ac
    and a target probability of acceptance Pa.  It is defined implicitly by:

        P(X <= Ac ; X ~ Poisson(λ)) = Pa

    This function solves that equation numerically, removing the need for an
    external lookup table while preserving the classical methodology.
    """
    _validate_acceptance_number(ac)
    if not 0.0 < probability_of_acceptance < 1.0:
        raise ValueError("Probability of acceptance must be between 0 and 1.")

    return float(gammainccinv(int(ac) + 1, probability_of_acceptance))


def _validate_acceptance_number(ac: int) -> None:
    if isinstance(ac, bool) or not isinstance(ac, Integral) or ac < 0:
        raise ValueError("Acceptance number (Ac) must be a non-negative integer.")


def _validate_risks(alpha: float, beta: float) -> None:
    if not 0.0 < alpha < 1.0:
        raise ValueError("Alpha must be between 0 and 1.")
    if not 0.0 < beta < 1.0:
        raise ValueError("Beta must be between 0 and 1.")

    # Subtract the larger risk so a very small risk is never rounded away.
    smaller, larger = sorted((alpha, beta))
    if smaller >= 1.0 - larger:
        raise ValueError("Alpha and beta must sum to less than 1.")


def _risk_np_values(ac: int, alpha: float, beta: float) -> tuple[float, float]:
    # The Poisson survival function is the regularized lower gamma function.
    # Invert it directly to preserve alpha even when 1 - alpha rounds to 1.
    lambda_aql = float(gammaincinv(int(ac) + 1, alpha))
    return lambda_aql, solve_np_value(ac, beta)


def operating_ratio_for_ac(ac: int, alpha: float, beta: float) -> float:
    """Return the classical operating ratio p2/p1 for a given Ac, α and β.

    For the AQL point, Pa = 1 - α.  For the LQL point, Pa = β.  The nP table
    yields λ1 and λ2.  Since λ = n·p and n is common to both points:

        p2 / p1 = λ2 / λ1
    """
    _validate_risks(alpha, beta)
    _validate_acceptance_number(ac)
    lambda_aql, lambda_lql = _risk_np_values(ac, alpha, beta)
    return lambda_lql / lambda_aql


def select_acceptance_number(
    target_operating_ratio: float,
    alpha: float,
    beta: float,
    max_ac: int = 500,
) -> tuple[int, float]:
    """Find the Ac whose classical operating ratio is closest to the target.

    This reproduces the lookup-table step of the original project without
    storing the table itself.
    """
    if not target_operating_ratio > 1.0:
        raise ValueError("LQL/AQL must be greater than 1.")

    _validate_acceptance_number(max_ac)

    best_ac = 0
    best_or = operating_ratio_for_ac(0, alpha, beta)
    if math.isinf(target_operating_ratio):
        return best_ac, best_or
    best_diff = abs(best_or - target_operating_ratio)

    for ac in range(1, max_ac + 1):
        current_or = operating_ratio_for_ac(ac, alpha, beta)
        current_diff = abs(current_or - target_operating_ratio)
        if current_diff < best_diff:
            best_ac, best_or, best_diff = ac, current_or, current_diff

        # OR decreases monotonically for the usual parameter range. Once we
        # are below the target and moving farther away, no later Ac can win.
        if current_or < target_operating_ratio and current_diff > best_diff:
            break

    return best_ac, best_or


def safe_ratio(numerator: float, denominator: float) -> float:
    """Return numerator/denominator, guarding against numerical zero."""
    if denominator == 0.0:
        return math.inf
    return numerator / denominator
