"""Veritabanı şeması, doğrulamalar, seed verisi ve eşleştirme entegrasyonu testleri."""

from __future__ import annotations

from datetime import date
import importlib
import sqlite3
import sys
import types
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

PROJE_KOK_DIZINI = Path(__file__).resolve().parent.parent
if str(PROJE_KOK_DIZINI) not in sys.path:
    sys.path.insert(0, str(PROJE_KOK_DIZINI))

import database_integration
from database import (
    dilleri_listele,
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
from job_analyzer import analyze_job
from occupation_matcher import occupation_match
from qualification_matcher import match_qualifications

REFERANS_TARIH = date(2026, 12, 17)

BEKLENEN_SUTUNLAR = [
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
    "kabul_edilen_egitim_bolumleri",
    "kabul_edilen_pozisyonlar",
    "min_ilgili_deneyim_ay",
    "gereken_diller",
    "gereken_sertifikalar",
    "kritik_kriterler",
]


def _credential_matcher_yukle(monkeypatch: pytest.MonkeyPatch) -> Any:
    """Python <3.11 ortamlarında regex uyumsuzluğunu aşarak gerçek `credential_matcher` modülünü yükler."""
    if sys.version_info < (3, 11) and "language_analyzer" not in sys.modules:
        sahte_dil_modulu = types.SimpleNamespace(
            LOOKUP={
                "ingilizce": "İngilizce",
                "english": "İngilizce",
                "almanca": "Almanca",
                "german": "Almanca",
                "fransizca": "Fransızca",
                "french": "Fransızca",
            }
        )
        monkeypatch.setitem(sys.modules, "language_analyzer", sahte_dil_modulu)
    return importlib.import_module("credential_matcher")


@pytest.fixture
def gecici_db(tmp_path: Path) -> Path:
    """Her test için izole bir geçici SQLite veritabanı oluşturur."""
    db_yolu = tmp_path / "test_is_ilanlari.db"
    veritabanini_olustur(db_yolu)
    return db_yolu


def test_veritabani_ve_21_sutunlu_tablo_olusturma(gecici_db: Path) -> None:
    """`veritabanini_olustur` dosyayı ve beklenen 21 sütunla `is_ilanlari` tablosunu kurmalıdır."""
    assert gecici_db.exists()

    with sqlite3.connect(gecici_db) as baglanti:
        sutunlar = [
            satir[1]
            for satir in baglanti.execute("PRAGMA table_info(is_ilanlari)").fetchall()
        ]

    assert sutunlar == BEKLENEN_SUTUNLAR


def test_eski_15_sutunlu_sema_otomatik_yukseltilir(tmp_path: Path) -> None:
    """Eski 15 sütunlu veritabanı açıldığında veri kaybı olmadan 21 sütuna yükseltilmelidir."""
    eski_db = tmp_path / "eski_sema.db"
    with sqlite3.connect(eski_db) as baglanti:
        baglanti.execute(
            """
            CREATE TABLE is_ilanlari (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                baslik TEXT NOT NULL,
                sirket TEXT NOT NULL,
                departman TEXT NOT NULL,
                lokasyon TEXT NOT NULL,
                calisma_sekli TEXT NOT NULL,
                deneyim_seviyesi TEXT NOT NULL,
                min_deneyim_yil INTEGER NOT NULL DEFAULT 0,
                egitim_seviyesi TEXT,
                gereken_yetenekler TEXT NOT NULL,
                tercih_edilen_yetenekler TEXT,
                aciklama TEXT NOT NULL,
                maas_araligi TEXT,
                aktif_mi INTEGER NOT NULL DEFAULT 1,
                olusturulma_tarihi TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        baglanti.execute(
            """
            INSERT INTO is_ilanlari (
                baslik, sirket, departman, lokasyon, calisma_sekli,
                deneyim_seviyesi, min_deneyim_yil, egitim_seviyesi,
                gereken_yetenekler, aciklama
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Eski İlan",
                "Eski Şirket",
                "Yazılım",
                "İstanbul",
                "Uzaktan",
                "Junior",
                1,
                "Lisans",
                "Python, SQL",
                "Eski şema kaydı.",
            ),
        )
        baglanti.commit()

    veritabanini_olustur(eski_db)

    with sqlite3.connect(eski_db) as baglanti:
        sutunlar = [
            satir[1]
            for satir in baglanti.execute("PRAGMA table_info(is_ilanlari)").fetchall()
        ]

    assert sutunlar == BEKLENEN_SUTUNLAR
    kayit = id_ile_ilan_getir(1, db_yolu=eski_db)
    assert kayit is not None
    assert kayit["baslik"] == "Eski İlan"
    assert kayit["min_ilgili_deneyim_ay"] == 0
    assert kayit["gereken_diller"] is None


def test_ilan_ekle_geriye_donuk_ve_yeni_kriterlerle(gecici_db: Path) -> None:
    """`ilan_ekle` hem eski çağrı biçimini hem de yeni 6 eşleştirme kriterini desteklemelidir."""
    eski_cagri_id = ilan_ekle(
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
    eski_kayit = id_ile_ilan_getir(eski_cagri_id, db_yolu=gecici_db)
    assert eski_kayit is not None
    assert eski_kayit["gereken_yetenekler"] == "Python, SQL, Git"
    assert eski_kayit["min_ilgili_deneyim_ay"] == 0
    assert eski_kayit["gereken_diller"] is None

    zengin_id = ilan_ekle(
        baslik="Klinik Hemşiresi",
        sirket="Test Hastanesi",
        departman="Sağlık",
        lokasyon="Ankara",
        calisma_sekli="Ofisten",
        deneyim_seviyesi="Junior",
        min_deneyim_yil=1,
        egitim_seviyesi="Lisans",
        kabul_edilen_egitim_bolumleri=["Hemşirelik"],
        kabul_edilen_pozisyonlar=["Hemşire", "Klinik Hemşiresi"],
        min_ilgili_deneyim_ay=12,
        gereken_yetenekler="Hasta bakımı, Enfeksiyon kontrolü",
        gereken_diller=[{"dil": "İngilizce", "seviye": "b1"}],
        gereken_sertifikalar=["İlk Yardım Sertifikası"],
        kritik_kriterler=["zorunlu_beceriler", "egitim_uyumu", "sertifika_uyumu"],
        aciklama="Klinik bakım süreçleri.",
        db_yolu=gecici_db,
    )
    zengin_kayit = id_ile_ilan_getir(zengin_id, db_yolu=gecici_db)
    assert zengin_kayit is not None
    assert zengin_kayit["kabul_edilen_egitim_bolumleri"] == "Hemşirelik"
    assert zengin_kayit["kabul_edilen_pozisyonlar"] == "Hemşire, Klinik Hemşiresi"
    assert zengin_kayit["min_ilgili_deneyim_ay"] == 12
    assert dilleri_listele(zengin_kayit["gereken_diller"]) == [
        {"dil": "İngilizce", "seviye": "B1"}
    ]
    assert zengin_kayit["gereken_sertifikalar"] == "İlk Yardım Sertifikası"
    assert (
        zengin_kayit["kritik_kriterler"]
        == "zorunlu_beceriler, egitim_uyumu, sertifika_uyumu"
    )
    assert id_ile_ilan_getir(9999, db_yolu=gecici_db) is None


@pytest.mark.parametrize(
    "ek_alanlar",
    [
        {"min_deneyim_yil": -1},
        {"min_deneyim_yil": True},
        {"baslik": ""},
        {"gereken_yetenekler": []},
        {"aktif_mi": 2},
        {"aktif_mi": True},
        {"egitim_seviyesi": "Fark Etmez"},
        {"min_ilgili_deneyim_ay": 12, "kabul_edilen_pozisyonlar": None},
        {"gereken_diller": "İngilizce B2"},
        {"gereken_diller": [{"dil": "İngilizce", "seviye": "D1"}]},
        {"gereken_diller": [{"dil": "", "seviye": "B2"}]},
        {"kritik_kriterler": ["ehliyet"]},
    ],
)
def test_ilan_ekle_gecersiz_degerlerde_hata_verir(
    gecici_db: Path,
    ek_alanlar: dict[str, Any],
) -> None:
    """Geçersiz alan değerlerinde `ilan_ekle` erken aşamada ValueError fırlatmalıdır."""
    temel_veri: dict[str, Any] = {
        "baslik": "Test İlanı",
        "sirket": "Test A.Ş.",
        "departman": "Yazılım",
        "lokasyon": "Ankara",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Junior",
        "gereken_yetenekler": "Python, SQL",
        "aciklama": "Doğrulama testi.",
        "db_yolu": gecici_db,
    }
    temel_veri.update(ek_alanlar)

    with pytest.raises(ValueError):
        ilan_ekle(**temel_veri)


def test_tum_ilanlari_getir_ve_aktif_filtresi(gecici_db: Path) -> None:
    """DataFrame ve sözlük listesi fonksiyonları boş DB ve aktif/pasif filtresinde doğru çalışmalıdır."""
    assert tum_ilanlari_getir(db_yolu=gecici_db).empty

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


def test_seed_data_idempotent_ve_35_cok_sektorlu_ilan_yukler(gecici_db: Path) -> None:
    """`ornek_ilanlari_yukle` 11 departmandan 35 ilanı yüklemeli ve tekrar çalışmada çift eklememelidir."""
    assert len(ORNEK_IS_ILANLARI) == 35

    ilk_sonuc = ornek_ilanlari_yukle(db_yolu=gecici_db)
    assert ilk_sonuc == {"eklenen": 35, "atlanan": 0, "toplam": 35}

    ikinci_sonuc = ornek_ilanlari_yukle(db_yolu=gecici_db)
    assert ikinci_sonuc == {"eklenen": 0, "atlanan": 35, "toplam": 35}

    df = tum_ilanlari_getir(db_yolu=gecici_db)
    assert len(df) == 35

    yeni_sektorler = ("Sağlık", "Finans", "Eğitim", "Perakende ve Hizmet", "Teknik")
    for sektor in yeni_sektorler:
        assert int((df["departman"] == sektor).sum()) == 3


def test_ilanlari_filtrele_coklu_kriter_ve_turkce_harf_duyarsizligi(gecici_db: Path) -> None:
    """Filtreleme şehir, departman, çalışma şekli, yetenek ve Türkçe harflerde doğru çalışmalıdır."""
    ornek_ilanlari_yukle(db_yolu=gecici_db)

    istanbul_df = ilanlari_filtrele(lokasyon="istanbul", db_yolu=gecici_db)
    assert len(istanbul_df) > 0
    assert (istanbul_df["lokasyon"] == "İstanbul").all()

    is_analizi_df = ilanlari_filtrele(departman="iş analizi", db_yolu=gecici_db)
    assert len(is_analizi_df) == 3

    saglik_df = ilanlari_filtrele(departman="sağlık", calisma_sekli="ofisten", db_yolu=gecici_db)
    assert len(saglik_df) == 3

    uzaktan_pandas_df = ilanlari_filtrele(
        calisma_sekli="Uzaktan",
        yetenek="pandas",
        db_yolu=gecici_db,
    )
    assert len(uzaktan_pandas_df) > 0
    assert (uzaktan_pandas_df["calisma_sekli"] == "Uzaktan").all()

    stajyer_df = ilanlari_filtrele(maks_deneyim_yil=0, db_yolu=gecici_db)
    assert len(stajyer_df) == 3
    assert (stajyer_df["deneyim_seviyesi"] == "Stajyer").all()

    bos_df = ilanlari_filtrele(lokasyon="Mars", db_yolu=gecici_db)
    assert bos_df.empty
    assert "baslik" in bos_df.columns


def test_filtre_secenekleri_ve_yardimci_fonksiyonlar(gecici_db: Path) -> None:
    """Streamlit yardımcı fonksiyonları tüm sektörleri ve liste dönüşümlerini doğru döndürmelidir."""
    ornek_ilanlari_yukle(db_yolu=gecici_db)
    secenekler = filtre_seceneklerini_getir(db_yolu=gecici_db)

    assert {"İstanbul", "Ankara", "İzmir", "Antalya"}.issubset(set(secenekler["lokasyonlar"]))
    assert set(secenekler["calisma_sekilleri"]) == {"Hibrit", "Ofisten", "Uzaktan"}
    assert set(secenekler["deneyim_seviyeleri"]) == {"Junior", "Mid-Level", "Senior", "Stajyer"}
    assert len(secenekler["departmanlar"]) == 11

    assert yetenekleri_listele("Python, SQL,  Pandas , Git") == ["Python", "SQL", "Pandas", "Git"]
    assert yetenekleri_listele(None) == []
    assert dilleri_listele('[{"dil": "İngilizce", "seviye": "B2"}]') == [
        {"dil": "İngilizce", "seviye": "B2"}
    ]
    assert dilleri_listele("") == []
    assert dilleri_listele(None) == []


def test_database_integration_gereken_diller_json_cozumleme(tmp_path: Path) -> None:
    """`load_active_jobs` boş ve hatalı JSON `gereken_diller` kayıtlarını doğru yönetmelidir."""
    db_yolu = tmp_path / "json_test.db"
    veritabanini_olustur(db_yolu)
    with sqlite3.connect(db_yolu) as baglanti:
        baglanti.execute(
            """
            INSERT INTO is_ilanlari (
                baslik, sirket, departman, lokasyon, calisma_sekli,
                deneyim_seviyesi, gereken_yetenekler, aciklama, gereken_diller
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("Test", "Şirket", "Teknik", "Ankara", "Ofisten", "Junior", "AutoCAD", "Açıklama", "   "),
        )
        baglanti.commit()

    yuklenen = database_integration.load_active_jobs(db_yolu)
    assert yuklenen[0]["gereken_diller"] == []

    with sqlite3.connect(db_yolu) as baglanti:
        baglanti.execute("UPDATE is_ilanlari SET gereken_diller = ?", ('{"dil": "İngilizce"}',))
        baglanti.commit()

    with pytest.raises(ValueError):
        database_integration.load_active_jobs(db_yolu)


def test_uctan_uca_35_ilan_eslestirme_motoru_uyumlulugu(
    gecici_db: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Veritabanındaki 35 ilanın tamamı eşleştirme modülleriyle hatasız çalışmalıdır."""
    credential_matcher = _credential_matcher_yukle(monkeypatch)
    ornek_ilanlari_yukle(db_yolu=gecici_db)
    aktif_ilanlar = database_integration.load_active_jobs(gecici_db)
    assert len(aktif_ilanlar) == 35

    ornek_aday = {
        "cv_metni": "Hasta bakımı, enfeksiyon kontrolü, ilaç uygulaması, damar yolu açma.",
        "egitim_detaylari": [
            {"seviye": "Lisans", "bolum": "Hemşirelik", "durum": "Tamamlandı"}
        ],
        "deneyim_ozeti": {"profesyonel_deneyim_ay": 24},
        "deneyim_detaylari": [
            {
                "pozisyon": "Hemşire",
                "deneyim_turu": "Profesyonel deneyim",
                "baslangic_yili": 2024,
                "baslangic_ayi": 1,
                "bitis_yili": 2026,
                "bitis_ayi": 1,
                "sure_ay": 24,
                "durum": "Tamamlandı",
            }
        ],
        "yabanci_dil_detaylari": [{"dil": "İngilizce", "seviye": "B2"}],
        "sertifika_detaylari": [
            {
                "ad": "İlk Yardım Sertifikası",
                "durum": "Beyan edilmiş",
                "gecerlilik_tarihi": "2028-12-31",
                "celiskili_bilgi": False,
            },
            {
                "ad": "Temel Yaşam Desteği Sertifikası",
                "durum": "Beyan edilmiş",
                "gecerlilik_tarihi": "2028-12-31",
                "celiskili_bilgi": False,
            },
        ],
    }

    hemsire_sonucu = None
    hemsire_sertifika_puani = None
    for ilan in aktif_ilanlar:
        analiz = analyze_job(ilan)
        nitelik = match_qualifications(ornek_aday, analiz)
        kimlik = credential_matcher.prepare_credentials(ilan)
        dil = credential_matcher.language_match(ornek_aday, ilan)
        sertifika = credential_matcher.certificate_match(
            ornek_aday, ilan, reference_date=REFERANS_TARIH
        )
        zorunlu = analiz["gereken_yetenekler"]
        kismen_eslesme = {
            "zorunlu_beceriler": {
                "toplam": len(zorunlu),
                "eslesen": list(zorunlu),
                "olasi": [],
                "yetersiz_kanit": [],
            },
            **nitelik,
            "dil_uyumu": dil,
            "sertifika_uyumu": sertifika,
        }
        mesleki = occupation_match(
            ornek_aday, ilan, kismen_eslesme, reference_date=REFERANS_TARIH
        )
        assert isinstance(kimlik["gereken_diller"], list)
        assert nitelik["egitim_uyumu"]["durum"] != "Belirsiz"
        assert mesleki["durum"] in (
            "Karşılanıyor",
            "Karşılanmıyor",
            "İnceleme gerekli",
            "Aranmıyor",
        )
        if ilan["baslik"] == "Klinik Servis Hemşiresi":
            hemsire_sonucu = mesleki
            hemsire_sertifika_puani = sertifika["uyum_yuzdesi"]

    assert hemsire_sonucu is not None
    assert hemsire_sonucu["egitim_bolumu"]["durum"] == "Karşılanıyor"
    assert hemsire_sonucu["ilgili_deneyim"]["durum"] == "Karşılanıyor"
    assert hemsire_sertifika_puani == 100
    assert hemsire_sonucu["durum"] == "İnceleme gerekli"
