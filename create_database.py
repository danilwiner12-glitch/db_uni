"""Создание SQLite-базы из скачанного Iris, без сторонних библиотек."""

import argparse
from collections import Counter
import csv
import hashlib
import math
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent
DATABASE = ROOT / "iris.sqlite3"
SOURCE = ROOT / "data" / "iris.data"
SOURCE_SHA256 = "6f608b71a7317216319b4d27b4d9bc84e6abd734eda7872b71a458569e2656c0"


def load_rows():
    """Проверяем оригинальный файл; значения и порядок строк не меняем."""
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Контрольная сумма data/iris.data не совпадает с оригиналом")
    rows = []
    with SOURCE.open(encoding="utf-8", newline="") as source:
        for row in csv.reader(source):
            if not row:
                continue
            if len(row) != 5:
                raise ValueError("Ожидалось четыре измерения и название вида")
            values = tuple(float(value) for value in row[:4])
            if not all(math.isfinite(value) and value > 0 for value in values):
                raise ValueError("Некорректное измерение")
            rows.append((*values, row[4]))
    expected = {"Iris-setosa": 50, "Iris-versicolor": 50, "Iris-virginica": 50}
    if Counter(row[4] for row in rows) != expected:
        raise ValueError("Ожидалось 150 растений: по 50 каждого из трех видов")
    return rows


def create_database(destination=DATABASE):
    rows = load_rows()
    destination = Path(destination)
    # Не перезаписываем существующую базу, даже если она пустая.
    with destination.open("xb"):
        pass
    connection = sqlite3.connect(destination, isolation_level=None)
    try:
        connection.executescript((ROOT / "01_create_database.sql").read_text(encoding="utf-8"))
        species = {name: index for index, name in enumerate(sorted({r[4] for r in rows}), 1)}
        connection.executemany(
            "INSERT INTO species (id, name) VALUES (?, ?)",
            [(index, name) for name, index in species.items()],
        )
        # Параметры передаются отдельно от SQL, без склейки строк запроса.
        connection.executemany(
            """INSERT INTO flowers
               (id, species_id, sepal_length_cm, sepal_width_cm, petal_length_cm, petal_width_cm)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [(index, species[row[4]], *row[:4]) for index, row in enumerate(rows, 1)],
        )
        connection.execute("COMMIT")
    except Exception:
        if connection.in_transaction:
            connection.rollback()
        connection.close()
        destination.unlink()  # Только созданный этой функцией незавершенный файл.
        raise
    else:
        connection.close()
    print(f"Создана база {destination}: 150 растений, 3 вида.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DATABASE, help="Путь к новой базе")
    args = parser.parse_args()
    try:
        create_database(args.output)
    except FileExistsError:
        parser.exit(1, "База уже существует. Выберите новый путь через --output или запустите run_demo.py.\n")
