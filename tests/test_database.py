"""Veritabanı şeması, CRUD/filtreleme fonksiyonları ve seed scripti için pytest testleri."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

PROJE_KOK_DIZINI = Path(__file__).resolve().parent.parent
if str(PROJE_KOK_DIZINI) not in sys.path:
    sys.path.insert(0, str(PROJE_KOK_DIZINI))

from database.db_manager import (
    filtre_seceneklerini_getir,
    id_ile_ilan_getir,
    ilan_ekle,
    ilanlari_filtrele,
    tum_ilanlari_getir,
    tum_ilanlari_liste_getir,
    veritabanini_olustur,
    yetenekleri_listele,
)
from database.seed_data import ORNEK_IS_ILANLARI, ornek_ilanlari_yukle


@pytest.fixture
def gecici_db(tmp_path: Path) -> Path:
    """Her test için izole bir geçici SQLite veritabanı oluşturur."""
    db_yolu = tmp_path / "test_is_ilanlari.db"
    veritabanini_olustur(db_yolu)
    return db_yolu


def test_veritabani_ve_tablo_olusturma(gecici_db: Path) -> None:
    """`veritabanini_olustur` dosyayı ve beklenen sütunlarla `is_ilanlari` tablosunu kurmalıdır."""
    assert gecici_db.exists()

    with sqlite3.connect(gecici_db) as baglanti:
        sutunlar = [
            satir[1]
            for satir in baglanti.execute("PRAGMA table_info(is_ilanlari)").fetchall()
        ]

    beklenen_sutunlar = [
        "id",
        "baslik",
        "sirket",
        "departman",
        "lokasyon",
        "calisma_sekli",
        "deneyim_seviyesi",
        "min_deneyim_yil",
        "egitim_seviyesi",
        "gereken_yetenekler",
        "tercih_edilen_yetenekler",
        "aciklama",
        "maas_araligi",
        "aktif_mi",
        "olusturulma_tarihi",
    ]
    assert sutunlar == beklenen_sutunlar


def test_ilan_ekle_ve_id_ile_getir(gecici_db: Path) -> None:
    """Yeni ilan eklendiğinde geçerli ID dönmeli ve ID ile eksiksiz okunabilmelidir."""
    yeni_id = ilan_ekle(
        baslik="Junior Python Geliştirici",
        sirket="Test Yazılım A.Ş.",
        departman="Yazılım",
        lokasyon="İstanbul",
        calisma_sekli="Uzaktan",
        deneyim_seviyesi="Junior",
        min_deneyim_yil=1,
        egitim_seviyesi="Lisans",
        gereken_yetenekler=["Python", "SQL", "Git"],
        tercih_edilen_yetenekler="Pandas, Streamlit",
        aciklama="Python ve SQL ile backend servisleri geliştirme.",
        maas_araligi="45.000 - 55.000 TL",
        db_yolu=gecici_db,
    )

    assert isinstance(yeni_id, int)
    assert yeni_id >= 1

    kayit = id_ile_ilan_getir(yeni_id, db_yolu=gecici_db)
    assert kayit is not None
    assert kayit["baslik"] == "Junior Python Geliştirici"
    assert kayit["sirket"] == "Test Yazılım A.Ş."
    assert kayit["gereken_yetenekler"] == "Python, SQL, Git"
    assert kayit["tercih_edilen_yetenekler"] == "Pandas, Streamlit"
    assert kayit["aktif_mi"] == 1
    assert id_ile_ilan_getir(9999, db_yolu=gecici_db) is None


def test_ilan_ekle_gecersiz_degerlerde_hata_verir(gecici_db: Path) -> None:
    """Negatif deneyim yılı veya boş zorunlu alanlarda ValueError fırlatılmalıdır."""
    with pytest.raises(ValueError):
        ilan_ekle(
            baslik="Hatalı İlan",
            sirket="Test A.Ş.",
            departman="Yazılım",
            lokasyon="Ankara",
            calisma_sekli="Hibrit",
            deneyim_seviyesi="Junior",
            min_deneyim_yil=-1,
            gereken_yetenekler="Python",
            aciklama="Geçersiz deneyim testi.",
            db_yolu=gecici_db,
        )

    with pytest.raises(ValueError):
        ilan_ekle(
            baslik="",
            sirket="Test A.Ş.",
            departman="Yazılım",
            lokasyon="Ankara",
            calisma_sekli="Hibrit",
            deneyim_seviyesi="Junior",
            gereken_yetenekler="Python",
            aciklama="Boş başlık testi.",
            db_yolu=gecici_db,
        )


def test_tum_ilanlari_getir_ve_aktif_filtresi(gecici_db: Path) -> None:
    """DataFrame ve sözlük listesi fonksiyonları aktif/pasif filtresini doğru uygulamalıdır."""
    ilan_ekle(
        baslik="Aktif İlan",
        sirket="Firma 1",
        departman="Veri Bilimi",
        lokasyon="İstanbul",
        calisma_sekli="Hibrit",
        deneyim_seviyesi="Junior",
        gereken_yetenekler="Python, Pandas, SQL",
        aciklama="Aktif test ilanı.",
        aktif_mi=1,
        db_yolu=gecici_db,
    )
    ilan_ekle(
        baslik="Pasif İlan",
        sirket="Firma 2",
        departman="Yazılım",
        lokasyon="İzmir",
        calisma_sekli="Uzaktan",
        deneyim_seviyesi="Senior",
        gereken_yetenekler="Python, Git",
        aciklama="Pasif test ilanı.",
        aktif_mi=0,
        db_yolu=gecici_db,
    )

    aktif_df = tum_ilanlari_getir(sadece_aktif=True, db_yolu=gecici_db)
    tum_df = tum_ilanlari_getir(sadece_aktif=False, db_yolu=gecici_db)
    aktif_liste = tum_ilanlari_liste_getir(sadece_aktif=True, db_yolu=gecici_db)

    assert isinstance(aktif_df, pd.DataFrame)
    assert len(aktif_df) == 1
    assert aktif_df.iloc[0]["baslik"] == "Aktif İlan"
    assert len(tum_df) == 2
    assert len(aktif_liste) == 1
    assert aktif_liste[0]["sirket"] == "Firma 1"


def test_seed_data_idempotent_ve_20_ilan_yukler(gecici_db: Path) -> None:
    """`ornek_ilanlari_yukle` ilk çalışmada 20 ilan eklemeli, ikinci çalışmada çift kayıt üretmemelidir."""
    assert len(ORNEK_IS_ILANLARI) == 20

    ilk_sonuc = ornek_ilanlari_yukle(db_yolu=gecici_db)
    assert ilk_sonuc == {"eklenen": 20, "atlanan": 0, "toplam": 20}

    ikinci_sonuc = ornek_ilanlari_yukle(db_yolu=gecici_db)
    assert ikinci_sonuc == {"eklenen": 0, "atlanan": 20, "toplam": 20}

    df = tum_ilanlari_getir(db_yolu=gecici_db)
    assert len(df) == 20


def test_ilanlari_filtrele_coklu_kriter_ve_turkce_harf_duyarsizligi(gecici_db: Path) -> None:
    """Filtreleme şehir, çalışma şekli, departman, yetenek ve Türkçe harf duyarlılığında doğru çalışmalıdır."""
    ornek_ilanlari_yukle(db_yolu=gecici_db)

    # Türkçe küçük harf testi: 'istanbul' -> 'İstanbul'
    istanbul_df = ilanlari_filtrele(lokasyon="istanbul", db_yolu=gecici_db)
    assert len(istanbul_df) > 0
    assert (istanbul_df["lokasyon"] == "İstanbul").all()

    # Departman Türkçe harf testi: 'iş analizi' -> 'İş Analizi'
    is_analizi_df = ilanlari_filtrele(departman="iş analizi", db_yolu=gecici_db)
    assert len(is_analizi_df) == 3

    # Çoklu filtre: Uzaktan + Pandas yeteneği
    uzaktan_pandas_df = ilanlari_filtrele(
        calisma_sekli="Uzaktan",
        yetenek="pandas",
        db_yolu=gecici_db,
    )
    assert len(uzaktan_pandas_df) > 0
    assert (uzaktan_pandas_df["calisma_sekli"] == "Uzaktan").all()
    for _, satir in uzaktan_pandas_df.iterrows():
        tum_yetenekler = f"{satir['gereken_yetenekler']} {satir['tercih_edilen_yetenekler'] or ''}".lower()
        assert "pandas" in tum_yetenekler

    # Deneyim yılı filtresi: stajyerler (0 yıl)
    stajyer_df = ilanlari_filtrele(maks_deneyim_yil=0, db_yolu=gecici_db)
    assert len(stajyer_df) == 3
    assert (stajyer_df["deneyim_seviyesi"] == "Stajyer").all()

    # Eşleşmeyen kriterde boş ama sütunları koruyan DataFrame dönmeli
    bos_df = ilanlari_filtrele(lokasyon="Mars", db_yolu=gecici_db)
    assert bos_df.empty
    assert "baslik" in bos_df.columns


def test_filtre_secenekleri_ve_yetenekleri_listele(gecici_db: Path) -> None:
    """Streamlit yardımcı fonksiyonları temiz listeler döndürmelidir."""
    ornek_ilanlari_yukle(db_yolu=gecici_db)
    secenekler = filtre_seceneklerini_getir(db_yolu=gecici_db)

    assert "İstanbul" in secenekler["lokasyonlar"]
    assert "Ankara" in secenekler["lokasyonlar"]
    assert set(secenekler["calisma_sekilleri"]) == {"Hibrit", "Ofisten", "Uzaktan"}
    assert set(secenekler["deneyim_seviyeleri"]) == {"Junior", "Mid-Level", "Senior", "Stajyer"}
    assert len(secenekler["departmanlar"]) == 6

    assert yetenekleri_listele("Python, SQL,  Pandas , Git") == ["Python", "SQL", "Pandas", "Git"]
    assert yetenekleri_listele(None) == []
    assert yetenekleri_listele("") == []
