"""Batch-local SQL operations. Only fixed internal SQL fragments are accepted.

SQLite uses one file per batch. MySQL shares tables and scopes EVERY operation
with the immutable random id from the batch directory. No database credentials
or deployment paths belong to the batch.
"""
from contextlib import contextmanager
import os

from .common import E2EError

_COLUMNS = {
    "metadata": "`key`,value",
    "executions": "`key`,unit_id,run_index,task_id,ordinal,phase,resource_held,data",
    "events": "at,kind,item_key,data",
    "scoring": "`key`,source_sha256,phase,data",
    "execution_history": "`key`,attempt_id,version,data,scoring_data",
    "retained_sandboxes": "attempt_id,data",
}
_PREFIX = "wcb_e2e_state_"
_KEY = "`key` VARCHAR(640) NOT NULL"
_ORDER = "rowid BIGINT UNSIGNED NOT NULL AUTO_INCREMENT UNIQUE"
_SCHEMA = {
    "metadata": f"{_KEY},value LONGTEXT NOT NULL,{_ORDER},PRIMARY KEY(batch_id,`key`)",
    "executions": f"""{_KEY},unit_id TEXT NOT NULL,run_index INT NOT NULL,task_id TEXT NOT NULL,
        ordinal INT NOT NULL,phase VARCHAR(64) NOT NULL,resource_held TINYINT NOT NULL,
        data LONGTEXT NOT NULL,PRIMARY KEY(batch_id,`key`),UNIQUE(batch_id,ordinal)""",
    "events": """sequence BIGINT NOT NULL,at VARCHAR(64) NOT NULL,kind VARCHAR(128) NOT NULL,
        item_key TEXT,data LONGTEXT NOT NULL,PRIMARY KEY(batch_id,sequence)""",
    "scoring": f"""{_KEY},source_sha256 VARCHAR(128) NOT NULL,phase VARCHAR(64) NOT NULL,
        data LONGTEXT NOT NULL,{_ORDER},PRIMARY KEY(batch_id,`key`),
        FOREIGN KEY(batch_id,`key`) REFERENCES {_PREFIX}executions(batch_id,`key`)""",
    "execution_history": f"""{_KEY},attempt_id VARCHAR(96) NOT NULL,version INT NOT NULL,
        data LONGTEXT NOT NULL,scoring_data LONGTEXT,PRIMARY KEY(batch_id,`key`,attempt_id)""",
    "retained_sandboxes": f"""attempt_id VARCHAR(96) NOT NULL,data LONGTEXT NOT NULL,
        {_ORDER},PRIMARY KEY(batch_id,attempt_id)""",
}


class StateDatabaseError(E2EError):
    """A database fault, including an unknown commit outcome. Never replay blindly."""

    @property
    def transient(self):
        return str(self) in {"BATCH_MYSQL_ERROR_" + str(code)
                             for code in (1205, 1213, 2003, 2006, 2013)}


class _Row(tuple):
    """Match sqlite3.Row's name and positional access for buffered MySQL reads."""

    def __getitem__(self, key):
        return super().__getitem__(self.names[key] if isinstance(key, str) else key)


class BatchSQL:
    def __init__(self, connection, batch_id=None):
        self.connection = connection
        self.batch_id = batch_id
        self._events = []

    def execute(self, sql, args=()):
        # Legacy SQLite migrations and raw SQLite diagnostics only.
        if self.batch_id:
            raise ValueError("Unscoped SQL is unavailable for MySQL")
        return self.connection.execute(sql, args)

    def _table(self, name):
        if name not in _COLUMNS:
            raise ValueError(name)
        return (_PREFIX if self.batch_id else "") + name

    def _run(self, sql, args):
        if not self.batch_id:
            result = self.execute(sql, args)
            if result.description:
                return result.fetchall()
            return None
        with self.connection.cursor() as cursor:
            cursor.execute(sql.replace("?", "%s"), args)
            if cursor.description:
                names = {column[0]: i for i, column in enumerate(cursor.description)}
                rows = []
                for record in cursor:
                    row = _Row(record)
                    row.names = names
                    rows.append(row)
                return rows

    def has_table(self, name):
        return bool(self.batch_id or self.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())

    def _where(self, where, args):
        if self.batch_id:
            where = "batch_id=?" + (f" AND ({where})" if where else "")
            args = (self.batch_id, *args)
        return (" WHERE " + where if where else ""), args

    def select(self, table, where="", args=(), *, fields="*", tail=""):
        condition, params = self._where(where, args)
        return self._run(f"SELECT {fields} FROM {self._table(table)}{condition} {tail}", params)

    def one(self, *args, **kwargs):
        return next(iter(self.select(*args, **kwargs)), None)

    def update(self, table, assignments, where, args):
        split = assignments.count("?")
        condition, params = self._where(where, args[split:])
        self._run(f"UPDATE {self._table(table)} SET {assignments}{condition}",
                  (*args[:split], *params))

    def delete_score(self, key):
        condition, params = self._where("`key`=?", (key,))
        self._run(f"DELETE FROM {self._table('scoring')}{condition}", params)

    def insert(self, table, values, *, replace=False):
        columns = _COLUMNS[table]
        if self.batch_id:
            if table == "events":
                # Publish state and its events in one commit. Acquire the shared
                # sequence row only after all per-execution work has finished.
                self._events.append(values)
                return
            columns, values = "batch_id," + columns, (self.batch_id, *values)
        placeholders = ",".join("?" for _ in values)
        action = "REPLACE" if replace else "INSERT"
        self._run(f"{action} INTO {self._table(table)} ({columns}) VALUES ({placeholders})", values)

    def flush_events(self):
        if not self._events:
            return
        with self.connection.cursor() as cursor:
            cursor.execute(f"UPDATE {_PREFIX}metadata SET value=LAST_INSERT_ID(CAST(value AS UNSIGNED)+%s) "
                           "WHERE batch_id=%s AND `key`='event_sequence'", (len(self._events), self.batch_id))
            if cursor.rowcount != 1:
                raise StateDatabaseError("BATCH_MYSQL_EVENT_COUNTER_MISSING")
            cursor.execute("SELECT LAST_INSERT_ID()")
            end = int(cursor.fetchone()[0])
            cursor.executemany(f"INSERT INTO {_PREFIX}events (batch_id,sequence,at,kind,item_key,data) "
                               "VALUES (%s,%s,%s,%s,%s,%s)",
                               [(self.batch_id, seq, *event) for seq, event in
                                enumerate(self._events, start=end - len(self._events) + 1)])
        self._events.clear()


@contextmanager
def mysql_transaction(batch_id, *, initialize=False, readonly=False, execution_key=None):
    try:
        import pymysql
    except ImportError as exc:
        raise StateDatabaseError("BATCH_MYSQL_DRIVER_MISSING") from exc
    config = {name: os.environ.get("MYSQL_" + name.upper())
              for name in ("host", "port", "user", "password", "database")}
    if not all(config[k] for k in ("host", "user", "database")):
        raise StateDatabaseError("BATCH_MYSQL_CONFIG_MISSING")
    config["port"] = int(config["port"] or 3306)
    try:
        with pymysql.connect(**config, charset="utf8mb4", connect_timeout=5,
                             read_timeout=75, write_timeout=75, autocommit=False) as connection:
            with connection.cursor() as cursor:
                if initialize:
                    # DDL commits implicitly. Keep it outside the state transaction.
                    for name, columns in _SCHEMA.items():
                        cursor.execute(f"""CREATE TABLE IF NOT EXISTS {_PREFIX}{name} (
                            batch_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,{columns})
                            ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin""")
                # Bound server-side lock waits below the client's socket deadline.
                cursor.execute("SET SESSION innodb_lock_wait_timeout=15")
                cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
                cursor.execute("START TRANSACTION READ ONLY" if readonly else "START TRANSACTION")
            db = BatchSQL(connection, batch_id)
            if not initialize:
                # Exclusive for rerun/claim/ownership, shared + a row lock
                # for independent workers. Readers use an MVCC snapshot.
                lock = "FOR UPDATE" if execution_key is None else "FOR SHARE"
                if not db.one("metadata", "`key`='plan_sha256'", fields="value", tail="" if readonly else lock):
                    raise StateDatabaseError("BATCH_MYSQL_STATE_MISSING")
                if execution_key is not None:
                    db.one("executions", "`key`=?", (execution_key,), fields="phase", tail="FOR UPDATE")
            yield db
            if not readonly:
                db.flush_events()
                connection.commit()
            # Closing an uncommitted connection rolls back, including on error.
    except pymysql.MySQLError as exc:
        code = exc.args[0] if exc.args and isinstance(exc.args[0], int) else "UNKNOWN"
        raise StateDatabaseError(f"BATCH_MYSQL_ERROR_{code}") from None
