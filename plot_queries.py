"""Графики по результатам SQL: готовые примеры или собственный запрос."""

import argparse
import csv
import math
import os
from pathlib import Path
import sqlite3

from create_database import DATABASE, ROOT

# Кэш шрифтов в папке проекта; графический интерфейс не требуется.
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".matplotlib"))


PRESETS = [
    dict(file="species_count.sql", kind="bar", x="species", y="flower_count",
         group=None, title="Число растений каждого вида",
         xlabel="Вид ириса", ylabel="Растений"),
    dict(file="mean_petal_length.sql", kind="bar", x="species", y="mean_length_cm",
         group=None, title="Средняя длина лепестка",
         xlabel="Вид ириса", ylabel="Длина лепестка, см"),
    dict(file="petal_scatter.sql", kind="scatter", x="petal_length_cm", y="petal_width_cm",
         group="species", title="Размеры лепестков",
         xlabel="Длина лепестка, см", ylabel="Ширина лепестка, см"),
    dict(file="sepal_histogram.sql", kind="hist", x="sepal_length_cm", y=None,
         group=None, title="Распределение длины чашелистика",
         xlabel="Длина чашелистика, см", ylabel="Растений"),
]


def read_query(connection, path):
    """Один SQL-запрос; подключение открыто только для чтения."""
    sql = Path(path).read_text(encoding="utf-8")
    cursor = connection.execute(sql)
    if cursor.description is None:
        raise ValueError("SQL должен возвращать таблицу результатов")
    columns = [column[0] for column in cursor.description]
    if len(set(columns)) != len(columns):
        raise ValueError("Названия столбцов должны быть уникальными: используйте AS")
    rows = cursor.fetchall()
    if not rows:
        raise ValueError("Запрос не вернул строк: измените условия WHERE")
    return sql, columns, rows


def numeric(values, name):
    if any(not isinstance(value, (int, float)) or not math.isfinite(value) for value in values):
        raise ValueError(f"Столбец {name!r} должен содержать конечные числа без NULL")
    return values


def draw(ax, columns, rows, *, kind, x, y=None, group=None, title="",
         xlabel=None, ylabel=None, bins=12):
    required = [x] + ([y] if kind != "hist" else []) + ([group] if group else [])
    if any(name not in columns for name in required):
        raise ValueError(f"Проверьте --x, --y и --group. Доступные столбцы: {', '.join(columns)}")
    if group and kind not in ("scatter", "line"):
        raise ValueError("--group поддерживается для scatter и line")
    ix = columns.index(x)
    iy = columns.index(y) if kind != "hist" else None
    colors = ["#267b9b", "#e29035", "#8755a1", "#4e937a"]

    if kind == "hist":
        values = numeric([row[ix] for row in rows], x)
        ax.hist(values, bins=bins, color=colors[0], edgecolor="white")
    elif kind == "bar":
        labels = [str(row[ix]) for row in rows]
        if len(set(labels)) != len(labels):
            raise ValueError("Для bar нужны уникальные категории x; сгруппируйте строки через GROUP BY")
        values = numeric([row[iy] for row in rows], y)
        bars = ax.bar(labels, values, color=[colors[i % len(colors)] for i in range(len(values))])
        ax.bar_label(bars, labels=[f"{v:.3g}" for v in values], padding=4)
        ax.margins(y=0.15)
        ax.tick_params(axis="x", labelrotation=15)
    else:
        # У линии сохраняется порядок SQL-результата; задавайте ORDER BY в запросе.
        ig = columns.index(group) if group else None
        groups = list(dict.fromkeys(row[ig] for row in rows)) if group else [None]
        for index, label in enumerate(groups):
            selected = [row for row in rows if row[ig] == label] if group else rows
            xs = numeric([row[ix] for row in selected], x)
            ys = numeric([row[iy] for row in selected], y)
            options = dict(color=colors[index % len(colors)], label=str(label) if group else None)
            if kind == "scatter":
                ax.scatter(xs, ys, s=35, alpha=0.75, **options)
            else:
                ax.plot(xs, ys, marker="o", markersize=4, **options)
        if group:
            ax.legend(frameon=False, fontsize=9)

    ax.set(title=title, xlabel=xlabel or x,
           ylabel=ylabel or ("Число наблюдений" if kind == "hist" else y))
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.2)
    ax.spines[["top", "right"]].set_visible(False)


def save_result(output, stem, sql, columns, rows):
    # CSV сохраняет ровно таблицу, использованную для графика.
    with (output / f"{stem}.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        writer.writerows(rows)
    (output / f"{stem}.sql").write_text(sql, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE, help="База SQLite")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "charts", help="Папка результатов")
    parser.add_argument("--query-file", type=Path, help="Файл с одним собственным SELECT или WITH ... SELECT")
    parser.add_argument("--kind", choices=("bar", "scatter", "hist", "line"), default="bar")
    parser.add_argument("--x", help="Столбец оси x (для hist — столбец измерений)")
    parser.add_argument("--y", help="Числовой столбец оси y")
    parser.add_argument("--group", help="Столбец группировки по цвету для scatter/line")
    parser.add_argument("--title", default="Результат SQL-запроса")
    parser.add_argument("--xlabel", help="Подпись оси x")
    parser.add_argument("--ylabel", help="Подпись оси y")
    parser.add_argument("--bins", type=int, default=12, help="Число интервалов гистограммы")
    args = parser.parse_args(argv)
    if args.bins < 1:
        parser.error("--bins должен быть положительным")
    if args.query_file and (not args.x or (args.kind != "hist" and not args.y)):
        parser.error("Для своего запроса укажите --x и --y (для hist нужен только --x)")
    if not args.database.is_file():
        parser.error("База не найдена. Сначала выполните python3 create_database.py")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        parser.exit(1, "Установите зависимости: python3 -m pip install -r requirements.txt\n")

    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.titleweight": "bold",
                         "axes.titlesize": 13, "figure.facecolor": "white"})
    output = args.output_dir
    try:
        # mode=ro исключает изменение исходной базы пользовательским SQL.
        connection = sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            connection.execute("PRAGMA query_only = ON")
            specs = ([dict(file=args.query_file, kind=args.kind, x=args.x, y=args.y,
                           group=args.group, title=args.title, xlabel=args.xlabel, ylabel=args.ylabel)]
                     if args.query_file else PRESETS)
            jobs = []
            for spec in specs:
                path = args.query_file if args.query_file else ROOT / "queries" / spec["file"]
                sql, columns, rows = read_query(connection, path)
                options = {key: value for key, value in spec.items() if key != "file"}
                jobs.append((Path(path).stem, sql, columns, rows, options))
        finally:
            connection.close()

        output.mkdir(parents=True, exist_ok=True)
        for stem, sql, columns, rows, options in jobs:
            fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
            try:
                draw(ax, columns, rows, bins=args.bins, **options)
                fig.savefig(output / f"{stem}.png", dpi=160)
                save_result(output, stem, sql, columns, rows)
                print(f"{stem}: {len(rows)} строк → {output / (stem + '.png')}")
            finally:
                plt.close(fig)

        if not args.query_file:
            fig, axes = plt.subplots(2, 2, figsize=(14, 10), layout="constrained")
            try:
                for ax, (_, _, columns, rows, options) in zip(axes.flat, jobs):
                    draw(ax, columns, rows, bins=args.bins, **options)
                fig.suptitle("Iris • Графики по SQL-запросам", fontsize=18, fontweight="bold")
                fig.savefig(output / "overview.png", dpi=150)
                print(f"Обзор: {output / 'overview.png'}")
            finally:
                plt.close(fig)
    except (sqlite3.Error, OSError, ValueError) as error:
        parser.exit(1, f"Ошибка: {error}\n")


if __name__ == "__main__":
    main()
