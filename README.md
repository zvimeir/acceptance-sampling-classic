# Classical Acceptance Sampling Plan Designer

[![Tests](https://github.com/zvimeir/acceptance-sampling-classic/actions/workflows/tests.yml/badge.svg)](https://github.com/zvimeir/acceptance-sampling-classic/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

[עברית](README_HE.md)

An educational Python tool for designing a **single acceptance sampling plan** while showing the classical calculation method step by step.

Built as part of a statistical quality assurance course in a B.Sc. program in Industrial Engineering & Management.

> **Why this project is intentionally not the shortest possible solver**
>
> Modern statistical software can calculate a sampling plan more directly. This project intentionally preserves the classical **Operating Ratio → Acceptance Number → nP → Poisson evaluation** workflow because the goal is not only to return `n` and `Ac`, but also to explain how the traditional method works.

## What is acceptance sampling?

Imagine receiving a lot containing tens of thousands of products. Inspecting every item may be expensive, slow, destructive, or simply unnecessary.

Acceptance sampling lets you inspect a smaller sample and use it to decide whether to accept or reject the whole lot.

A single sampling plan is defined by two numbers:

- `n` — sample size: how many items to inspect.
- `Ac` — acceptance number: the largest number of defective items allowed while still accepting the lot.

Example: `n = 150`, `Ac = 3` means:

- inspect 150 units;
- accept the lot if 0–3 are defective;
- reject the lot if 4 or more are defective.

The important design question is therefore: **how should `n` and `Ac` be chosen?**

## The four inputs

- **AQL — Acceptable Quality Level:** a defect rate considered acceptable / good quality.
- **LQL / LTPD — Limiting Quality Level:** a defect rate considered poor quality.
- **α — Producer's Risk:** probability of rejecting a lot at the AQL.
- **β — Consumer's Risk:** probability of accepting a lot at the LQL.

## Classical methodology implemented by this project

### 1. Calculate the Operating Ratio

$$
OR = \frac{LQL}{AQL}
$$

### 2. Determine the Acceptance Number (`Ac`)

Traditionally, `OR`, `α`, and `β` are used with an **Operating Ratio table** to select `Ac`.

The planner reconstructs each row from the Poisson equations using `OR(Ac) = λ₂/λ₁`. It selects the closest row among `Ac = 0…500`, using the closest endpoint if the requested ratio falls outside the table.

### 3. Calculate the two acceptance probabilities

At the AQL point:

$$
P_a(AQL)=1-\alpha
$$

At the LQL point:

$$
P_a(LQL)=\beta
$$

### 4. Reconstruct the nP values

The classical nP table contains values of:

$$
\lambda=np
$$

for a selected `Ac` and probability of acceptance `Pa`.

The program solves:

$$
P(X \leq Ac; X\sim Poisson(\lambda))=P_a
$$

to obtain the same values without an external lookup table.

### 5. Calculate the two sample-size estimates

$$
n_1=\frac{\lambda_1}{AQL}
$$

$$
n_2=\frac{\lambda_2}{LQL}
$$

Round the smaller estimate down and the larger estimate up, then evaluate the integers between those endpoints, inclusive. Only values with `n > Ac` are candidates.

### 6. Evaluate candidate values of `n`

For every candidate `n`, the program calculates the actual risks using the Poisson model:

$$
\alpha' = 1-P(X\leq Ac;\lambda=n\cdot AQL)
$$

$$
\beta' = P(X\leq Ac;\lambda=n\cdot LQL)
$$

### 7. Select the final sampling plan

To preserve the methodology of the original course project, the program selects the candidate whose:

$$
\frac{\alpha'}{\beta'}
$$

is closest to the requested:

$$
\frac{\alpha}{\beta}
$$

This is the original course project's selection rule. Ties go to the smaller `n`. Either or both actual risks can exceed their targets, so the tool reports both. The Poisson approximation is most suitable at low defective rates.

Enter all four inputs as fractions strictly between 0 and 1, with `AQL < LQL` and `α + β < 1` so the target acceptance probability decreases between the two quality points. The planner reports an error if there is no candidate with `n > Ac`, if there are more than 10,000 candidates, or if an estimated sample size exceeds `2**53 - 1`. It also reports an error if the model rounds every candidate's consumer risk down to zero.

## Why are there no Excel lookup tables anymore?

The original student project used two Excel files containing the Operating Ratio and nP tables. That worked, but it created several problems:

- hard-coded local file paths;
- dependence on external files;
- only the α and β values that happened to exist in the table could be used;
- the mathematical origin of the table values remained hidden.

The rebuilt version calculates those values directly using SciPy's Poisson distribution and inverse regularized gamma functions. The **classical sequence is preserved**, but the implementation is cleaner and easier to study.

## GUI

The desktop interface has two goals:

1. calculate a sampling plan;
2. explain every intermediate step.

The **Calculate** tab accepts AQL, LQL, α and β and returns the final plan together with the complete calculation path.

The **Learn the method** tab explains the concepts in plain language for students encountering the topic for the first time.

## Quick start

From the project directory, create a virtual environment with Python 3.10 or later.

```bash
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell, `.venv\Scripts\activate.bat` in Windows Command Prompt, or `source .venv/bin/activate` on Linux or macOS.

Install the package and launch the GUI. The GUI requires a Python installation with Tkinter.

```bash
python -m pip install -e .
python app.py
```

### Use as a library

```python
from acceptance_sampling import design_sampling_plan

plan = design_sampling_plan(aql=0.02, lql=0.06, alpha=0.05, beta=0.10)
print(f"n={plan.sample_size}, Ac={plan.acceptance_number}")
print(f"alpha={plan.alpha_actual:.4%}, beta={plan.beta_actual:.4%}")
```

```text
n=197, Ac=7
alpha=4.7641%, beta=9.7667%
```

### Run the tests

From the project directory with NumPy and SciPy available:

```bash
python -m unittest
```

You can run the same suite with pytest:

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Worked example

With AQL = 2%, LQL = 6%, α = 5%, and β = 10%, the requested OR is 3. The closest table row is `Ac = 7` with OR ≈ 2.9569. The two nP values are 3.9808 and 11.7709, giving sample-size estimates of 199.0411 and 196.1819, respectively.

The planner checks `n = 196…200` and selects `n = 197`. Inspect 197 items and accept the lot if at most 7 are defective. The Poisson model gives a producer's risk of 4.7641% and a consumer's risk of 9.7667%.

## Project structure

```text
acceptance-sampling-classic/
├── app.py
├── src/acceptance_sampling/
│   ├── models.py
│   ├── statistics.py
│   ├── planner.py
│   └── oc_curve.py
├── tests/
├── README.md
├── README_HE.md
├── pyproject.toml
└── requirements.txt
```

## Educational scope

This project intentionally focuses on one topic: **classical single acceptance sampling for attributes**.

It is not intended to become a complete statistical quality-control package. Topics such as control charts, Cp/Cpk, double sampling, multiple sampling, SPC and industrial standards are outside the current scope.

## Validation

For `Ac = 0`, the closed-form result is `λ = −ln(Pa)`. With `α = 0.05` and `β = 0.10`, this gives `λ₁ ≈ 0.0512933`, `λ₂ ≈ 2.3025851`, and `OR ≈ 44.8906`. Tests also compare nP values for `Ac > 0` with independent CDF root calculations and check the worked example and the OC curve.

## Disclaimer

This repository is primarily educational. Before using a sampling plan in an industrial or regulated process, verify that the assumptions, model and sampling method are appropriate for the relevant process and standard.
