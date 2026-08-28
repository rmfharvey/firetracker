"""Flat-rate tax on a sale — a first cut, ahead of the brackets/MAGI engine.

The true tax on a sale depends on the rest of the household's year: which
federal bracket the gain stacks on top of, whether it tips the year over the
ACA cliff, whether MAGI crosses the NIIT threshold, where CA's own brackets
land. All of that belongs to the household-level brackets/MAGI engine, which
does not exist yet. Until it does, scenario events price a sale at flat
*marginal* rates — good enough to rank scenarios, not good enough to file.

The defaults are the common case for this household: 15% federal LTCG, 3.8%
NIIT (assumed triggered — large sales usually clear the \\$250k MFJ MAGI
threshold), and 9.3% California (which taxes capital gain as ordinary income;
9.3% is the bracket most of the taxable income lands in).

One piece of structure has to be right even in a flat-rate cut: **which gain
each jurisdiction sees**. Per the ``LedgerRow.excluded_gain`` convention
(``asset_classes/base.py``), ``excluded_gain`` is out of *federal* gross
income entirely — §121 on a primary residence, §1202 on QSBS — so federal tax
and NIIT never touch it. Whether **California** taxes it depends on the
exclusion: CA conforms to §121 but not to §1202, so a QSBS sale's CA-taxable
gain is ``realized_gain + excluded_gain`` (set ``ca_taxes_excluded_gain=True``)
while a home sale's is just ``realized_gain`` (leave it False).
"""

from __future__ import annotations


def sale_tax(
    realized_gain: float,
    excluded_gain: float = 0.0,
    *,
    fed_ltcg_rate: float = 0.15,
    ca_rate: float = 0.093,
    niit_rate: float = 0.038,
    ca_taxes_excluded_gain: bool = False,
) -> float:
    """Flat-rate tax on one sale's gain. Never negative.

    Federal LTCG and NIIT apply to ``realized_gain`` only — ``excluded_gain``
    is out of gross income, so it is invisible federally. California taxes
    ``realized_gain``, plus ``excluded_gain`` when ``ca_taxes_excluded_gain``
    says the state does not conform to the exclusion (§1202/QSBS: True;
    §121 home sale: False).
    """
    federal_gain = max(0.0, realized_gain)
    ca_gain = realized_gain + (excluded_gain if ca_taxes_excluded_gain else 0.0)

    tax = federal_gain * (fed_ltcg_rate + niit_rate) + max(0.0, ca_gain) * ca_rate
    return max(0.0, tax)
