"""Демонстрация SQL на научном наборе Iris, без сторонних библиотек."""

from pathlib import Path
import sqlite3

from create_database import DATABASE, create_database


ROOT = Path(__file__).resolve().parent


def statements(source):
    """Разделение учебного SQL по полным операторам, включая комментарии."""
    buffer = ""
    for line in source.splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            yield buffer.strip()
            buffer = ""
    if buffer.strip():
        raise ValueError("Незавершенный SQL-оператор в конце файла")


def main():
    if not DATABASE.exists():
        create_database()
    # Режим autocommit позволяет управлять транзакциями из SQL-файлов.
    connection = sqlite3.connect(DATABASE, isolation_level=None)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        print(f"Используется база: {DATABASE}")

        source = (ROOT / "02_demo_queries.sql").read_text(encoding="utf-8")
        for statement in statements(source):
            print(f"\n{statement}")
            cursor = connection.execute(statement)
            if cursor.description:
                print(" | ".join(column[0] for column in cursor.description))
                for row in cursor:
                    print(" | ".join(str(value) for value in row))
            elif cursor.rowcount >= 0:
                print(f"Затронуто строк: {cursor.rowcount}")
        print("\nГотово. Учебные изменения отменены, исходные данные сохранены.")
    finally:
        if connection.in_transaction:
            connection.rollback()
        connection.close()


if __name__ == "__main__":
    main()
