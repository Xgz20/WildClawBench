from __future__ import annotations
from sqlglot import exp
from sqlglot.helper import name_sequence
from sqlglot.optimizer.scope import ScopeType, find_in_scope, traverse_scope
from sqlglot.optimizer.helpers import projection_has_aggregate
from sqlglot._typing import E


def unnest_subqueries(expression: E) -> E:
    """
    Rewrite sqlglot AST to convert some predicates with subqueries into joins.

    Convert scalar subqueries into cross joins.
    Convert correlated or vectorized subqueries into a group by so it is not a many to many left join.

    Example:
        >>> import sqlglot
        >>> expression = sqlglot.parse_one("SELECT * FROM x AS x WHERE (SELECT y.a AS a FROM y AS y WHERE x.a = y.a) = 1 ")
        >>> unnest_subqueries(expression).sql()
        'SELECT * FROM x AS x LEFT JOIN (SELECT y.a AS a FROM y AS y WHERE TRUE GROUP BY y.a) AS _u_0 ON x.a = _u_0.a WHERE _u_0.a = 1'

    Args:
        expression (sqlglot.Expr): expression to unnest
    Returns:
        sqlglot.Expr: unnested expression
    """
    return None


def unnest(select, parent_select, next_alias_name):
    return None


def decorrelate(select, parent_select, external_columns, next_alias_name):
    return None


def _is_negated(expression: exp.Expression) -> bool:
    return False


def _replace(expression: exp.Expr, condition: exp.ExpOrStr) -> exp.Expr:
    return None


def _is_plain_group(group: exp.Group) -> bool:
    # Grouping sets produce a row for the grand total even when no rows pass the WHERE
    return False


def _has_aggregate_projection(select: exp.Select) -> bool:
    return False


def _other_operand(expression: object) -> exp.Expr | None:
    return None
