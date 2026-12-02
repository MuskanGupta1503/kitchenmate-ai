
"""Small compatibility layer for PostgreSQL and existing SQLite-style services."""

import re


ID_TABLES = {
    "ingredients",
    "recipes",
    "recipe_ingredients",
    "meal_plans",
    "meal_plan_items",
    "cooking_sessions",
    "cooking_tasks",
    "ingredient_nutrition",
    "recipe_nutrition",
}


class HybridRow(dict):
    """Dictionary row that also supports SQLite-style integer indexing."""

    def __getitem__(self, key):
        if isinstance(key, int):
            return tuple(self.values())[key]
        return super().__getitem__(key)


def hybrid_dict_row(cursor):
    """Psycopg row factory supporting both row['column'] and row[0]."""
    description = cursor.description

    # DDL and other commands may not return any columns.
    column_names = (
        [column.name for column in description]
        if description is not None
        else []
    )

    def make_row(values):
        return HybridRow(zip(column_names, values))

    return make_row


def translate_placeholders(sql):
    """Convert unquoted SQLite ? placeholders to PostgreSQL %s."""
    result = []
    i = 0
    quote = None
    line_comment = False
    block_comment = False

    while i < len(sql):
        char = sql[i]
        next_char = sql[i + 1] if i + 1 < len(sql) else ""

        if line_comment:
            result.append(char)
            if char == "\n":
                line_comment = False
            i += 1
            continue

        if block_comment:
            result.append(char)
            if char == "*" and next_char == "/":
                result.append("/")
                i += 2
                block_comment = False
            else:
                i += 1
            continue

        if quote:
            result.append(char)

            if char == quote:
                if next_char == quote:
                    result.append(next_char)
                    i += 2
                    continue
                quote = None

            elif char == "\\" and next_char:
                result.append(next_char)
                i += 2
                continue

            i += 1
            continue

        if char == "-" and next_char == "-":
            result.extend([char, next_char])
            i += 2
            line_comment = True
            continue

        if char == "/" and next_char == "*":
            result.extend([char, next_char])
            i += 2
            block_comment = True
            continue

        if char in ("'", '"'):
            quote = char
            result.append(char)
            i += 1
            continue

        if char == "?":
            result.append("%s")
        else:
            result.append(char)

        i += 1

    return "".join(result)


class PostgresCursor:
    def __init__(self, cursor, lastrowid=None, buffered_row=None):
        self._cursor = cursor
        self.lastrowid = lastrowid
        self._buffered_row = buffered_row

    def fetchone(self):
        if self._buffered_row is not None:
            row = self._buffered_row
            self._buffered_row = None
            return row
        return self._cursor.fetchone()

    def fetchall(self):
        rows = []
        if self._buffered_row is not None:
            rows.append(self._buffered_row)
            self._buffered_row = None
        rows.extend(self._cursor.fetchall())
        return rows

    def __iter__(self):
        while True:
            row = self.fetchone()
            if row is None:
                break
            yield row

    def __getattr__(self, name):
        return getattr(self._cursor, name)


class PostgresConnection:
    def __init__(self, connection):
        self._connection = connection

    def execute(self, sql, params=None):
        translated_sql = translate_placeholders(sql)
        lastrowid = None
        buffered_row = None

        match = re.match(
            r"\s*INSERT\s+INTO\s+([a-zA-Z_][a-zA-Z0-9_]*)",
            translated_sql,
            re.IGNORECASE,
        )

        if (
            match
            and match.group(1).lower() in ID_TABLES
            and not re.search(r"\bRETURNING\b", translated_sql, re.I)
        ):
            translated_sql = translated_sql.rstrip().rstrip(";")
            translated_sql += " RETURNING id"

        cursor = self._connection.execute(translated_sql, params)

        if match and match.group(1).lower() in ID_TABLES:
            returned_row = cursor.fetchone()
            if returned_row is not None:
                lastrowid = returned_row["id"]
                buffered_row = returned_row

        return PostgresCursor(
            cursor,
            lastrowid=lastrowid,
            buffered_row=buffered_row,
        )

    def __enter__(self):
        self._connection.__enter__()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return self._connection.__exit__(exc_type, exc_value, traceback)

    def __getattr__(self, name):
        return getattr(self._connection, name)


def connect_postgres(database_url):
    """Create a psycopg 3 connection with compatible row behavior."""
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError(
            "PostgreSQL support requires psycopg[binary]. "
            "Install it using: pip install 'psycopg[binary]'"
        ) from exc

    connection = psycopg.connect(
        database_url,
        row_factory=hybrid_dict_row,
    )

    return PostgresConnection(connection)
