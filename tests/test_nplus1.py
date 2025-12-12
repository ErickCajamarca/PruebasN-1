import time
import pytest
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

@pytest.fixture(scope="session")
def app():
    application = create_app()
    with application.app_context():
        seed(num_authors=50, books_per_author=3)
    return application

@pytest.fixture()
def client(app):
    return app.test_client()

def test_nplus1_present_in_naive_route(app, client):
    with app.app_context():
        engine = db.engine
    with QueryCounter(engine) as qc:
        resp = client.get("/authors_naive")
    assert resp.status_code == 200
    assert qc.count >= 51, f"Esperado >=51 consultas; medido {qc.count}"

@pytest.mark.parametrize("route,max_queries", [
    ("/authors_optimized_selectin", 3),
    ("/authors_optimized_joined", 2),
])
def test_nplus1_fixed_in_optimized_routes(app, client, route, max_queries):
    with app.app_context():
        engine = db.engine
    with QueryCounter(engine) as qc:
        resp = client.get(route)
    assert resp.status_code == 200
    assert qc.count <= max_queries, f"{route} ejecutó {qc.count} consultas (> {max_queries})"

def test_simple_performance_budget(app, client):
    t0 = time.perf_counter()
    resp = client.get("/authors_optimized_selectin")
    t1 = time.perf_counter()
    assert resp.status_code == 200
    elapsed_ms = (t1 - t0) * 1000
    assert elapsed_ms < 200, f"Tiempo {elapsed_ms:.2f} ms supera presupuesto (200 ms)"
