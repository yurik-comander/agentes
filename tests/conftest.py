import pytest


class FakeQuery:
    def __init__(self, db, table):
        self.db, self.table, self.filters = db, table, {}

    def insert(self, row):
        self.db.inserted.append((self.table, row))
        return self

    def select(self, *_):
        return self

    def eq(self, campo, valor):
        self.filters[campo] = valor
        return self

    def execute(self):
        if self.db.fail:
            raise RuntimeError("supabase fora do ar")
        rows = [r for r in self.db.rows.get(self.table, []) if all(r.get(k) == v for k, v in self.filters.items())]
        return type("Resp", (), {"data": rows})()


class FakeDB:
    """Banco falso: cada teste cria o seu, sem tocar no Supabase real."""

    def __init__(self, rows=None, fail=False):
        self.rows, self.fail, self.inserted = rows or {}, fail, []

    def table(self, nome):
        return FakeQuery(self, nome)


@pytest.fixture
def fake_db():
    return FakeDB
