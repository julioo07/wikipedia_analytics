from pyspark.sql import SparkSession
from pyspark.sql.functions import *

# 1. Inicializar Spark
spark = SparkSession.builder \
    .appName("WikipediaWordAnalysis") \
    .config("spark.jars", "/opt/bitnami/spark/jars/mysql-connector-java-8.0.25.jar") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# 2. Leer datos de HDFS
df = spark.read.json("hdfs://namenode:9000/data/*.json")

# 3. Análisis de palabras individuales
word_analysis = df.select(
    explode("words").alias("word"),
    col("url"),
    col("title")
).groupBy("word", "url", "title").agg(
    count("*").alias("count")
).orderBy("word", desc("count"))

# 4. Análisis de bigrams (pares)
bigram_analysis = df.select(
    explode("bigrams").alias("bigram"),
    col("url"),
    col("title")
).filter(size("bigram") == 2).select(
    col("bigram")[0].alias("word1"),
    col("bigram")[1].alias("word2"),
    col("url"),
    col("title")
).groupBy("word1", "word2", "url", "title").agg(
    count("*").alias("count")
).orderBy("word1", "word2", desc("count"))

# 5. Análisis de trigrams (tripletas)
trigram_analysis = df.select(
    explode("word_triplets").alias("trigram"),
    col("url"),
    col("title")
).filter(size("trigram") == 3).select(
    col("trigram")[0].alias("word1"),
    col("trigram")[1].alias("word2"),
    col("trigram")[2].alias("word3"),
    col("url"),
    col("title")
).groupBy("word1", "word2", "word3", "url", "title").agg(
    count("*").alias("count")
).orderBy("word1", "word2", "word3", desc("count"))

# 6. Palabras distintas por página
unique_words_per_page = df.select(
    col("url"),
    col("title"),
    explode("words").alias("word")
).dropDuplicates(["url", "word"]).groupBy("url", "title").agg(
    count("word").alias("unique_word_count")
)

# 7. Cantidad de links distintos por página
link_counts = df.select(
    col("url"),
    col("title"),
    size("links").alias("link_count")
).orderBy(desc("link_count"))

# 8. Porcentaje que representa cada palabra del total en su página
word_percentage = df.select(
    col("url"),
    col("title"),
    size("words").alias("total_words"),
    explode("words").alias("word")
).groupBy("url", "title", "word", "total_words").agg(
    count("*").alias("word_count")
).withColumn("percentage", (col("word_count") / col("total_words")) * 100)

# 9. Grafo de enlaces entre páginas

# Explode links para obtener una fila por enlace
exploded_links = df.select(
    col("url").alias("source_url"),
    col("title").alias("source_title"),
    explode("links").alias("target_url")
)

# Intentar unir para obtener el título de la página destino
df_titles = df.select(
    col("url").alias("target_url"),
    col("title").alias("target_title")
)

graph_edges = exploded_links.join(df_titles, on="target_url", how="left").distinct()

# 10.1 Densidad de enlaces por página
link_density = df.select(
    col("url"),
    col("title"),
    size("links").alias("link_count"),
    size("words").alias("word_count")
).withColumn(
    "link_density", col("link_count") / col("word_count")
)

# 10.2 Palabra más frecuente por página
from pyspark.sql.window import Window

# Conteo de palabras por página
word_counts = df.select(
    col("url"),
    col("title"),
    explode("words").alias("word")
).groupBy("url", "title", "word").agg(
    count("*").alias("count")
)

# Crear una ventana para ordenar las palabras por frecuencia por página
windowSpec = Window.partitionBy("url").orderBy(desc("count"))

most_frequent_word = word_counts.withColumn(
    "rank", row_number().over(windowSpec)
).filter(col("rank") == 1).drop("rank")

# Función para guardar en MariaDB
def write_to_mysql(df, table_name):
    df.write.format("jdbc") \
        .option("url", "jdbc:mysql://mariadb:3306/wikipedia") \
        .option("dbtable", table_name) \
        .option("user", "root") \
        .option("password", "password") \
        .mode("overwrite") \
        .save()

# Guardar todos los análisis en MariaDB
write_to_mysql(word_analysis, "word_analysis")
write_to_mysql(bigram_analysis, "bigram_analysis")
write_to_mysql(trigram_analysis, "trigram_analysis")
write_to_mysql(unique_words_per_page, "unique_words_per_page")
write_to_mysql(link_counts, "link_counts")
write_to_mysql(word_percentage, "word_percentage")
write_to_mysql(link_density, "link_density")
write_to_mysql(graph_edges, "page_links_graph")
write_to_mysql(most_frequent_word, "most_frequent_word")

# Finalizar Spark
spark.stop()
