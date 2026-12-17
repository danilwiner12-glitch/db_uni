-- Число растений каждого вида. Оси: x — вид, y — число растений.
SELECT s.name AS species, COUNT(*) AS flower_count
FROM flowers AS f
JOIN species AS s ON s.id = f.species_id
GROUP BY s.id, s.name
ORDER BY s.name;
