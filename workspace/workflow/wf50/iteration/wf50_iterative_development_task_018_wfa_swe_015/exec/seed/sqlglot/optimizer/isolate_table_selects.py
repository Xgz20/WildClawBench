from __future__ import annotations

import typing as t

from sqlglot import alias, exp
from sqlglot.errors import OptimizeError
from sqlglot.optimizer.scope import traverse_scope
from sqlglot.schema import ensure_schema

if t.TYPE_CHECKING:
    from sqlglot._typing import E
    from sqlglot.schema import Schema
    from sqlglot.dialects.dialect import DialectType


def isolate_table_selects(
    expression: E,
    schema: dict[str, object] | Schema | None = None,
    dialect: DialectType = None,
) -> E:
    return None
