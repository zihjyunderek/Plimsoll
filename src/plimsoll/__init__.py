"""Plimsoll: a risk engine where every number traces to a paper and a test.

Conventions used everywhere in the package:
    - Inputs are simple or log returns, a gain is positive.
    - VaR and ES are reported as positive losses at a confidence level `level`
      (0.99 means the 1% left tail): P(r < -VaR) = 1 - level.
    - A forecast for day t uses returns strictly before t.
"""

__version__ = "0.1.0"
