"""Utilities for generating Operating Characteristic (OC) curve data."""

from __future__ import annotations

from numbers import Integral

import numpy as np
from scipy.stats import poisson


def oc_curve(sample_size: int, acceptance_number: int, max_defective_rate: float = 0.20, points: int = 300):
    """Return defective-rate and acceptance-probability arrays for an OC curve."""
    if (
        isinstance(sample_size, bool)
        or not isinstance(sample_size, Integral)
        or not 0 < sample_size < 2**53
    ):
        raise ValueError("Sample size must be a positive integer below 2**53.")
    if (
        isinstance(acceptance_number, bool)
        or not isinstance(acceptance_number, Integral)
        or not 0 <= acceptance_number < sample_size
    ):
        raise ValueError("Acceptance number must be a non-negative integer smaller than the sample size.")
    if not 0 < max_defective_rate < 1:
        raise ValueError("max_defective_rate must be between 0 and 1.")
    if isinstance(points, bool) or not isinstance(points, Integral) or points < 2:
        raise ValueError("Points must be an integer of at least 2.")

    p = np.linspace(0.0, max_defective_rate, points)
    pa = poisson.cdf(acceptance_number, sample_size * p)
    return p, pa
