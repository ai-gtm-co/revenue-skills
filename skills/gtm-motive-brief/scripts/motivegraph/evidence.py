"""Smallest permitted family set preserving both sides after k withdrawals.

See docs/evidence.md. Private audit material and the agent view are separate.
"""
import argparse
from itertools import combinations
import json
from math import comb
import os
from pathlib import Path

from .contract import Invalid, decode, fields, identifier, require, sequence, tick
from .graph import MotiveGraph

SIDES = ("support", "challenge")
STATUS = {(False,False): "OPEN", (True,False): "SUPPORTED",
          (False,True): "CHALLENGED", (True,True): "CONTESTED"}


def requirement(rows, losses):
    """For each minimal cut retain the entire cut or at least k + 1 members."""
    return [{"id": row["id"], "side": side, "cut": cut, "retain": min(len(cut), losses + 1)}
            for row in rows for side in SIDES for cut in row[side]["cuts"]]


def obstruction(requirements, kept):
    """An explicit withdrawal that makes the smaller view disagree."""
    for r in requirements:
        missing = sorted(set(r["cut"]) & kept)
        if len(missing) < r["retain"]:
            return {"id":r["id"], "side":r["side"], "cut":r["cut"], "remove":missing}
    return None


def cheapest(requirements, prices):
    """Exact bounded weighted multicover. A state is a subset, never a permutation."""
    domain = sorted({x for r in requirements for x in r["cut"] if x in prices})
    require(len(domain) <= 16 and len(requirements) <= 256, "LIMIT")
    bit = {name:1 << i for i,name in enumerate(domain)}
    terms = set((sum(bit.get(x,0) for x in r["cut"]), r["retain"]) for r in requirements)
    if any(b.bit_count() < n for b,n in terms):
        return None
    terms = sorted(terms, key=lambda t: (t[0].bit_count()-t[1], t[0], t[1]))
    seen = set()
    best = None

    def search(mask, cost):
        nonlocal best
        if mask in seen or (best and cost > best[0]):
            return
        seen.add(mask)
        branch = None
        for b, n in terms:
            deficit = n - (mask & b).bit_count()
            if deficit <= 0:
                continue
            available = b & ~mask
            key = (comb(available.bit_count(),deficit),available,deficit)
            if branch is None or key < branch:
                branch = key
                if branch[0] == 1:
                    break
        if branch is None:
            result = (cost, mask.bit_count(), tuple(x for x in domain if mask & bit[x]))
            if best is None or result < best:
                best = result
            return
        _, available, deficit = branch
        candidates = sorted((x for x in domain if bit[x] & available),key=lambda x:(prices[x],x))
        if best and cost + sum(prices[x] for x in candidates[:deficit]) > best[0]:
            return
        # Every feasible extension contains at least one of these subsets.
        for group in combinations(candidates,deficit):
            search(mask | sum(bit[x] for x in group), cost + sum(prices[x] for x in group))

    search(0,0)
    require(best is not None,"INTERNAL")
    return {"cost":best[0],"sources":list(best[2]),"states":len(seen)}


def compile_evidence(graph, policy):
    """Trusted caller. Only release a reviewed packet, never this audit."""
    fields(policy, "version case purpose known effective explanations losses limit prices")
    require(policy["version"] == "mg.evidence-policy/1", "VERSION")
    k = tick(policy["losses"])
    require(k <= 16, "LOSSES")
    ceiling = tick(policy["limit"])
    ids = [identifier(x) for x in sequence(policy["explanations"],12,1)]
    require(len(set(ids)) == len(ids), "EXPLANATION")
    view = graph.project(policy["case"],policy["purpose"],policy["known"],policy["effective"])
    index = {r["id"]:r for r in view["explanations"]}
    require(set(ids) <= index.keys(), "UNAVAILABLE")
    rows = [index[x] for x in sorted(ids)]
    prices = policy["prices"]
    require(type(prices) is dict and len(prices) <= 128, "PRICES")
    for name, amount in prices.items():
        identifier(name)
        require(tick(amount) > 0, "PRICE")
    req = requirement(rows,k)
    audit = {"version":"mg.evidence-audit/1", "losses":k, "limit":ceiling, "authority":"none",
             "constraints":req, "packet":None}
    best = cheapest(req,prices)
    if best is None:
        return audit | {"state":"BLOCKED","counterexample":obstruction(req,set(prices))}
    audit.update(best)
    kept = set(best["sources"])
    audit["necessary"] = {x:obstruction(req,kept-{x}) for x in sorted(kept)}
    require(all(audit["necessary"].values()),"INTERNAL")
    if best["cost"] > ceiling:
        return audit | {"state":"OVER_BUDGET"}
    # Costs, disallowed identifiers, other cases, source text and raw facts
    # never enter the agent file. Owner must review the remaining identifiers.
    packet = {k:view[k] for k in ("case","purpose","edition","known","effective","authority")}
    packet.update(version="mg.evidence/1", losses=k, sources=sorted(kept), readings=[])
    for row in rows:
        r = {x:row[x] for x in ("id","perspective","hypothesis","question")}
        for side in SIDES:
            r[side] = [p for p in row[side]["proofs"] if kept.issuperset(p)]
            require(bool(r[side]) == row[side]["holds"],"INTERNAL")
        packet["readings"].append(r)
    require(len(json.dumps(packet).encode("utf8")) <= 262144,"LIMIT")
    return audit | {"state":"READY","packet":packet}


def answer(packet, remove=()):
    """Interpret a trusted packet. No extrapolation beyond its declared radius."""
    require(packet["version"] == "mg.evidence/1" and packet["authority"] == "none","PACKET")
    require(type(remove) in (tuple,list) and len(remove) <= packet["losses"],"RADIUS")
    drop = {identifier(x) for x in remove}
    require(len(remove) == len(drop) and drop.issubset(packet["sources"]), "UNAVAILABLE")
    results = []
    for row in packet["readings"]:
        live = {s:[p for p in row[s] if drop.isdisjoint(p)] for s in SIDES}
        status = STATUS[tuple(bool(live[s]) for s in SIDES)]
        results.append({"id":row["id"],"status":status,**live})
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("policy", type=Path)
    p.add_argument("--out",type=Path,help="Write a new agent file if feasible")
    args = p.parse_args()

    def read(f):
        require(f.is_file() and f.stat().st_size <= 8388608, "SIZE")
        return decode(f.read_text("utf-8-sig"))

    try:
        result = compile_evidence(MotiveGraph(read(args.input)), read(args.policy))
        if args.out and result["packet"] is not None:
            flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
            raw = (json.dumps(result["packet"],indent=2)+"\n").encode()
            with os.fdopen(os.open(args.out,flags,0o600),"wb") as f:
                f.write(raw)
        print(json.dumps(result,indent=2))
        return 0 if result["packet"] is not None else 3
    except (OSError, Invalid, RecursionError, UnicodeError) as err:
        p.error(str(err) if isinstance(err,Invalid) else "Input or destination unavailable")


if __name__ == "__main__":
    raise SystemExit(main())
