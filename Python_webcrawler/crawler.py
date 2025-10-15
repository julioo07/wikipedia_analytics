# pip install beautifulsoup4 requests tenacity hdfs nltk python-dotenv
import os
import shutil
import requests
import re
import json
import threading
from hdfs import InsecureClient
from bs4 import BeautifulSoup
from datetime import datetime
from tenacity import retry, stop_after_attempt, wait_exponential
import nltk
from nltk.corpus import stopwords
from dotenv import load_dotenv

# Configuración inicial
load_dotenv()  # Carga variables de entorno desde .env
nltk.download('stopwords')

data = {}  

target_url = "https://en.wikipedia.org/wiki/Knife"
wiki_page = "https://en.wikipedia.org/wiki/"
max_pages = 15  # Para pruebas rápidas (aumentar si se quieren más)
num_workers = 5  # Hilos (reducido para pruebas)

# Estructuras de datos
urls_to_visit = set([target_url])
visited_urls = set()
visited_lock = threading.Lock()
session = requests.Session()

# Limpieza de texto
def clean_text(text):
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    stop_words = set(stopwords.words('english'))
    return [word for word in words if word not in stop_words and len(word) > 2]

# Mecanismo de reintentos
@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=4, max=10))
def fetch_url(url):
    response = session.get(url, timeout=10)
    response.raise_for_status()
    return response

def get_revisions_per_day(title):
    S = requests.Session()
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "prop": "revisions",
        "titles": title,
        "rvlimit": "500",
        "rvprop": "timestamp",
        "rvdir": "newer"
    }

    revisions_per_day = {}

    while True:
        response = S.get(url=url, params=params)
        data = response.json()

        pages = data["query"]["pages"]
        for page_id in pages:
            revisions = pages[page_id].get("revisions", [])
            for rev in revisions:
                date = rev["timestamp"].split("T")[0]
                revisions_per_day[date] = revisions_per_day.get(date, 0) + 1

        if "continue" in data:
            params.update(data["continue"])
        else:
            break

    return revisions_per_day


# Crawler principal
def crawler():
    data = []
    count = 0

    while urls_to_visit and count < max_pages:
        current_url = urls_to_visit.pop()
        
        # Verificación de URL antes de procesar
        with visited_lock:
            if current_url in visited_urls or not current_url.startswith(wiki_page):
                continue
            visited_urls.add(current_url)

        try:
            response = fetch_url(current_url)
            soup = BeautifulSoup(response.text, "html.parser")
            
            # Extracción de datos
            title = soup.title.get_text() if soup.title else "No title"
            body_elements = soup.find_all(["p", "ul", "ol"])
            
            clean_body = " ".join(
                re.sub(r'\[.+?\]', '', p.text)
                for p in body_elements
                if not (p.name in ["ul", "ol"] and p.attrs)
            )
            words = clean_text(clean_body)

            # Procesamiento de enlaces
            links = set()
            for link in soup.select("a[href]"):
                try:
                    url = link["href"]
                    absolute_url = requests.compat.urljoin(wiki_page, url)
                    if (absolute_url.startswith(wiki_page) and 
                        not any(x in absolute_url for x in ["File:", "Special:"])):
                        links.add(absolute_url)
                        urls_to_visit.add(absolute_url)
                except KeyError:
                    continue
            
            revision_data = get_revisions_per_day(title)

            # Estructura de datos por página
            page_data = {
            "url": current_url,
            "title": title,
            "words": words,
            "bigrams": list(zip(words, words[1:])),
            "word_triplets": list(zip(words, words[1:], words[2:])),
            "links": list(links),
            "outgoing_links": list(links),
            "link": current_url,
            "timestamp": datetime.now().isoformat(),
            "revisions_per_day": revision_data
        }

            data.append(page_data)
            count += 1

            print(f"Procesada página {count}: {title[:50]}...")

        except requests.exceptions.RequestException as e:
            print(f"Error de conexión en {current_url}: {str(e)}")
            continue
        except Exception as e:
            print(f"Error inesperado procesando {current_url}: {str(e)}")
            continue

    return data

# Subida a HDFS
import os
from hdfs import InsecureClient

def upload_to_hdfs(data):  # Asegúrate de recibir el parámetro
    namenode = os.getenv('HDFS_NAMENODE', 'namenode')
    port = os.getenv('HDFS_PORT', '9870')
    
    # Primero guarda localmente por si falla HDFS
    with open('test.json', 'w') as f:
        json.dump(data, f)
    
    # Intento de conexión a HDFS con reintentos
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def try_hdfs_upload():
        try:
            client = InsecureClient(f'http://{namenode}:{port}', user='root')
            client.makedirs('/data')
            client.upload('/data', 'test.json', overwrite=True)
            print("Datos subidos a HDFS")
        except Exception as e:
            print(f"Error en HDFS: {e}")
            raise
    
    try:
        try_hdfs_upload()
    except:
        print("Usando volumen compartido como respaldo")
        shutil.copy('test.json', '/data/test.json')

if __name__ == "__main__":
    print("Iniciando crawler...")
    start_time = datetime.now()
    
    # Ejecución paralela (versión simplificada para pruebas)
    threads = []
    results = []
    
    for _ in range(num_workers):
        thread = threading.Thread(target=lambda: results.extend(crawler()))
        threads.append(thread)
        thread.start()
    
    for thread in threads:
        thread.join()

    # Eliminar duplicados y guardar
    unique_data = list({page['url']: page for page in results}.values())
    
    with open("test.json", "w") as f:
        json.dump(unique_data, f, indent=2)
    
    upload_to_hdfs(unique_data)
    
    print(f"Tiempo total: {(datetime.now() - start_time).total_seconds():.2f} segundos")
    print(f"Páginas procesadas: {len(unique_data)}")