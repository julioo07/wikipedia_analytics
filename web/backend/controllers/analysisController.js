const pool = require('../db');

// Obtener todos los análisis disponibles
exports.getAllAnalytics = async (req, res) => {
  try {
    const [
      wordStats, 
      bigramStats,
      trigramStats,
      uniqueWords,
      linkStats,
      wordPercentage,
      linkDensity,
      frequentWords,
      graphData
    ] = await Promise.all([
      pool.query("SELECT * FROM word_analysis ORDER BY count DESC LIMIT 100"),
      pool.query("SELECT * FROM bigram_analysis ORDER BY count DESC LIMIT 100"),
      pool.query("SELECT * FROM trigram_analysis ORDER BY count DESC LIMIT 100"),
      pool.query("SELECT * FROM unique_words_per_page ORDER BY unique_word_count DESC"),
      pool.query("SELECT * FROM link_counts ORDER BY link_count DESC"),
      pool.query("SELECT * FROM word_percentage ORDER BY percentage DESC LIMIT 100"),
      pool.query("SELECT * FROM link_density ORDER BY link_density DESC"),
      pool.query("SELECT * FROM most_frequent_word"),
      pool.query("SELECT * FROM page_links_graph LIMIT 200"),
      pool.query("SELECT source_url, source_title, target_url, target_title FROM page_links_graph LIMIT 1000")
    ]);

    res.json({
      wordStats: wordStats[0],
      bigramStats: bigramStats[0],
      trigramStats: trigramStats[0],
      uniqueWords: uniqueWords[0],
      linkStats: linkStats[0],
      wordPercentage: wordPercentage[0],
      linkDensity: linkDensity[0],
      frequentWords: frequentWords[0],
      graphData: graphData[0]
    });
  } catch (err) {
    console.error("Error en getAllAnalytics:", err);
    res.status(500).json({ error: err.message });
  }
};

// Obtener las estadísticas de una página por palabra
exports.getWordStats = async (req, res) => {
  const { word } = req.query;
  console.log("📥 Parámetro recibido:", word);

  if (!word) {
    return res.status(400).json({ error: "Parámetro 'word' requerido." });
  }

  try {
    const [rows] = await pool.query(`
      SELECT * FROM word_analysis 
      WHERE word = ? 
      ORDER BY count DESC
      LIMIT 10
    `, [word]);
    console.log("Resultados:", rows.length);
    res.json(rows);
  } catch (err) {
    console.error("Error getWordStats:", err); 
    res.status(500).json({ error: err?.message || 'Error desconocido' }); 
  }
};


// Obtener todas las estadísticas por URL
exports.getPageStats = async (req, res) => {
  const { url } = req.query;
  
  if (!url) {
    return res.status(400).json({ error: "Parámetro 'url' requerido." });
  }

  try {
    const [
      wordStats,
      bigramStats,
      trigramStats,
      uniqueWords,
      linkCount,
      wordPercentage,
      linkDensity,
      frequentWord,
      graphLinks
    ] = await Promise.all([
      pool.query("SELECT * FROM word_analysis WHERE url = ? ORDER BY count DESC LIMIT 50", [url]),
      pool.query("SELECT * FROM bigram_analysis WHERE url = ? ORDER BY count DESC LIMIT 50", [url]),
      pool.query("SELECT * FROM trigram_analysis WHERE url = ? ORDER BY count DESC LIMIT 50", [url]),
      pool.query("SELECT * FROM unique_words_per_page WHERE url = ?", [url]),
      pool.query("SELECT * FROM link_counts WHERE url = ?", [url]),
      pool.query("SELECT * FROM word_percentage WHERE url = ? ORDER BY percentage DESC LIMIT 20", [url]),
      pool.query("SELECT * FROM link_density WHERE url = ?", [url]),
      pool.query("SELECT * FROM most_frequent_word WHERE url = ?", [url]),
      pool.query(`
        SELECT 
          plg.source_url, 
          plg.source_title,
          plg.target_url,
          COALESCE(p.title, 'Sin título') as target_title
        FROM page_links_graph plg
        LEFT JOIN (
          SELECT url, title FROM word_analysis GROUP BY url, title
          UNION
          SELECT url, title FROM bigram_analysis GROUP BY url, title
          UNION
          SELECT url, title FROM trigram_analysis GROUP BY url, title
        ) p ON plg.target_url = p.url
        WHERE plg.source_url = ?
        LIMIT 50
      `, [url])
    ]);

    res.json({
      wordStats: wordStats[0],
      bigramStats: bigramStats[0],
      trigramStats: trigramStats[0],
      uniqueWords: uniqueWords[0][0] || {},
      linkCount: linkCount[0][0] || {},
      wordPercentage: wordPercentage[0],
      linkDensity: linkDensity[0][0] || {},
      frequentWord: frequentWord[0][0] || {},
      graphLinks: graphLinks[0]
    });
  } catch (err) {
    console.error("Error en getPageStats:", err);
    res.status(500).json({ error: err.message });
  }
};

exports.getLinkGraph = async (req, res) => {
  try {
    const [rows] = await pool.query("SELECT * FROM page_links_graph");
    res.json(rows);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
};

