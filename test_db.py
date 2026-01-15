from neo4j import GraphDatabase

# ВСТАВЬТЕ СЮДА ВАШИ ДАННЫЕ ДЛЯ ПРОВЕРКИ
URI = "neo4j+s://b4538fa1.databases.neo4j.io"
AUTH = ("neo4j", "k0Qyf45UlDVl06P_NUbjF0mgCR0Zeg2EAKgiL7TJagE")

try:
    with GraphDatabase.driver(URI, auth=AUTH) as driver:
        driver.verify_connectivity()
        print("✅ УРА! Связь с базой установлена!")
except Exception as e:
    print(f"❌ Ошибка: {e}")