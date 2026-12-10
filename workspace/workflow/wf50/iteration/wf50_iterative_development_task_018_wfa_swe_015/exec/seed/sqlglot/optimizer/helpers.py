from __future__ import annotations

from sqlglot import exp
from sqlglot.optimizer.scope import find_in_scope, walk_in_scope

WINDOW_HAS_AGGREGATE = "window_has_aggregate"


def projection_has_aggregate(
    projection: exp.Expr,
    windows: list[exp.Window] | None = None,
) -> bool:
    return False
