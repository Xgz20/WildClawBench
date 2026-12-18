from __future__ import annotations

import typing as t
from collections import defaultdict

from sqlglot import alias, exp
from sqlglot.optimizer.helpers import projection_has_aggregate
from sqlglot.optimizer.journal import Journal, record, revert
from sqlglot.optimizer.qualify_columns import Resolver
from sqlglot.optimizer.scope import Scope, find_all_in_scope, find_in_scope, traverse_scope
from sqlglot.schema import ensure_schema
from sqlglot.errors import OptimizeError
from sqlglot.helper import seq_get

if t.TYPE_CHECKING:
    from sqlglot._typing import E
    from sqlglot.schema import Schema
    from sqlglot.dialects.dialect import DialectType

# Sentinel value that means an outer query selecting ALL columns
SELECT_ALL = object()

SET_RETURNING_FUNCTIONS = exp.SET_RETURNING_FUNCTIONS

# GROUP BY constructs whose children are grouping items; a one-column set, e.g. ((1)), is a Paren
GROUPING_CONSTRUCTS = (exp.Cube, exp.GroupingSets, exp.Paren, exp.Rollup, exp.Tuple)


class PruningFrame(t.NamedTuple):
    # visited scopes in the subtree rooted at a set operation
    scopes: set[Scope]

    # source scopes those visited scopes depend on
    sources: set[Scope]

    # whether the remaining branches in the subtree must keep every column
    disabled: bool

    # journal index where the subtree's mutations start, used to revert them
    start: int


def _output_column_refs(expression: exp.Expr, scoped: bool) -> set[str]:
    return set()


def _is_self_referencing_cte(scope: Scope) -> bool:
    return False


# Selection to use if selection list is empty
def default_selection(is_agg: bool) -> exp.Alias:
    return None


def pushdown_projections(
    expression: E,
    schema: dict[str, object] | Schema | None = None,
    dialect: DialectType = None,
    journal: Journal | None = None,
) -> E:
    """
    Rewrite sqlglot AST to remove unused columns projections.

    Example:
        >>> import sqlglot
        >>> sql = "SELECT y.a AS a FROM (SELECT x.a AS a, x.b AS b FROM x) AS y"
        >>> expression = sqlglot.parse_one(sql)
        >>> pushdown_projections(expression).sql()
        'SELECT y.a AS a FROM (SELECT x.a AS a FROM x) AS y'

    Args:
        expression: the expression to optimize, mutated in place.
        schema: the database schema, used to expand `*` projections.
        dialect: the dialect of the expression.
        journal: if given, records every mutation so that `revert(journal)` undoes this rule.

    Returns:
        The optimized expression.
    """
    return None


def _remove_unused_selections(scope, parent_selections, schema, alias_count, journal=None):
    return None


def _is_implicit_group_by_all(select: exp.Select) -> bool:
    """Bare GROUP BY ALL infers its keys from the SELECT list, unlike ALL as a
    grouping-sets modifier (e.g. GROUP BY ALL CUBE (...) or GROUP BY ALL a, b)."""
    return False


def _group_by_ordinal_refs(
    select: exp.Select,
) -> list[tuple[exp.Literal, exp.Expr]]:
    """Map each GROUP BY integer ordinal to its pre-prune projection, including the ordinals
    nested in a grouping construct such as GROUPING SETS / CUBE / ROLLUP."""
    return []
