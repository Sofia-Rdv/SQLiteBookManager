import pytest
import sqlite3
import os
from unittest.mock import patch, MagicMock

# импортируем все функции из основного файла с программой (sqlite_task)
from sqlite_task import create_connection, initialize_database, execute_query, add_book, get_all_books, update_book, delete_book


# Фикстура для создания базы данных в памяти для каждого теста
@pytest.fixture
def in_memory_db():
    # Используем базу данных в памяти
    db_path = ':memory:'

    # Создаем одно соединение с базой данных в памяти. Это соединение будет использоваться во всех тестах
    conn = create_connection(db_path)
    if conn is None:
        pytest.fail('Не удалось создать подключение к базе данных в памяти для осуществления тестов.')

    # Инициализируем базу данных(создаем таблицу books) с уже существующим соединением.
    # initialize_database не закроет соединение, так как оно было ей передано
    if not initialize_database(db_path, conn=conn):
        pytest.fail('Не удалось инициализировать базу данных в памяти.')

    # Передаем соединение тесту
    yield conn

    # Закрываем соединение после выполнения теста
    conn.close()


# Тесты для add_book
@pytest.mark.parametrize(
    'title, author, year',
    [
        ('Book Alpha', 'Author A', 2000),
        ('Book Beta', 'Author B', None)
    ]
)
def test_add_book_parametrized_successfully(
        in_memory_db: sqlite3.Connection,
        title: str,
        author: str,
        year: int | None):
    """
    Тестирует успешное добавление книги с валидными значениями, включая None для года издания.
    :param in_memory_db: sqlite3.Connection: Объект подключения к базе данных, если подключение успешно.
    :param title: str: Название книги.
    :param author: str: Автор книги.
    :param year: int | None: Год издания книги.
    """
    book_id = add_book(':memory:', title, author, year, conn=in_memory_db)
    assert book_id is not None
    assert isinstance(book_id, int)

    # Проверяем, что книга действительно добавлена
    cursor = execute_query(in_memory_db, 'SELECT title, author, year FROM books WHERE id = ?', (book_id,))
    assert cursor is not None
    row = [dict(row) for row in cursor]
    assert len(row) == 1
    assert row[0] == {'title': title, 'author': author, 'year': year}


@pytest.mark.parametrize(
    'title, author, year',
    [
        (None, 'Author X', 2020),
        ('Book Y', None, 2000)
    ]
)
def test_add_book_parametrizes_failure_cases(
        in_memory_db: sqlite3.Connection,
        title: str | None,
        author: str | None,
        year: int | None):
    """
    Тестирует неудачное добавление книги с неверными параметрами (title/author - NOT NULL).
    :param in_memory_db: sqlite3.Connection: Объект подключения к базе данных, если подключение успешно
    :param title: str | None: Название книги.
    :param author: str | None: Автор книги.
    :param year: int | None: Год издания книги.
    """
    book_id = add_book(':memory:', title, author, year, conn=in_memory_db)
    # add_book должно вернуть None при ошибке
    assert book_id is None


# Тесты для get_all_books
def test_get_all_books_empty(in_memory_db: sqlite3.Connection):
    books = get_all_books(':memory:', conn=in_memory_db)
    assert books is not None
    assert len(books) == 0


def test_get_all_books_multiple(in_memory_db: sqlite3.Connection):
    add_book(':memory:', 'Test title X', 'Test author X', 2015, conn=in_memory_db)
    add_book(':memory:', 'Test title Y', 'Test author Y', 1987, conn=in_memory_db)

    books = get_all_books(':memory:', conn=in_memory_db)
    assert books is not None
    assert len(books) == 2
    assert books[0]['title'] == 'Test title X'
    assert books[1]['author'] == 'Test author Y'


# Тесты для delete_book
def test_delete_book_successfully(in_memory_db: sqlite3.Connection):
    # Добавляем книгу, чтобы было что удалять
    # year может быть None
    book_id = add_book(':memory:', 'Test book for delete', 'Test author 2', conn=in_memory_db)
    assert book_id is not None

    # Удаляем книгу
    result = delete_book(':memory:', book_id, conn=in_memory_db)
    assert result is True

    # Проверяем, что книга удалена
    cursor = execute_query(in_memory_db, 'SELECT COUNT(*) FROM books WHERE id = ?', (book_id,))
    count = list(map(tuple, cursor))[0][0]
    assert count == 0


def test_delete_non_existent_book(in_memory_db: sqlite3.Connection):
    # Удаляем несуществующую книгу
    result = delete_book(':memory:', 999, conn=in_memory_db)
    assert result is False


# Имитируем ошибку соединения
@patch('sqlite_task.create_connection', return_value=None)
def test_delete_book_no_connection(mock_create_connection):
    result = delete_book(':memory:', 1)
    assert result is False
    mock_create_connection.assert_called_once_with(':memory:')


# Тесты для update_book
@pytest.mark.parametrize(
    'new_title, new_author, new_year',
    [
        ('New title', 'New author', 2024),
        (None, 'Author X', 2020),
        ('Title N', None, 1989),
        ('Title Y', 'Author Y', None),
        (None, None, 2015),
        (None, None, None)
    ]
)
def test_update_parametrized_successfully(
        in_memory_db: sqlite3.Connection,
        new_title: str | None,
        new_author: str | None,
        new_year: int | None):
    """
    Тестирует успешное обновление информации о книге.
    :param in_memory_db: sqlite3.Connection: Объект подключения к базе данных, если подключение успешно
    :param new_title: str | None: Новое название книги (или None, если не меняем).
    :param new_author: str | None: Новый автор книги (или None, если не меняем).
    :param new_year: int | None: Новый год издания книги (или None, если не меняем).
    """
    initial_title = 'Old title'
    initial_author = 'Old author'
    initial_year = 2000

    book_id = add_book(':memory:', initial_title, initial_author, initial_year, conn=in_memory_db)
    assert book_id is not None

    updated = update_book(':memory:', book_id, new_title, new_author, new_year, conn=in_memory_db)

    books = get_all_books(':memory:', conn=in_memory_db)
    assert len(books) == 1
    # Определяем ожидаемые значения после обновления
    expected_title = new_title if new_title is not None else initial_title
    expected_author = new_author if new_author is not None else initial_author
    expected_year = new_year if new_year is not None else initial_year

    # Проверяем, что обновились или остались прежними указанные поля
    assert books[0]['title'] == expected_title
    assert books[0]['author'] == expected_author
    assert books[0]['year'] == expected_year

    # Убедимся, что ID книги не изменился
    assert books[0]['id'] == book_id


def test_update_book_only_title(in_memory_db: sqlite3.Connection):
    book_id = add_book(':memory:', 'Old title', 'Author', 2000, conn=in_memory_db)
    assert book_id is not None

    # Обновляем только одно поле (title)
    updated = update_book(':memory:', book_id, 'New title', None, None, conn=in_memory_db)
    assert updated is True
    books = get_all_books(':memory:', conn=in_memory_db)
    assert len(books) == 1
    # Проверяем, что обновилось только название книги (title)
    assert books[0]['title'] == 'New title'
    assert books[0]['author'] == 'Author'
    assert books[0]['year'] == 2000


def test_update_non_existent_book(in_memory_db: sqlite3.Connection):
    # Обновляем не существующую книгу
    updated = update_book(':memory:', 999, 'Any title', 'Any author', 2020, conn=in_memory_db)
    assert updated is False


def test_update_book_no_params(in_memory_db: sqlite3.Connection):
    book_id = add_book(':memory:', 'Title', 'Author', 2000, conn=in_memory_db)
    assert book_id is not None

    # Обновляем книгу без параметров(все поля None)
    updated = update_book(':memory:', book_id, None, None, None, conn=in_memory_db)
    assert updated is False
    # Проверяем, что книга осталась прежней
    books = get_all_books(':memory:', conn=in_memory_db)
    assert len(books) == 1
    assert books[0]['title'] == 'Title'
    assert books[0]['author'] == 'Author'
    assert books[0]['year'] == 2000


# Имитируем ошибку соединения
@patch('sqlite_task.create_connection', return_value=None)
def test_update_book_no_connection(mock_create_connection):
    result = update_book(':memory:', 1, 'Title', 'Author', 2000)
    assert result is False
    mock_create_connection.assert_called_once_with(':memory:')