"""Classical single acceptance sampling plan design.

The algorithm intentionally follows the traditional educational route:

AQL/LQL/α/β -> Operating Ratio -> Ac -> nP values -> candidate n range
-> Poisson evaluation -> final n

Modern statistical software can solve the final design problem more directly.
This project keeps the intermediate stages visible because explaining the
method is part of the project's purpose.
"""

from __future__ import annotations

import math
from decimal import Decimal

from scipy.stats import poisson

from .models import CalculationStep, CandidatePlan, SamplingPlan
from .statistics import (
    _risk_np_values,
    _validate_risks,
    poisson_acceptance_probability,
    safe_ratio,
    select_acceptance_number,
)


def _validate_inputs(aql: float, lql: float, alpha: float, beta: float) -> None:
    if not 0.0 < aql < 1.0:
        raise ValueError("AQL must be between 0 and 1.")
    if not 0.0 < lql < 1.0:
        raise ValueError("LQL must be between 0 and 1.")
    if lql <= aql:
        raise ValueError("LQL must be greater than AQL.")
    _validate_risks(alpha, beta)


def design_sampling_plan(
    aql: float,
    lql: float,
    alpha: float,
    beta: float,
) -> SamplingPlan:
    """Design a classical single acceptance sampling plan.

    Parameters
    ----------
    aql:
        Acceptable Quality Level as a fraction, e.g. 0.02 for 2% defective.
    lql:
        Limiting Quality Level as a fraction, e.g. 0.06 for 6% defective.
    alpha:
        Producer's risk: probability of rejecting a lot at the AQL.
    beta:
        Consumer's risk: probability of accepting a lot at the LQL.

    Returns
    -------
    SamplingPlan
        The final n and Ac together with every intermediate calculation.
    """
    _validate_inputs(aql, lql, alpha, beta)

    aql, lql, alpha, beta = map(float, (aql, lql, alpha, beta))
    operating_ratio = lql / aql
    ac, matched_or = select_acceptance_number(operating_ratio, alpha, beta)

    pa_aql = 1.0 - alpha
    pa_lql = beta
    lambda_aql, lambda_lql = _risk_np_values(ac, alpha, beta)

    n_from_aql = lambda_aql / aql
    n_from_lql = lambda_lql / lql
    largest_estimate = max(n_from_aql, n_from_lql)
    if largest_estimate > 2**53 - 1:
        raise ValueError("Sample-size estimates exceed the range of exact floating-point integers.")

    min_n = max(ac + 1, math.floor(min(n_from_aql, n_from_lql)))
    max_n = math.ceil(largest_estimate)
    if min_n > max_n:
        raise ValueError("The candidate range has no sample size greater than Ac.")
    if max_n - min_n + 1 > 10_000:
        raise ValueError("The candidate range exceeds the limit of 10,000 sample sizes.")

    # Keep the ranking finite when a ratio is larger than a float can hold.
    target_ratio = Decimal.from_float(alpha) / Decimal.from_float(beta)
    candidates: list[CandidatePlan] = []

    for n in range(min_n, max_n + 1):
        alpha_actual = float(poisson.sf(ac, n * aql))
        beta_actual = poisson_acceptance_probability(ac, n * lql)
        ratio = safe_ratio(alpha_actual, beta_actual)
        candidates.append(
            CandidatePlan(
                sample_size=n,
                alpha_actual=alpha_actual,
                beta_actual=beta_actual,
                alpha_beta_ratio=ratio,
            )
        )

    if all(candidate.beta_actual == 0 for candidate in candidates):
        raise ValueError("Consumer risks underflowed for every candidate. Enter a larger Beta.")

    def ratio_distance(candidate: CandidatePlan) -> Decimal:
        if candidate.beta_actual == 0:
            return Decimal("Infinity")
        ratio = Decimal.from_float(candidate.alpha_actual) / Decimal.from_float(candidate.beta_actual)
        return abs(ratio - target_ratio)

    selected = min(candidates, key=ratio_distance)

    steps = (
        CalculationStep(
            "1. Operating Ratio",
            f"OR = LQL / AQL = {lql:.6g} / {aql:.6g} = {operating_ratio:.6g}.",
        ),
        CalculationStep(
            "2. Acceptance Number (Ac)",
            (
                "The classical Operating-Ratio table is reconstructed from the "
                f"Poisson equations. The closest row among Ac = 0 to 500 is Ac = {ac}, whose OR is "
                f"{matched_or:.6g}."
            ),
        ),
        CalculationStep(
            "3. Acceptance probabilities",
            f"At AQL: Pa = 1 - α = {pa_aql:.6g}. At LQL: Pa = β = {pa_lql:.6g}.",
        ),
        CalculationStep(
            "4. nP values",
            (
                f"Solving P(X ≤ Ac) = Pa gives λ₁ = n·AQL = {lambda_aql:.6g} "
                f"and λ₂ = n·LQL = {lambda_lql:.6g}."
            ),
        ),
        CalculationStep(
            "5. Candidate sample-size range",
            (
                f"n₁ = λ₁/AQL = {n_from_aql:.6g}; "
                f"n₂ = λ₂/LQL = {n_from_lql:.6g}. "
                f"Candidate integer n values: {min_n}–{max_n}."
            ),
        ),
        CalculationStep(
            "6. Poisson evaluation",
            (
                "Each candidate n is evaluated at both quality points. The program "
                "calculates the actual producer risk α′ and consumer risk β′."
            ),
        ),
        CalculationStep(
            "7. Final plan",
            (
                f"The selected n is {selected.sample_size}, where α′/β′ is closest "
                f"to the requested α/β ratio. Final plan: n = {selected.sample_size}, "
                f"Ac = {ac}."
            ),
        ),
    )

    return SamplingPlan(
        aql=aql,
        lql=lql,
        alpha_target=alpha,
        beta_target=beta,
        operating_ratio=operating_ratio,
        acceptance_number=ac,
        lambda_aql=lambda_aql,
        lambda_lql=lambda_lql,
        n_from_aql=n_from_aql,
        n_from_lql=n_from_lql,
        sample_size=selected.sample_size,
        alpha_actual=selected.alpha_actual,
        beta_actual=selected.beta_actual,
        candidates=tuple(candidates),
        steps=steps,
    )
