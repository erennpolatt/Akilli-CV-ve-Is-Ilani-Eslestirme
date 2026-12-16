from contextlib import closing
from pathlib import Path
import sqlite3

from job_ranker import rank_jobs, rank_cv


DEFAULT_DB_PATH = Path(__file__).resolve().parent / 'data' / 'is_ilanlari.db'


def load_active_jobs(db_path=DEFAULT_DB_PATH):
    path = Path(db_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f'İş ilanı veritabanı bulunamadı: {path}')
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        return [dict(row) for row in connection.execute('SELECT * FROM is_ilanlari WHERE aktif_mi = 1 ORDER BY id ASC')]


def rank_database_jobs(candidate, db_path=DEFAULT_DB_PATH, *, weights=None, possible_credit=0.5, reference_date=None):
    return rank_jobs(candidate, load_active_jobs(db_path), weights=weights, possible_credit=possible_credit, reference_date=reference_date)


def rank_database_cv(file_name, file_data, db_path=DEFAULT_DB_PATH, *, weights=None, possible_credit=0.5, reference_date=None):
    return rank_cv(file_name, file_data, load_active_jobs(db_path), weights=weights, possible_credit=possible_credit, reference_date=reference_date)
