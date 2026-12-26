"""Freight rules. Importing this package registers them and the pack."""
from ...types import PaperKind as K
from ..packs import Pack, Proved, add, proven
from .freight import STAGE, Freight


def proved(ctx: Freight, line, findings) -> Proved:
    """The weight on the lorry receipt and the contract rate for its route, as the two rules found them."""
    judge = {f.rule.name: f.judge for f in findings if f.judge}; used = {f.rule.name: f.verdict.used for f in findings if f.judge}
    weight, route = judge.get("weight_vs_receipt"), judge.get("route_and_rate"); rate = next((n for n in used.get("route_and_rate", ()) if n.endswith(".rate")), None)
    return proven(weight.ops["slip_weight"], ctx.s) if weight else None, proven(route.ops[rate], ctx.s) if route and rate else None


add(Pack("freight", (K.FREIGHT_BILL, K.RATE_CONTRACT, K.LORRY_RECEIPT), Freight, (STAGE,), proved))
