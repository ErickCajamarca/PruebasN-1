import random
from app import create_app
from db import db
from models import Author, Book

def seed(num_authors=50, books_per_author=3, shuffle=False):
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()

        authors = [Author(name=f"Autor {i+1}") for i in range(num_authors)]
        db.session.add_all(authors)
        db.session.flush()  # Obtener IDs

        books = []
        for a in authors:
            titles = [f"Libro {j+1} de {a.name}" for j in range(books_per_author)]
            if shuffle:
                random.shuffle(titles)
            for title in titles:
                books.append(Book(title=title, author_id=a.id))
        db.session.add_all(books)
        db.session.commit()
        print(f"Seeded {num_authors} autores, {num_authors*books_per_author} libros.")

if __name__ == "__main__":
    seed()
