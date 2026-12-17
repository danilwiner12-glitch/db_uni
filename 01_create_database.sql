-- SQLite: схема базы научного набора Iris (UCI).
-- Строки из data/iris.data загружает create_database.py.
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;
CREATE TABLE species (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE flowers (
    -- id соответствует номеру строки исходного набора.
    id INTEGER PRIMARY KEY,
    species_id INTEGER NOT NULL REFERENCES species(id),
    sepal_length_cm REAL NOT NULL CHECK (sepal_length_cm > 0),
    sepal_width_cm REAL NOT NULL CHECK (sepal_width_cm > 0),
    petal_length_cm REAL NOT NULL CHECK (petal_length_cm > 0),
    petal_width_cm REAL NOT NULL CHECK (petal_width_cm > 0)
);
CREATE INDEX idx_flowers_species ON flowers(species_id);
-- COMMIT выполняет загрузчик после импорта всех строк.
