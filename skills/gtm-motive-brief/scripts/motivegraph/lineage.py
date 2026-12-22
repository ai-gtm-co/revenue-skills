"""Positive and adverse provenance are separate monotone formulae."""
from .contract import LIMIT, require


class Budget:
    def __init__(self, limit=LIMIT):
        self.steps = 0
        self.limit = limit

    def spend(self, n=1):
        self.steps += n
        require(self.steps <= self.limit, "LIMIT")


def minimal(candidates, budget):
    """An antichain of inclusion-minimal sets in a deterministic order."""
    seen = set()
    for clause in candidates:
        budget.spend()
        seen.add(frozenset(clause))
    out = []
    for value in sorted(seen, key=lambda c: (len(c), sorted(c))):
        budget.spend(len(out))
        if not any(old <= value for old in out):
            out.append(value)
    return out


def transversals(groups, budget):
    """All minimal ways to hit every group at least once."""
    choices = [frozenset()]
    for group in groups:
        choices = minimal((c | {x} for c in choices for x in sorted(group)), budget)
        if not choices:
            break
    return choices


def encode(groups):
    return [sorted(g) for g in groups]


def explain(clauses, roots, budget):
    """Each clause needs every listed claim. A claim may have alternative sources."""
    proofs, missing = [], []
    for clause in clauses:
        gaps = {k for k in clause if not roots[k]}
        missing.append(gaps)
        if not gaps:
            proofs.extend(transversals([roots[k] for k in clause], budget))
    proofs = minimal(proofs, budget)
    cuts = transversals(proofs, budget) if proofs else []
    return {"holds": bool(proofs), "proofs": encode(proofs), "cuts": encode(cuts),
            "smallestCut": len(cuts[0]) if cuts else None,
            "needed": [] if proofs else encode(minimal(missing, budget))}
