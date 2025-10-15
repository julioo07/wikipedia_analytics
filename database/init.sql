-- Crear el usuario root si no existe, con contraseña 'password'
CREATE USER IF NOT EXISTS 'root'@'%' IDENTIFIED BY 'password';

-- Establecer la contraseña a 'password'
ALTER USER 'root'@'%' IDENTIFIED BY 'password';

-- Otorgar todos los privilegios, incluyendo el permiso de otorgarlos a otros
GRANT ALL PRIVILEGES ON *.* TO 'root'@'%' WITH GRANT OPTION;

-- Aplicar los cambios
FLUSH PRIVILEGES;

CREATE DATABASE IF NOT EXISTS wikipedia;
USE wikipedia;

-- 1. Palabras individuales
CREATE TABLE IF NOT EXISTS word_analysis (
    word VARCHAR(255) NOT NULL,
    url VARCHAR(512) NOT NULL,
    title VARCHAR(512) NOT NULL,
    count INT NOT NULL,
    PRIMARY KEY (word, url)
);

-- 2. Bigrams (pares)
CREATE TABLE IF NOT EXISTS bigram_analysis (
    word1 VARCHAR(255) NOT NULL,
    word2 VARCHAR(255) NOT NULL,
    url VARCHAR(512) NOT NULL,
    title VARCHAR(512) NOT NULL,
    count INT NOT NULL,
    PRIMARY KEY (word1, word2, url)
);

-- 3. Trigrams (tripletas)
CREATE TABLE IF NOT EXISTS trigram_analysis (
    word1 VARCHAR(255) NOT NULL,
    word2 VARCHAR(255) NOT NULL,
    word3 VARCHAR(255) NOT NULL,
    url VARCHAR(512) NOT NULL,
    title VARCHAR(512) NOT NULL,
    count INT NOT NULL,
    PRIMARY KEY (word1, word2, word3, url)
);

-- 6. Palabras únicas por página
CREATE TABLE IF NOT EXISTS unique_words_per_page (
    url VARCHAR(512) NOT NULL PRIMARY KEY,
    title VARCHAR(512) NOT NULL,
    unique_word_count INT NOT NULL
);

-- 7. Conteo de enlaces por página
CREATE TABLE IF NOT EXISTS link_counts (
    url VARCHAR(512) NOT NULL PRIMARY KEY,
    title VARCHAR(512) NOT NULL,
    link_count INT NOT NULL
);

-- 8. Porcentaje de cada palabra por página
CREATE TABLE IF NOT EXISTS word_percentage (
    url VARCHAR(512) NOT NULL,
    title VARCHAR(512) NOT NULL,
    word VARCHAR(255) NOT NULL,
    total_words INT NOT NULL,
    word_count INT NOT NULL,
    percentage FLOAT NOT NULL,
    PRIMARY KEY (url, word)
);

CREATE TABLE IF NOT EXISTS page_links_graph (
    source_url VARCHAR(512) NOT NULL,
    source_title VARCHAR(512) NOT NULL,
    target_url VARCHAR(512) NOT NULL,
    target_title VARCHAR(512),
    PRIMARY KEY (source_url, target_url)
);

CREATE TABLE IF NOT EXISTS link_density (
    url VARCHAR(512) NOT NULL PRIMARY KEY,
    title VARCHAR(512) NOT NULL,
    link_count INT NOT NULL,
    word_count INT NOT NULL,
    link_density FLOAT NOT NULL
);

CREATE TABLE IF NOT EXISTS most_frequent_word (
    url VARCHAR(512) NOT NULL PRIMARY KEY,
    title VARCHAR(512) NOT NULL,
    word VARCHAR(255) NOT NULL,
    count INT NOT NULL
);
