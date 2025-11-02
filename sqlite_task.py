import sqlite3
import logging
import sys

# Подсказки:
# Используйте модуль sqlite3 для работы с базой данных.
# Не забывайте закрывать соединение с базой данных после выполнения операций.
# Для обновления записи используйте SQL-запрос UPDATE.

# Импортируем функцию настройки логирования из файла с конфигурацией
from my_logger_config import setup_logging

# Вызов функции настройки логирования (ОДИН РАЗ) при запуске программы
setup_logging()

# Получения экземпляра логгера
logger = logging.getLogger('my_app')

# 1. Создайте базу данных с именем library.db
DATABASE_NAME = 'library.db'


def create_connection():
    """
    Создает подключение к базе данных SQLite
    :return:
    """
    conn = None
    try:
        conn = sqlite3.connect(DATABASE_NAME)
        logger.info(f'Успешное подключение к базе данных: {DATABASE_NAME}')
    except sqlite3.Error as e:
        logger.error(f'Ошибка при подключении к базе данных "{DATABASE_NAME}": {e}', exc_info=True)
    return conn


def execute_query(conn, query, params=(), is_select=False):
    """
    Выполняет SQL-запрос
    :param conn:
    :param query:
    :param params:
    :return:
    """
    cursor = None
    try:
        cursor = conn.cursor()
        logger.debug(f'Выполнение запроса: {query} с параметрами: {params}.')
        cursor.execute(query, params)
        # Для SELECT запросов commit не нужен
        if not is_select:
            conn.commit()
            logger.info('Запрос успешно выполнен и сохранен.')
        else:
            logger.debug('SELECT запрос выполнен.')
        return cursor
    except sqlite3.Error as e:
        logger.error(f'Ошибка при выполнении запроса: {query}  с параметрами: {params}: {e}', exc_info=True)
        # Откатить транзакцию при ошибке в INSERT/UPDATE/DELETE
        if not is_select:
            conn.rollback()
            logger.warning('Транзакция отменена (rollback) из-за ошибки.')
        return None


# 3. Реализуйте функции для выполнения следующих операций:
# Добавление новой книги:
# Функция должна принимать название книги, автора и год издания и добавлять новую запись в таблицу books.
def add_book(title: str, author: str, year=None ):
    """
    Добавляет новую книгу в таблицу books
    :param title:
    :param author:
    :param year:
    :return:
    """
    conn = create_connection()
    if conn:
        sql_query = '''
        INSERT INTO books (title, author, year)
        VALUES (?, ?, ?)
        '''
        cursor = execute_query(conn, sql_query, (title, author, year))
        if cursor:
            # Получаем ID добавленной записи
            new_book_id =cursor.lastrowid
            logger.info(f'Книга "{title}" (автор : {author}, год издания : {year}) успешно добавлена с ID: {new_book_id}.')
        conn.close()
        logger.debug('Соединение к базе данных закрыто после добавления книги.')
    else:
        logger.error('Не удалось добавить книгу в таблицу books: нет подключения к базе данных.')


# Получение всех книг:
# Функция должна возвращать список всех книг, хранящихся в базе данных.
# Обновление информации о книге:
# Функция должна принимать идентификатор книги и новые данные (название, автора, год издания)
# и обновлять соответствующую запись в таблице.


# 5. Реализуйте функцию для удаления книги по ее идентификатору и добавьте соответствующий тест в основной код.


# 4. Напишите тестовый код, который демонстрирует работу всех функций.
def main():
    """Основная функция программы"""
    # 2. Создайте таблицу books со следующими полями:
    # id (INTEGER, PRIMARY KEY, AUTOINCREMENT)
    # title (TEXT, не может быть пустым)
    # author (TEXT, не может быть пустым)
    # year (INTEGER, может быть пустым)
    # SQL-запрос ля создания таблицы
    create_table_books = '''
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        year INTEGER
    )
    '''
    # Выполнение SQL-запроса
    # cursor.execute(create_table_books)
    # conn.commit()

if __name__ == '__main__':
    main()