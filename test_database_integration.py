from contextlib import closing
import sqlite3
from datetime import date

import pytest
import database_integration as integration


@pytest.fixture
def db(tmp_path):
    path = tmp_path / 'iş ilanları #1.db'
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute('CREATE TABLE is_ilanlari (id INTEGER PRIMARY KEY, baslik TEXT, gereken_yetenekler TEXT, aktif_mi INTEGER)')
        connection.executemany('INSERT INTO is_ilanlari VALUES (?, ?, ?, ?)', [(3, 'Kasiyer', 'POS', 1), (1, 'Hemşire', 'Hasta bakımı', 1), (2, 'Diş hekimi', 'Endodonti', 0)])
    return path


def test_active_only(db):
    assert [row['id'] for row in integration.load_active_jobs(db)] == [1, 3]


def test_unicode(db):
    assert integration.load_active_jobs(db)[0]['gereken_yetenekler'] == 'Hasta bakımı'


def test_read_only(db):
    before = db.read_bytes()
    integration.load_active_jobs(db)
    assert db.read_bytes() == before


def test_missing(tmp_path):
    path = tmp_path / 'missing.db'
    with pytest.raises(FileNotFoundError):
        integration.load_active_jobs(path)
    assert not path.exists()


def test_invalid_schema(tmp_path):
    path = tmp_path / 'empty.db'
    with closing(sqlite3.connect(path)):
        pass
    with pytest.raises(sqlite3.OperationalError):
        integration.load_active_jobs(path)


def test_empty_active(db):
    with closing(sqlite3.connect(db)) as connection, connection:
        connection.execute('UPDATE is_ilanlari SET aktif_mi=0')
    assert integration.load_active_jobs(db) == []


def test_candidate_forwarding(db, monkeypatch):
    candidate = {'cv_metni': 'POS'}
    options = {'weights': {'zorunlu_beceriler': 100}, 'possible_credit': 0.25, 'reference_date': date(2026, 12, 14)}
    def rank(received, jobs, **kwargs):
        assert received is candidate
        assert [row['id'] for row in jobs] == [1, 3]
        assert kwargs == options
        return ['ranked']
    monkeypatch.setattr(integration, 'rank_jobs', rank)
    assert integration.rank_database_jobs(candidate, db, **options) == ['ranked']


def test_cv_forwarding(db, monkeypatch):
    def rank(name, data, jobs, **kwargs):
        assert (name, data) == ('cv.pdf', b'example')
        assert len(jobs) == 2
        assert kwargs == {'weights': None, 'possible_credit': 0.5, 'reference_date': None}
        return ['ranked']
    monkeypatch.setattr(integration, 'rank_cv', rank)
    assert integration.rank_database_cv('cv.pdf', b'example', db) == ['ranked']
