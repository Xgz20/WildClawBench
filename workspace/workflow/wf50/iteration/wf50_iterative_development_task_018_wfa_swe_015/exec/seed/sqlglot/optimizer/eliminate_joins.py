from __future__ import annotations

import typing as t

from sqlglot import expressions as exp
from sqlglot.optimizer.normalize import normalized
from sqlglot.optimizer.scope import Scope, traverse_scope

if t.TYPE_CHECKING:
    from sqlglot._typing import E


def eliminate_joins(expression: E) -> E:
    """
    Remove unused joins from an expression.

    This only removes joins when we know that the join condition doesn't produce duplicate rows.

    Example:
        >>> import sqlglot
        >>> sql = "SELECT x.a FROM x LEFT JOIN (SELECT DISTINCT y.b FROM y) AS y ON x.b = y.b"
        >>> expression = sqlglot.parse_one(sql)
        >>> eliminate_joins(expression).sql()
        'SELECT x.a FROM x'

    Args:
        expression: expression to optimize

    Returns:
        The optimized expression
    """
    return None


def _should_eliminate_join(scope: Scope, join: exp.Join, alias: str) -> bool:
    return False


def _join_is_used(scope: Scope, join: exp.Join, alias: str) -> bool:
    # We need to find all columns that reference this join.
    # But columns in the ON clause shouldn't count.
    return False


def _is_joined_on_all_unique_outputs(scope: Scope, join: exp.Join) -> bool:
    return False


def _unique_outputs(scope: Scope) -> set[str]:
    """Determine output columns of `scope` that must have a unique combination per row"""
    return set()


def _has_single_output_row(scope: Scope) -> bool:
    return False


def _is_limit_1(scope: Scope) -> bool:
    return False


def join_condition(join: exp.Join) -> tuple[list[exp.Expr], list[exp.Expr], exp.Expr]:
    """
    Extract the join condition from a join expression.

    Args:
        join (exp.Join)
    Returns:
        tuple[list[str], list[str], exp.Expr]:
            Tuple of (source key, join key, remaining predicate)
    """
    return ()
