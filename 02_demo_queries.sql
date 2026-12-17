-- Основные операции SQL на реальных данных Iris.
-- Сначала запустите python3 create_database.py (схема + импорт).
PRAGMA foreign_keys = ON;

-- 1. SELECT: справочник видов ирисов.
SELECT id, name FROM species ORDER BY id;

-- 2. WHERE, ORDER BY, LIMIT: растения с длинными лепестками.
SELECT id, petal_length_cm, petal_width_cm
FROM flowers
WHERE petal_length_cm > 6.0
ORDER BY petal_length_cm DESC, id
LIMIT 8;

-- 3. JOIN: измерения и название вида из связанных таблиц.
SELECT f.id, s.name, f.sepal_length_cm, f.sepal_width_cm,
       f.petal_length_cm, f.petal_width_cm
FROM flowers AS f
JOIN species AS s ON s.id = f.species_id
ORDER BY f.id
LIMIT 10;

-- 4. GROUP BY и агрегаты: статистика длины лепестков по видам.
SELECT s.name, COUNT(*) AS flower_count,
       ROUND(AVG(f.petal_length_cm), 3) AS mean_petal_length_cm,
       MIN(f.petal_length_cm) AS min_petal_length_cm,
       MAX(f.petal_length_cm) AS max_petal_length_cm
FROM flowers AS f
JOIN species AS s ON s.id = f.species_id
GROUP BY s.id, s.name
ORDER BY s.name;

-- 5. HAVING: виды со средней длиной лепестка больше 4 см.
SELECT s.name, ROUND(AVG(f.petal_length_cm), 3) AS mean_petal_length_cm
FROM flowers AS f
JOIN species AS s ON s.id = f.species_id
GROUP BY s.id, s.name
HAVING AVG(f.petal_length_cm) > 4.0
ORDER BY s.name;

-- 6. Подзапрос: растения с чашелистиками длиннее общего среднего.
SELECT id, sepal_length_cm
FROM flowers
WHERE sepal_length_cm > (SELECT AVG(sepal_length_cm) FROM flowers)
ORDER BY sepal_length_cm DESC, id
LIMIT 5;

-- 7. INSERT: временная УЧЕБНАЯ запись, не наблюдение из UCI.
-- Все изменения ниже отменяются через ROLLBACK.
BEGIN TRANSACTION;
INSERT INTO flowers
    (species_id, sepal_length_cm, sepal_width_cm, petal_length_cm, petal_width_cm)
VALUES ((SELECT id FROM species WHERE name = 'Iris-setosa'), 5.0, 3.4, 1.5, 0.2);
SELECT * FROM flowers WHERE id = last_insert_rowid();

-- 8. UPDATE: меняем только добавленную запись.
UPDATE flowers SET petal_length_cm = 1.6 WHERE id = last_insert_rowid();
SELECT * FROM flowers WHERE id = last_insert_rowid();

-- 9. DELETE: удаляем добавленную запись.
DELETE FROM flowers WHERE id = last_insert_rowid();
SELECT COUNT(*) AS count_after_delete FROM flowers;

-- 10. Изменяем исходную строку для наглядной демонстрации отмены.
UPDATE flowers SET sepal_length_cm = 99.0 WHERE id = 1;
SELECT id, sepal_length_cm AS temporary_value FROM flowers WHERE id = 1;
ROLLBACK;
SELECT id, sepal_length_cm AS restored_value FROM flowers WHERE id = 1;
SELECT COUNT(*) AS original_flower_count FROM flowers;
