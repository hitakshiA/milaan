"""Construction rules, one file per stage. Importing this package registers them and the pack."""
from ...types import PaperKind as K
from ..base import Papers
from ..judge import num, read
from ..packs import Pack, Proved, add, proven
from . import abstract, agreement, final_bill, materials, measurement, running_bill  # noqa: F401
from .measurement import ends, signed


def proved(ctx: Papers, line, findings) -> Proved:
    """The sum of the measurements behind the line, when every one of them is proved, and the agreed rate."""
    parts = [(read(o, ctx.s), row) for _, ps in ends(ctx, line) for o, row in ps]
    measured = num(sum(signed(row, p.options[0][0]) if row is not None else p.options[0][0] for p, row in parts)) if parts and all(p.proven for p, _ in parts) else None
    return measured, proven(ctx.rates(line)["agreed_rate"], ctx.s)


add(Pack("construction", (K.RUNNING_BILL, K.AGREEMENT, K.MEASUREMENT_BOOK, K.LAST_BILL, K.INVOICE, K.TEST_REPORT), Papers,
         ("agreement", "measurement", "materials", "running_bill", "final_bill"), proved, items=True))
