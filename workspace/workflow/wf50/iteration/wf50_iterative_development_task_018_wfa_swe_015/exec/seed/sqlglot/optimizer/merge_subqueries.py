from __future__ import annotations

import typing as t

from collections import Counter, defaultdict

from sqlglot import expressions as exp
from sqlglot.helper import find_new_name, seq_get
from sqlglot.optimizer.scope import Scope, traverse_scope

if t.TYPE_CHECKING:
    from sqlglot._typing import E

    FromOrJoin = t.Union[exp.From, exp.Join]


class CopyBudget:
    """
    Merging copies an inner projection into every outer reference to it, so chained merges of
    repeatedly referenced projections can grow the AST exponentially. The number of copied nodes
    is capped per statement, relative to its size, and merges that would exceed the cap are skipped.
    """

    MAX_COPY_FACTOR = 8
    """Smallest factor that changed no ordinary query among 1,121 real-world queries"""

    MIN_COPY_BUDGET = 1000
    """Spares small statements"""

    def __init__(
        self,
        expression: exp.Expr,
        max_copy_factor: int | None = MAX_COPY_FACTOR,
        min_copy_budget: int = MIN_COPY_BUDGET,
    ) -> None:
        return None

    def consume(self, outer_scope: Scope, inner_scope: Scope, alias: str) -> bool:
        """Charges the copies needed to merge `inner_scope` into `outer_scope`, if they fit."""
        return False


def merge_subqueries(
    expression: E,
    leave_tables_isolated: bool = False,
    max_copy_factor: int | None = CopyBudget.MAX_COPY_FACTOR,
    min_copy_budget: int = CopyBudget.MIN_COPY_BUDGET,
) -> E:
    """
    Rewrite sqlglot AST to merge derived tables into the outer query.

    This also merges CTEs if they are selected from only once.

    Example:
        >>> import sqlglot
        >>> expression = sqlglot.parse_one("SELECT a FROM (SELECT x.a FROM x) CROSS JOIN y")
        >>> merge_subqueries(expression).sql()
        'SELECT x.a FROM x CROSS JOIN y'

    If `leave_tables_isolated` is True, this will not merge inner queries into outer
    queries if it would result in multiple table selects in a single query:
        >>> expression = sqlglot.parse_one("SELECT a FROM (SELECT x.a FROM x) CROSS JOIN y")
        >>> merge_subqueries(expression, leave_tables_isolated=True).sql()
        'SELECT a FROM (SELECT x.a FROM x) CROSS JOIN y'

    Inspired by https://dev.mysql.com/doc/refman/8.0/en/derived-table-optimization.html

    Args:
        expression (sqlglot.Expr): expression to optimize
        leave_tables_isolated (bool):
        max_copy_factor: see `CopyBudget.MAX_COPY_FACTOR`; `None` disables the copy budget.
        min_copy_budget: see `CopyBudget.MIN_COPY_BUDGET`.
    Returns:
        sqlglot.Expr: optimized expression
    """
    return None


# If a derived table has these Select args, it can't be merged
UNMERGABLE_ARGS = set(exp.Select.arg_types) - {
    "expressions",
    "from_",
    "joins",
    "where",
    "order",
    "hint",
}


# Projections in the outer query that are instances of these types can be replaced
# without getting wrapped in parentheses, because the precedence won't be altered.
SAFE_TO_REPLACE_UNWRAPPED = (
    exp.Column,
    exp.EQ,
    exp.Func,
    exp.NEQ,
    exp.Paren,
)


def merge_ctes(
    expression: E,
    leave_tables_isolated: bool = False,
    scopes: list[Scope] | None = None,
    copy_budget: CopyBudget | None = None,
) -> tuple[E, bool]:
    return ()


def merge_derived_tables(
    expression: E,
    leave_tables_isolated: bool = False,
    scopes: list[Scope] | None = None,
    copy_budget: CopyBudget | None = None,
) -> E:
    return None


def _mergeable(
    outer_scope: Scope,
    inner_scope: Scope,
    leave_tables_isolated: bool,
    from_or_join: FromOrJoin,
) -> bool:
    """
    Return True if `inner_select` can be merged into outer query.
    """
    return False


def _rename_inner_sources(outer_scope: Scope, inner_scope: Scope, alias: str) -> None:
    """
    Renames any sources in the inner query that conflict with names in the outer query.
    """
    return None


def _merge_from(
    outer_scope: Scope,
    inner_scope: Scope,
    node_to_replace: exp.Selectable,
    alias: str,
) -> None:
    """
    Merge FROM clause of inner query into outer query.
    """
    return None


def _merge_joins(outer_scope: Scope, inner_scope: Scope, from_or_join: FromOrJoin) -> None:
    """
    Merge JOIN clauses of inner query into outer query.
    """
    return None


def _merge_expressions(outer_scope: Scope, inner_scope: Scope, alias: str) -> None:
    """
    Merge projections of inner query into outer query.

    Args:
        outer_scope (sqlglot.optimizer.scope.Scope)
        inner_scope (sqlglot.optimizer.scope.Scope)
        alias (str)
    """
    return None


def _merge_where(outer_scope: Scope, inner_scope: Scope, from_or_join: FromOrJoin) -> None:
    """
    Merge WHERE clause of inner query into outer query.

    Args:
        outer_scope (sqlglot.optimizer.scope.Scope)
        inner_scope (sqlglot.optimizer.scope.Scope)
        from_or_join (exp.From|exp.Join)
    """
    return None


def _merge_order(outer_scope: Scope, inner_scope: Scope) -> None:
    """
    Merge ORDER clause of inner query into outer query.

    Args:
        outer_scope (sqlglot.optimizer.scope.Scope)
        inner_scope (sqlglot.optimizer.scope.Scope)
    """
    return None


def _merge_hints(outer_scope: Scope, inner_scope: Scope) -> None:
    return None


def _pop_cte(inner_scope: Scope) -> None:
    """
    Remove CTE from the AST.

    Args:
        inner_scope (sqlglot.optimizer.scope.Scope)
    """
    return None
