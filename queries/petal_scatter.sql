-- Каждый результат — одно растение; цвет точки задаёт вид.
SELECT f.petal_length_cm, f.petal_width_cm, s.name AS species
FROM flowers AS f
JOIN species AS s ON s.id = f.species_id
ORDER BY f.id;
