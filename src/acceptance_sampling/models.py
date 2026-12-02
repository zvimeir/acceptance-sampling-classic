"""Data models used by the acceptance-sampling planner."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class CalculationStep:
    """One human-readable step in the classical calculation process."""

    title: str
    explanation: str


@dataclass(frozen=True)
class CandidatePlan:
    """A candidate sample size evaluated with the Poisson model."""

    sample_size: int
    alpha_actual: float
    beta_actual: float
    alpha_beta_ratio: float


@dataclass(frozen=True)
class SamplingPlan:
    """Complete result of the classical single-sampling design procedure."""

    aql: float
    lql: float
    alpha_target: float
    beta_target: float
    operating_ratio: float
    acceptance_number: int
    lambda_aql: float
    lambda_lql: float
    n_from_aql: float
    n_from_lql: float
    sample_size: int
    alpha_actual: float
    beta_actual: float
    candidates: Tuple[CandidatePlan, ...]
    steps: Tuple[CalculationStep, ...]
