-- Средняя длина лепестка по видам, в сантиметрах.
SELECT s.name AS species, AVG(f.petal_length_cm) AS mean_length_cm
FROM flowers AS f
JOIN species AS s ON s.id = f.species_id
GROUP BY s.id, s.name
ORDER BY s.name;
