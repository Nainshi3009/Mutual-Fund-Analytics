"""
Run all analytical SQL queries in sql/queries.sql against the SQLite database.

Each numbered query is executed separately. SQL errors are reported and do not
stop the remaining queries. Output is written to the terminal and to
reports/sql_query_results.txt.
"""

from pathlib import Path
import re
import sqlite3
import sys


PROJECT_ROOT = Path(__file__).resolve().parent
DATABASE_PATH = PROJECT_ROOT / "data" / "processed" / "bluestock_mf.db"
QUERIES_PATH = PROJECT_ROOT / "sql" / "queries.sql"
REPORTS_PATH = PROJECT_ROOT / "reports"
RESULTS_PATH = REPORTS_PATH / "sql_query_results.txt"

QUERY_HEADER = re.compile(r"^--\s*(\d+)\.\s*(.+)$")


def parse_queries(query_text: str) -> list[tuple[int, str, str]]:
    """Split queries.sql into numbered query blocks."""
    blocks = re.split(
        r"(?=^--\s*\d+\.\s*.+$)",
        query_text,
        flags=re.MULTILINE,
    )

    queries = []
    for block in blocks:
        lines = block.strip().splitlines()
        if not lines:
            continue

        header_match = QUERY_HEADER.match(lines[0].strip())
        if not header_match:
            continue

        query_number = int(header_match.group(1))
        title = header_match.group(2).strip()

        sql_lines = [
            line
            for line in lines[1:]
            if not line.strip().startswith("--")
        ]
        sql = "\n".join(sql_lines).strip()
        sql = sql.rstrip(";").strip()

        if sql:
            queries.append((query_number, title, sql))

    return sorted(queries)


def display_value(value) -> str:
    """Convert a SQLite value to a short, readable string."""
    if value is None:
        return "NULL"
    return str(value)


def format_table(column_names: list[str], rows: list[tuple]) -> str:
    """Format query rows as a simple text table."""
    if not rows:
        return "(No rows)"

    text_rows = [
        [display_value(value) for value in row]
        for row in rows
    ]
    table_rows = [column_names] + text_rows

    widths = [
        max(len(row[index]) for row in table_rows)
        for index in range(len(column_names))
    ]

    separator = "+" + "+".join("-" * (width + 2) for width in widths) + "+"
    header = (
        "| "
        + " | ".join(
            name.ljust(width)
            for name, width in zip(column_names, widths)
        )
        + " |"
    )

    lines = [separator, header, separator]
    for row in text_rows:
        lines.append(
            "| "
            + " | ".join(
                value.ljust(width)
                for value, width in zip(row, widths)
            )
            + " |"
        )
    lines.append(separator)
    return "\n".join(lines)


def main() -> int:
    if not DATABASE_PATH.is_file():
        print(f"FAIL - Database not found: {DATABASE_PATH}")
        return 1
    if not QUERIES_PATH.is_file():
        print(f"FAIL - SQL file not found: {QUERIES_PATH}")
        return 1

    try:
        query_text = QUERIES_PATH.read_text(encoding="utf-8")
        queries = parse_queries(query_text)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"FAIL - Could not read queries.sql: {exc}")
        return 1

    if len(queries) != 10:
        print(
            "FAIL - Expected 10 numbered queries, "
            f"but found {len(queries)}."
        )
        return 1

    REPORTS_PATH.mkdir(parents=True, exist_ok=True)

    database_uri = (
        "file:"
        + DATABASE_PATH.resolve().as_posix()
        + "?mode=ro"
    )

    try:
        connection = sqlite3.connect(database_uri, uri=True)
    except sqlite3.Error as exc:
        print(f"FAIL - Could not open database read-only: {exc}")
        return 1

    output_lines = ["Mutual Fund Analytics - SQL Query Results", ""]
    passed = 0
    failed = 0

    try:
        for query_number, title, sql in queries:
            heading = f"Query {query_number}: {title}"
            output_lines.append(heading)

            try:
                cursor = connection.execute(sql)
                rows = cursor.fetchall()

                if cursor.description:
                    column_names = [
                        description[0]
                        for description in cursor.description
                    ]
                else:
                    column_names = []

                output_lines.append("PASS")
                if column_names:
                    output_lines.append(
                        "Columns: " + ", ".join(column_names)
                    )
                output_lines.append(format_table(column_names, rows))
                passed += 1
            except sqlite3.Error as exc:
                output_lines.append("FAIL")
                output_lines.append(f"SQL error: {exc}")
                failed += 1

            output_lines.append("")
    finally:
        connection.close()

    output_lines.append(
        f"SUMMARY: {passed} passed, {failed} failed"
    )
    report_text = "\n".join(output_lines)

    try:
        RESULTS_PATH.write_text(report_text, encoding="utf-8")
    except OSError as exc:
        print(f"FAIL - Could not write report: {exc}")
        return 1

    print(report_text)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
