import argparse
import time
from sqlalchemy import event
from app import create_app
from db import db
from seed import seed

IGNORED_PREFIXES = ("BEGIN", "COMMIT", "ROLLBACK", "SAVEPOINT", "RELEASE SAVEPOINT", "PRAGMA")

class QueryCounter:
    def __init__(self, engine):
        self.engine = engine
        self.count = 0
        self._enabled = False

    def _after_cursor_execute(self, conn, cursor, statement, params, context, executemany):
        stmt = statement.strip().upper()
        if stmt.startswith(IGNORED_PREFIXES):
            return
        self.count += 1

    def __enter__(self):
        if not self._enabled:
            event.listen(self.engine, "after_cursor_execute", self._after_cursor_execute)
            self._enabled = True
        self.count = 0
        return self

    def __exit__(self, exc_type, exc, tb):
        if self._enabled:
            event.remove(self.engine, "after_cursor_execute", self._after_cursor_execute)
            self._enabled = False

def run_measurements(num_authors, books_per_author, route="selectin"):
    app = create_app()
    with app.app_context():
        seed(num_authors=num_authors, books_per_author=books_per_author)
        engine = db.engine
        client = app.test_client()

        def measure(path):
            with QueryCounter(engine) as qc:
                t0 = time.perf_counter()
                resp = client.get(path)
                t1 = time.perf_counter()
            return qc.count, (t1 - t0) * 1000, resp.status_code

        naive_q, naive_ms, naive_status = measure("/authors_naive")
        opt_path = "/authors_optimized_selectin" if route == "selectin" else "/authors_optimized_joined"
        opt_q, opt_ms, opt_status = measure(opt_path)

        print(f"Registros: {num_authors} autores × {books_per_author} libros")
        print(f"Naive:     {naive_q} consultas, {naive_ms:.2f} ms (HTTP {naive_status})")
        print(f"Optimizado ({route}): {opt_q} consultas, {opt_ms:.2f} ms (HTTP {opt_status})")
        improvement = (1 - (opt_q / max(naive_q, 1))) * 100
        print(f"Mejora en consultas: {improvement:.1f}%")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Aplicar Pruebas N+ (N+1) con medición.")
    parser.add_argument("--authors", type=int, default=50, help="Número de autores (N)")
    parser.add_argument("--books", type=int, default=3, help="Libros por autor")
    parser.add_argument("--route", choices=["selectin", "joined"], default="selectin", help="Estrategia de optimización")
    args = parser.parse_args()
    run_measurements(args.authors, args.books, args.route)
