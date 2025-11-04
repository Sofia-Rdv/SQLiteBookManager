import sqlite3
import logging
import sys
from typing import Any

# Импортируем функцию настройки логирования из файла с конфигурацией
from my_logger_config import setup_logging

# Вызов функции настройки логирования (ОДИН РАЗ) при запуске программы
setup_logging()

# Получения экземпляра логгера
logger = logging.getLogger('my_app')

# 1. Создайте базу данных с именем library.db
DATABASE_NAME = 'library.db'

# Псевдоним типа для параметров запроса
QueryParams = tuple[Any, ...]


def create_connection() -> sqlite3.Connection | None:
    """
    Создает и возвращает подключение к базе данных SQLite.
    :return: sqlite3.Connection | None: Объект подключения к базе данных, если подключение успешно, иначе None.
    """
    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(DATABASE_NAME)
        logger.info(f'Успешное подключение к базе данных: {DATABASE_NAME}')
    except sqlite3.Error as e:
        logger.error(f'Ошибка при подключении к базе данных "{DATABASE_NAME}": {e}', exc_info=True)
    return conn


def execute_query(
        conn: sqlite3.Connection, query: str,
        params: QueryParams = (),
        is_select: bool = False) -> sqlite3.Cursor | None:
    """
    Выполняет SQL-запрос
    :param conn: sqlite3.Connection: Объект подключения к базе данных SQLite.
    :param query: str: Строка SQL-запроса.
    :param params: QueryParams: Кортеж параметров для безопасной подстановке в запрос.
    :param is_select: bool: Флаг указывающий является ли запрос SELECT-запросом.
                            Если True, commit не будет выполнен, а rollback не будет применен при ошибке.
                            По умолчанию False.
    :return: sqlite3.Cursor | None: Объект курсора после выполнения запроса, если запрос успешен.
                                    Возвращает None в случае ошибки выполнения запроса или отсутствия соединения.
    """
    cursor: sqlite3.Cursor | None = None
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
            try:
                conn.rollback()
                logger.warning('Транзакция отменена (rollback) из-за ошибки.')
            except sqlite3.Error as rollback_error:
                logger.error(f'Ошибка при выполнении rollback: {rollback_error}', exc_info=True)
        return None


# 3. Реализуйте функции для выполнения следующих операций:
# Добавление новой книги:
# Функция должна принимать название книги, автора и год издания и добавлять новую запись в таблицу books.
def add_book(title: str, author: str, year: int | None = None) -> int | None:
    """
    Добавляет новую книгу в таблицу books.
    :param title: str: Название книги.
    :param author: str: Автор книги.
    :param year: int | None: Год издания книги (опционально).
    :return: int | None: ID только что добавленной книги, если успешно, иначе None.
    """
    conn = create_connection()
    if not conn:
        logger.error('Не удалось добавить книгу: нет подключения к базе данных.')
        return None

    sql_query = '''
    INSERT INTO books (title, author, year)
    VALUES (?, ?, ?)
    '''

    with conn:
        cursor = execute_query(conn, sql_query, (title, author, year))
        new_book_id: int | None = None
        if cursor:
            # Получаем ID добавленной записи
            new_book_id = cursor.lastrowid
            logger.info(f'Книга "{title}" (автор : {author}, год издания : {year}) успешно добавлена с ID: {new_book_id}.')
        else:
            logger.error(f'Не удалось выполнить запрос на добавление книги "{title}" (автор : {author}).')

    logger.debug(f'Соединение к базе данных закрыто после добавления книги "{title}".')
    return new_book_id


# Получение всех книг:
# Функция должна возвращать список всех книг, хранящихся в базе данных.
def get_all_books() -> None | list[tuple[int, str, str, int]]:
    """
    Возвращает список всех книг из таблицы books.
    :return: list[tuple[int, str, str, int]] | None: Список всех книг из таблицы, или None.
    """
    conn = create_connection()
    if not conn:
        logger.error('Не удалось получить книги: нет подключения к базе данных.')
        return None

    with conn:
        books: list[tuple[int, str, str, int]] | None = None
        cursor = execute_query(conn, "SELECT id, title, author, year FROM books", is_select=True)
        if cursor:
            books = cursor.fetchall()
            num_books = len(books)
            if num_books == 0:
                logger.info(f'На данный момент в таблице 0 книг.')
            else:
                logger.info(f'Получено {num_books} книг из базы данных.')
        else:
            logger.warning('Не удалось выполнить запрос на получение всех книг.')

    logger.debug('Соединение с базой данных закрыто после получения всех книг.')
    return books


# Обновление информации о книге:
# Функция должна принимать идентификатор книги и новые данные (название, автора, год издания)
# и обновлять соответствующую запись в таблице.
def update_book(book_id: int, title: str | None = None, author: str | None = None, year: int | None = None) -> bool:
    """
    Обновляет информацию о книге по ее ID.
    :param book_id: int: Идентификатор книги.
    :param title: str | None: Новое название книги (опционально).
    :param author: str | None: Новый автор книги (опционально).
    :param year: int | None: Новый год издания книги (опционально).
    :return: bool: True - если книга успешно обновлена, False - если произошла ошибка или книга не найдена.
    """
    conn = create_connection()
    if not conn:
        logger.error('Не удалось обновить информацию о книге: нет подключения к базе данных.')
        return False

    updates: list[str] = []
    params: list[str | int] = []

    if title is not None:
        updates.append('title = ?')
        params.append(title)
    if author is not None:
        updates.append('author = ?')
        params.append(author)
    if year is not None:
        updates.append('year = ?')
        params.append(year)

    if not updates:
        logger.warning(f'Попытка обновления книги с ID {book_id} не удалась. Не переданы новые данные.')
        # Закрываем соединение с БД вручную, так как не находится в блоке with
        conn.close()
        logger.debug('Соединение с базой данных закрыто после попытки обновления информации о книге без данных.')

    sql_query: str = f"UPDATE books SET {', '.join(updates)} WHERE id = ?"
    params.append(book_id)

    with conn:
        cursor = execute_query(conn, sql_query, tuple(params))
        updated_successfully: bool = False
        if cursor:
            # Проверяем, сколько строк было затронуто обновлением
            if cursor.rowcount > 0:
                logger.info(f'Информация о книге с ID {book_id} успешно обновлена.')
                updated_successfully = True
            else:
                logger.warning(f'Попытка обновления книги с ID {book_id} не удалась. Книга не найдена.')
        else:
            logger.error(f'Не удалось выполнить запрос на обновление информации о книге с ID {book_id}.')

    logger.debug('Соединение с базой данных закрыто после обновления информации о книге.')
    return updated_successfully


# 5. Реализуйте функцию для удаления книги по ее идентификатору и добавьте соответствующий тест в основной код.
def delete_book(book_id: int) -> bool:
    """
    Удаляет книгу из таблицы book по ID.
    :param book_id: int: Идентификатор книги.
    :return: bool: True - если книга успешно удалена, False - если произошла ошибка или книга не найдена.
    """
    conn = create_connection()
    if not conn:
        logger.error('Не удалось удалить книгу: нет подключения к базе данных.')
        return False

    sql_query: str = "DELETE FROM books WHERE id = ?"

    with conn:
        cursor = execute_query(conn, sql_query, (book_id, ))
        deleted_successfully: bool = False
        if cursor:
            # Проверяем, была ли удалена книга
            if cursor.rowcount > 0:
                logger.info(f'Книга с ID {book_id} успешно удалена.')
                deleted_successfully = True
            else:
                # Если книга не найдена, это не ошибка выполнения запроса,
                # но сама попытка не удалась, поэтому deleted_successfully остается False
                logger.warning(f'Попытка удаления книги с ID {book_id} не удалась. Книга не найдена.')
        else:
            logger.error(f'Не удалось выполнить запрос на удаление книги с ID {book_id}.')

    logger.debug('Соединение с базой данных закрыто после удаления книги.')
    return deleted_successfully


# 4. Напишите тестовый код, который демонстрирует работу всех функций.
def main():
    """Основная функция программы"""
    conn = create_connection()

    # 2. Создайте таблицу books
    # SQL-запрос для создания таблицы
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