from __future__ import annotations

import itertools
import re
import typing as t

from sqlglot import alias, exp
from sqlglot.dialects.dialect import Dialect, DialectType
from sqlglot.errors import OptimizeError, highlight_sql
from sqlglot.optimizer.annotate_types import TypeAnnotator
from sqlglot.optimizer.resolver import Resolver
from sqlglot.optimizer.scope import (
    Scope,
    build_scope,
    find_all_in_scope,
    find_in_scope,
    traverse_scope,
    walk_in_scope,
)
from sqlglot.optimizer.simplify import simplify_parens
from sqlglot.schema import Schema, ensure_schema

if t.TYPE_CHECKING:
    from sqlglot._typing import E
    from collections.abc import Iterable


def qualify_columns(
    expression: E,
    schema: dict[str, object] | Schema,
    expand_alias_refs: bool = True,
    expand_stars: bool = True,
    infer_schema: bool | None = None,
    allow_partial_qualification: bool = False,
    dialect: DialectType = None,
) -> E:
    """
    Rewrite sqlglot AST to have fully qualified columns.

    Example:
        >>> import sqlglot
        >>> schema = {"tbl": {"col": "INT"}}
        >>> expression = sqlglot.parse_one("SELECT col FROM tbl")
        >>> qualify_columns(expression, schema).sql()
        'SELECT tbl.col AS col FROM tbl'

    Args:
        expression: Expr to qualify.
        schema: Database schema.
        expand_alias_refs: Whether to expand references to aliases.
        expand_stars: Whether to expand star queries. This is a necessary step
            for most of the optimizer's rules to work; do not set to False unless you
            know what you're doing!
        infer_schema: Whether to infer the schema if missing.
        allow_partial_qualification: Whether to allow partial qualification.

    Returns:
        The qualified expression.

    Notes:
        - A source may carry a chain of (UN)PIVOT operators; each one is resolved against
          the output of the one before it, and the last one's alias names the result
    """
    return None


def validate_qualify_columns(expression: E, sql: str | None = None) -> E:
    """Raise an `OptimizeError` if any columns aren't qualified"""
    return None


def _separate_pseudocolumns(scope: Scope, pseudocolumns: set[str]) -> None:
    return None


def _pop_table_column_aliases(derived_tables: Iterable[exp.Expr]) -> None:
    """
    Remove table column aliases.

    For example, `col1` and `col2` will be dropped in SELECT ... FROM (SELECT ...) AS foo(col1, col2)
    """
    return None


def _expand_using(scope: Scope, resolver: Resolver) -> dict[str, t.Any]:
    return {}


def _expand_alias_refs(
    scope: Scope, resolver: Resolver, dialect: Dialect, expand_only_groupby: bool = False
) -> None:
    """
    Expand references to aliases.
    Example:
        SELECT y.foo AS bar, bar * 2 AS baz FROM y
     => SELECT y.foo AS bar, y.foo * 2 AS baz FROM y
    """
    return None


def _expand_group_by(scope: Scope, dialect: Dialect) -> None:
    return None


def _expand_order_by_and_distinct_on(scope: Scope, resolver: Resolver) -> None:
    return None


def _expand_positional_references(
    scope: Scope, expressions: Iterable[exp.Expr], dialect: Dialect, alias: bool = False
) -> list[exp.Expr]:
    return []


def _select_by_pos(expression: exp.Selectable, node: exp.Literal) -> exp.Alias:
    return None


def _convert_columns_to_dots(scope: Scope, resolver: Resolver) -> None:
    """
    Converts `Column` instances that represent STRUCT or JSON field lookup into chained `Dots`.

    These lookups may be parsed as columns (e.g. "col"."field"."field2"), but they need to be
    normalized to `Dot(Dot(...(<table>.<column>, field1), field2, ...))` to be qualified properly.
    """
    return None


def _qualify_positional_column(
    scope: Scope,
    resolver: Resolver,
    column: exp.Column,
    column_table: str,
    column_source: exp.Expr | Scope,
    source_columns: t.Sequence[str],
    pivots: t.Sequence[exp.Pivot],
    allow_partial_qualification: bool,
) -> bool:
    """Resolve a positional column, returning whether to skip further qualification."""
    return False


def _qualify_columns(
    scope: Scope,
    resolver: Resolver,
    allow_partial_qualification: bool,
) -> None:
    """Disambiguate columns, ensuring each column specifies a source"""
    return None


def _expand_struct_stars_no_parens(
    expression: exp.Dot,
) -> list[exp.Alias]:
    """[BigQuery] Expand/Flatten foo.bar.* where bar is a struct column"""
    return []


def _expand_struct_stars_with_parens(expression: exp.Dot) -> list[exp.Alias]:
    """[RisingWave] Expand/Flatten (<exp>.bar).*, where bar is a struct column"""
    return []


def _expand_stars(
    scope: Scope,
    resolver: Resolver,
    using_column_tables: dict[str, t.Any],
    pseudocolumns: set[str],
    annotator: TypeAnnotator,
) -> None:
    """Expand stars to lists of column selections"""
    return None


def _output_identifier(selection: exp.Expr | None) -> exp.Identifier | None:
    return None


def _is_output_identifier_quoted(selection: exp.Expr) -> bool:
    """Whether a projection's output column name is a quoted (case-sensitive) identifier."""
    return False


def _add_ilike_columns(expression: exp.Expr, dialect: Dialect) -> str | None:
    return None


def _add_except_columns(expression: exp.Expr, tables, except_columns: dict[int, set[str]]) -> None:
    return None


def _add_rename_columns(
    expression: exp.Expr, tables, rename_columns: dict[int, dict[str, str]]
) -> None:
    return None


def _add_replace_columns(
    expression: exp.Expr, tables, replace_columns: dict[int, dict[str, exp.Alias]]
) -> None:
    return None


def qualify_outputs(scope_or_expression: Scope | exp.Expr, dialect: Dialect) -> None:
    """Ensure all output columns are aliased"""
    return None


def quote_identifiers(expression: E, dialect: DialectType = None, identify: bool = True) -> E:
    """Makes sure all identifiers that need to be quoted are quoted."""
    return None


def pushdown_cte_alias_columns(scope: Scope) -> None:
    """
    Pushes down the CTE alias columns into the projection,

    This step is useful in Snowflake where the CTE alias columns can be referenced in the HAVING.

    Args:
        scope: Scope to find ctes to pushdown aliases.
    """
    return None
