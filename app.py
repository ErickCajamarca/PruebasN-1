import os
from flask import Flask, jsonify
from db import db
from models import Author
from sqlalchemy import select
from sqlalchemy.orm import selectinload, joinedload

def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///nplus_vyv.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)

    # ⭐⭐⭐ NUEVO: Ruta principal para evitar 404 en /
    @app.get("/")
    def home():
        return jsonify({
            "message": "API N+1 funcionando correctamente",
            "routes": [
                "/health",
                "/authors_naive",
                "/authors_optimized_selectin",
                "/authors_optimized_joined"
            ]
        })
    # ⭐⭐⭐ FIN NUEVO

    @app.get("/authors_naive")
    def authors_naive():
        authors = db.session.execute(select(Author)).scalars().all()
        payload = [
            {"author": a.name, "books": [b.title for b in a.books]}
            for a in authors
        ]
        return jsonify(payload)

    @app.get("/authors_optimized_selectin")
    def authors_optimized_selectin():
        authors = db.session.execute(
            select(Author).options(selectinload(Author.books))
        ).scalars().all()
        payload = [
            {"author": a.name, "books": [b.title for b in a.books]}
            for a in authors
        ]
        return jsonify(payload)

    @app.get("/authors_optimized_joined")
    def authors_optimized_joined():
        authors = db.session.execute(
            select(Author).options(joinedload(Author.books))
        ).scalars().unique().all()
        payload = [
            {"author": a.name, "books": [b.title for b in a.books]}
            for a in authors
        ]
        return jsonify(payload)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    return app

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        db.create_all()
    app.run(debug=True)
