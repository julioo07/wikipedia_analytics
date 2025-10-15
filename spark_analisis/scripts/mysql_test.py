import pymysql

try:
    conn = pymysql.connect(host='mariadb', port=3306, user='root', password='password')
    print("Conexión exitosa")
    conn.close()
except Exception as e:
    print(f"Fallo en la conexión: {e}")
