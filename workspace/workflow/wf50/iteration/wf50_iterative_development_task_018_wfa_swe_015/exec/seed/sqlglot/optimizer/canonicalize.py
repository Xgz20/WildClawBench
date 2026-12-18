from __future__ import annotations

import itertools
import typing as t

from sqlglot import exp
from sqlglot.dialects.dialect import Dialect, DialectType
from sqlglot.helper import is_date_unit, is_iso_date, is_iso_datetime
from sqlglot.optimizer.annotate_types import TypeAnnotator


def canonicalize(expression: exp.Expr, dialect: DialectType = None) -> exp.Expr:
    """Converts a sql expression into a standard form.

    This method relies on annotate_types because many of the
    conversions rely on type inference.

    Args:
        expression: The expression to canonicalize.
    """
    return None


COERCIBLE_DATE_OPS = (
    exp.Add,
    exp.Sub,
    exp.EQ,
    exp.NEQ,
    exp.GT,
    exp.GTE,
    exp.LT,
    exp.LTE,
    exp.NullSafeEQ,
    exp.NullSafeNEQ,
)


# All expression types that any of the canonicalize functions can act on
_CANONICALIZE_TYPES = tuple(
    {
        # add_text_to_concat
        exp.Add,
        # replace_date_funcs
        exp.Date,
        exp.TsOrDsToDate,
        exp.Timestamp,
        # coerce_type (COERCIBLE_DATE_OPS + Between, Extract, DateAdd, DateSub, DateTrunc, DateDiff)
        *COERCIBLE_DATE_OPS,
        exp.Between,
        exp.Extract,
        exp.DateAdd,
        exp.DateSub,
        exp.DateTrunc,
        exp.DateDiff,
        # remove_redundant_casts
        exp.Cast,
        # ensure_bools (Connector, Not, If, Where, Having)
        exp.Connector,
        exp.Not,
        exp.If,
        exp.Where,
        exp.Having,
        # remove_ascending_order
        exp.Ordered,
    }
)


def add_text_to_concat(node: exp.Expr) -> exp.Expr:
    return None


def replace_date_funcs(node: exp.Expr, dialect: DialectType) -> exp.Expr:
    return None


def coerce_type(node: exp.Expr, promote_to_inferred_datetime_type: bool) -> exp.Expr:
    return None


def remove_redundant_casts(expression: exp.Expr) -> exp.Expr:
    return None


def ensure_bools(expression: exp.Expr, replace_func: t.Callable[[exp.Expr], None]) -> exp.Expr:
    return None


def remove_ascending_order(expression: exp.Expr) -> exp.Expr:
    return None


def _coerce_date(
    a: exp.Expr,
    b: exp.Expr,
    promote_to_inferred_datetime_type: bool,
) -> None:
    return None


def _coerce_timeunit_arg(arg: exp.Expr, unit: exp.Expr | None) -> exp.Expr:
    return None


def _coerce_datediff_args(node: exp.DateDiff) -> None:
    return None


def _replace_cast(node: exp.Expr, to: exp.DATA_TYPE) -> None:
    return None


# this was originally designed for presto, there is a similar transform for tsql
# this is different in that it only operates on int types, this is because
# presto has a boolean type whereas tsql doesn't (people use bits)
# with y as (select true as x) select x = 0 FROM y -- illegal presto query
def _replace_int_predicate(expression: exp.Expr) -> None:
    return None
