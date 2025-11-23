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

    # Инициализируем базу данных(создаем таблицу books).
    # initialize_database вызывает create_connection внутри
    initialize_database(db_path)

    # Создаем соединение для тестов
    conn = create_connection(db_path)
    if conn is None:
        pytest.fail('Не удалось создать подключение к базе данных в памяти для осуществления тестов.')

    # Передаем соединение тесту
    yield conn

    # Закрываем соединение после выполнения теста
    conn.close()


# Тесты для add_book
def test_add_book_successfully(in_memory_db: sqlite3.Connection):
    book_id = add_book(':memory:', 'Test book 1', 'Test author 1', 2023)
    assert book_id is not None
    assert isinstance(book_id, int)

    # Проверяем, что книга действительно добавлена
    cursor = execute_query(in_memory_db, 'SELECT title, author, year FROM books WHERE id = ?', (book_id,))
    assert cursor is not None
    row = cursor.fetchone()
    assert row is not None
    assert dict(row) == {'title': 'Test book 1', 'author': 'Test author 1', 'year': 2023}


def test_add_book_no_title(in_memory_db: sqlite3.Connection):
    # Должен произойти sqlite3.IntegrityError, но функция перехватывает его
    # title TEXT NOT NULL
    book_id = add_book(':memory:', None, 'Test author 2', 2020)
    # add_book должно вернуть None при ошибке
    assert book_id is None


# Тесты для get_all_books
def test_get_all_books_empty(in_memory_db: sqlite3.Connection):
    books = get_all_books(':memory:')
    assert books is not None
    assert len(books) == 0


def test_get_all_books_multiple(in_memory_db: sqlite3.Connection):
    add_book(':memory:', 'Test title X', 'Test author X', 2015)
    add_book(':memory:', 'Test title Y', 'Test author Y', 1987)

    books = get_all_books(':memory:')
    assert books is not None
    assert len(books) == 2
    assert dict(books[0]['title']) == 'Test title X'
    assert dict(books[1]['author']) == 'Test author Y'


# Тесты для delete_book
def test_delete_book_successfully(in_memory_db: sqlite3.Connection):
    # Добавляем книгу, чтобы было что удалять
    # year может быть None
    book_id = add_book(':memory:', 'Test book for delete', 'Test author 2')
    assert book_id is not None

    # Удаляем книгу
    result = delete_book(':memory:', book_id)
    assert result is True

    # Проверяем, что книга удалена
    cursor = execute_query(in_memory_db, 'SELECT COUNT(*) FROM books WHERE id = ?', (book_id,))
    count = cursor.fetchone()[0]
    assert count == 0


def test_delete_non_existent_book(in_memory_db: sqlite3.Connection):
    # Удаляем несуществующую книгу
    result = delete_book(':memory:', 999)
    assert result is False






