"""Tax rules that span positions.

A position knows its own facts — what it is worth, what it pays out, what gain it
realizes. It cannot know anything that depends on the *rest* of the household:
which bracket a dollar lands in, whether the year cleared the ACA cliff, or how
much §1202 exclusion is left after another position already used some. Those
rules live here, and they operate on a set of positions rather than on one.

First tenant: :mod:`firetracker.tax.qsbs`. The per-issuer QSBS cap is per
*taxpayer*, so two grants in the same company share one cap and no single
position can enforce it.

Second: :mod:`firetracker.tax.capital_gains`, the flat-rate price of a sale
that scenario events use until the brackets/MAGI engine exists.
"""

from .capital_gains import sale_tax
from .qsbs import (
    STATUTORY_CAP_2026,
    QsbsDisposal,
    apply_issuer_caps,
    cap_projection,
    issuer_summary,
)

__all__ = [
    "QsbsDisposal",
    "apply_issuer_caps",
    "cap_projection",
    "issuer_summary",
    "sale_tax",
    "STATUTORY_CAP_2026",
]
