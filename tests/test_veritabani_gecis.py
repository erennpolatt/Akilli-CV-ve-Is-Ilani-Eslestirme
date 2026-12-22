"""SQLite şema geçişi, tam beceri araması ve veri bütünlüğü kontrolleri."""

import sqlite3
from contextlib import closing
from datetime import date

import pytest

from database import ilan_ekle, ilan_mevcut_mu, ilanlari_filtrele, veritabanini_olustur
from database import seed_data
from database.seed_data import ornek_ilanlari_yukle
from database_integration import load_active_jobs
from job_analyzer import parse_skills
from job_ranker import match_professional_job


def surum(yol):
    with closing(sqlite3.connect(yol)) as db:
        return db.execute("PRAGMA user_version").fetchone()[0]


# PR #1'deki 15 alanın sırası ve varsayılanları. Yalnızca test verisi oluşturulur.
ESKI_TABLO = """
CREATE TABLE is_ilanlari (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    baslik TEXT NOT NULL, sirket TEXT NOT NULL, departman TEXT NOT NULL,
    lokasyon TEXT NOT NULL, calisma_sekli TEXT NOT NULL,
    deneyim_seviyesi TEXT NOT NULL, min_deneyim_yil INTEGER NOT NULL DEFAULT 0,
    egitim_seviyesi TEXT, gereken_yetenekler TEXT NOT NULL,
    tercih_edilen_yetenekler TEXT, aciklama TEXT NOT NULL, maas_araligi TEXT,
    aktif_mi INTEGER NOT NULL DEFAULT 1,
    olusturulma_tarihi TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""
YENI_ALANLAR = (
    "kabul_edilen_egitim_bolumleri", "kabul_edilen_pozisyonlar",
    "min_ilgili_deneyim_ay", "gereken_diller", "gereken_sertifikalar",
    "kritik_kriterler",
)


@pytest.fixture
def temiz(tmp_path):
    yol = tmp_path / "temiz.db"
    ornek_ilanlari_yukle(yol)
    return yol


def eski_dosya_kur(temiz, yol):
    # İlk 20 örneğin eski alanları, kayıt zamanı dışında PR #1 ile aynıdır.
    with closing(sqlite3.connect(yol)) as db, db:
        db.execute(ESKI_TABLO)
        db.execute("ATTACH DATABASE ? AS kaynak", (str(temiz),))
        db.execute("""
            INSERT INTO is_ilanlari
            SELECT id, baslik, sirket, departman, lokasyon, calisma_sekli,
                   deneyim_seviyesi, min_deneyim_yil, egitim_seviyesi,
                   gereken_yetenekler, tercih_edilen_yetenekler, aciklama,
                   maas_araligi, aktif_mi, olusturulma_tarihi
            FROM kaynak.is_ilanlari WHERE id BETWEEN 1 AND 20
        """)
        assert db.execute("SELECT COUNT(*) FROM is_ilanlari").fetchone()[0] == 20


def kriterler(yol):
    return {
        (i["sirket"], i["baslik"]): {alan: i[alan] for alan in YENI_ALANLAR}
        for i in load_active_jobs(yol)
    }


def test_temiz_kurulum_tekrarlanabilir(temiz):
    once = load_active_jobs(temiz)
    assert len(once) == 35
    assert surum(temiz) == 2
    assert len({i["departman"] for i in once}) == 11
    assert sum(bool(i["gereken_diller"]) for i in once) == 28
    assert sum(bool(i["kritik_kriterler"]) for i in once) == 35
    ornek_ilanlari_yukle(temiz)
    assert load_active_jobs(temiz) == once


def test_eski_orneklerin_alti_kriteri_temiz_kurulumla_ayni(temiz, tmp_path):
    yol = tmp_path / "eski.db"
    eski_dosya_kur(temiz, yol)
    ornek_ilanlari_yukle(yol)
    beklenen, gelen = kriterler(temiz), kriterler(yol)
    assert len(load_active_jobs(yol)) == 35
    assert gelen.keys() == beklenen.keys()
    assert surum(yol) == 2
    farklar = {
        k[1]: [a for a in YENI_ALANLAR if gelen[k][a] != beklenen[k][a]]
        for k in beklenen if gelen[k] != beklenen[k]
    }
    assert not farklar, farklar
    ornek_ilanlari_yukle(yol)
    assert kriterler(yol) == beklenen
    assert len(load_active_jobs(yol)) == 35


def test_ayni_aday_icin_gecis_ve_temiz_kurulum_esdeger(temiz, tmp_path):
    yol = tmp_path / "aday.db"
    eski_dosya_kur(temiz, yol)
    ornek_ilanlari_yukle(yol)
    ilan = load_active_jobs(temiz)[0]
    beceriler = parse_skills(ilan["gereken_yetenekler"]) + parse_skills(ilan["tercih_edilen_yetenekler"])
    aday = {
        "cv_metni": "BECERİLER\n" + ", ".join(beceriler),
        "egitim_detaylari": [{
            "seviye": "Lisans", "bolum": "Elektrik-Elektronik Mühendisliği", "durum": "Tamamlandı"
        }],
        "deneyim_ozeti": {"profesyonel_deneyim_ay": 24},
        "yabanci_dil_detaylari": [],
    }

    def degerlendir(hedef):
        sonuc = match_professional_job(aday, hedef, reference_date=date(2026, 12, 22))
        return sonuc["puanlama"]["uyum_yuzdesi"], sonuc["mesleki_uygunluk"]["durum"]

    # Sabit bir puana bağımlı olmadan, aynı motorun iki dosyayı da aynı yorumladığını sına.
    gocen = load_active_jobs(yol)[0]
    assert gocen["gereken_diller"] == [{"dil": "İngilizce", "seviye": "B1"}]
    assert degerlendir(gocen) == degerlendir(ilan)


def test_kullanici_duzenlemesi_ve_ozel_ilan_korunur(temiz, tmp_path):
    yol = tmp_path / "ozel.db"
    eski_dosya_kur(temiz, yol)
    with closing(sqlite3.connect(yol)) as db, db:
        db.execute("UPDATE is_ilanlari SET aciklama = 'Elle değiştirildi' WHERE id = 1")
        db.execute("""
            INSERT INTO is_ilanlari (baslik, sirket, departman, lokasyon, calisma_sekli,
                deneyim_seviyesi, gereken_yetenekler, aciklama)
            VALUES ('Özel ilan', 'Örnek firma', 'Teknik', 'İzmir', 'Ofisten',
                    'Junior', 'R', 'Özgün açıklama')
        """)
    ornek_ilanlari_yukle(yol)
    ornek_ilanlari_yukle(yol)
    ilanlar = load_active_jobs(yol)
    assert len(ilanlar) == 36
    degisen = next(i for i in ilanlar if i["id"] == 1)
    assert degisen["aciklama"] == "Elle değiştirildi"
    assert not degisen["kritik_kriterler"]
    ozel = next(i for i in ilanlar if i["baslik"] == "Özel ilan")
    assert ozel["aciklama"] == "Özgün açıklama"
    assert not ozel["kritik_kriterler"]


@pytest.mark.parametrize("beceri", ["Java", "JavaScript", "R", "C++", "C#", ".NET", "Power BI"])
def test_tam_beceri_filtresi(temiz, beceri):
    # Olumlu örnek de üret. R veya Java için hep boş dönen çözüm geçmemeli.
    with closing(sqlite3.connect(temiz)) as db, db:
        db.execute("UPDATE is_ilanlari SET tercih_edilen_yetenekler = 'R, Java, C++, C#, .NET, Power BI' WHERE id = 1")
    beklenen = {
        i["id"] for i in load_active_jobs(temiz)
        if beceri in parse_skills(i["gereken_yetenekler"]) + parse_skills(i["tercih_edilen_yetenekler"])
    }
    assert beklenen
    sonuc = ilanlari_filtrele(yetenek=f" {beceri.lower()} ", db_yolu=temiz)
    assert set(sonuc["id"]) == beklenen


@pytest.mark.parametrize("alan, deger", [
    ("aktif_mi", 2), ("min_deneyim_yil", -1), ("min_ilgili_deneyim_ay", -1),
    ("min_deneyim_yil", 1.5), ("min_ilgili_deneyim_ay", "üç"),
])
def test_tablo_gecersiz_degeri_reddeder(temiz, alan, deger):
    # Komutlar sabit. Bu kontrol Python doğrulamasından bağımsız çalışır.
    sorgular = {
        "aktif_mi": "UPDATE is_ilanlari SET aktif_mi = ? WHERE id = 1",
        "min_deneyim_yil": "UPDATE is_ilanlari SET min_deneyim_yil = ? WHERE id = 1",
        "min_ilgili_deneyim_ay": "UPDATE is_ilanlari SET min_ilgili_deneyim_ay = ? WHERE id = 1",
    }
    with closing(sqlite3.connect(temiz)) as db, pytest.raises(sqlite3.IntegrityError):
        db.execute(sorgular[alan], (deger,))


def test_gecis_yarida_kalirsa_sema_ve_veriler_geri_alinir(temiz, tmp_path, monkeypatch):
    yol = tmp_path / "yarida.db"
    eski_dosya_kur(temiz, yol)
    once = load_active_jobs(yol)
    monkeypatch.setitem(seed_data.ORNEK_IS_ILANLARI[-1], "min_deneyim_yil", -1)
    with pytest.raises(ValueError, match="min_deneyim_yil"):
        ornek_ilanlari_yukle(yol)
    assert surum(yol) == 0
    assert load_active_jobs(yol) == once


def test_21_sutunlu_eski_dosyada_kismi_duzenleme_korunur(temiz, tmp_path):
    yol = tmp_path / "ara_surum.db"
    eski_dosya_kur(temiz, yol)
    with closing(sqlite3.connect(yol)) as db, db:
        # Eski uygulama önce altı sütun ekliyor, mevcut içeriği boş bırakıyordu.
        for alan in YENI_ALANLAR:
            tur = "INTEGER NOT NULL DEFAULT 0" if alan == "min_ilgili_deneyim_ay" else "TEXT"
            db.execute(f"ALTER TABLE is_ilanlari ADD COLUMN {alan} {tur}")
        db.execute("UPDATE is_ilanlari SET kritik_kriterler = 'dil_uyumu' WHERE id = 1")
        db.execute("UPDATE is_ilanlari SET aktif_mi = 0 WHERE id = 2")
    ornek_ilanlari_yukle(yol)
    sonuc = {i["id"]: i for i in load_active_jobs(yol)}
    assert sonuc[1]["kritik_kriterler"] == "dil_uyumu"
    assert 2 not in sonuc
    assert sonuc[3]["kritik_kriterler"]
    assert surum(yol) == 2
    with closing(sqlite3.connect(yol)) as db, pytest.raises(sqlite3.IntegrityError):
        db.execute("UPDATE is_ilanlari SET aktif_mi = 3 WHERE id = 2")


def test_ayni_baslik_ve_sirket_birden_fazlaysa_otomatik_doldurulmaz(temiz, tmp_path, caplog):
    yol = tmp_path / "belirsiz.db"
    eski_dosya_kur(temiz, yol)
    with closing(sqlite3.connect(yol)) as db, db:
        db.execute("UPDATE is_ilanlari SET baslik = (SELECT baslik FROM is_ilanlari WHERE id=1),"
                   " sirket = (SELECT sirket FROM is_ilanlari WHERE id=1) WHERE id=2")
    ornek_ilanlari_yukle(yol)
    assert all(not i["kritik_kriterler"] for i in load_active_jobs(yol) if i["id"] in (1, 2))
    assert "Birden fazla ilan eşleşti" in caplog.text


def test_yeni_kayitlar_silinen_kimlikleri_tekrar_kullanmaz(temiz, tmp_path):
    yol = tmp_path / "kimlik.db"
    eski_dosya_kur(temiz, yol)
    with closing(sqlite3.connect(yol)) as db, db:
        db.execute("DELETE FROM is_ilanlari WHERE id = 20")
    ornek_ilanlari_yukle(yol)
    assert 20 not in {i["id"] for i in load_active_jobs(yol)}


def test_kisit_ihlali_eski_kaydi_silmez(temiz, tmp_path):
    yol = tmp_path / "hatali.db"
    eski_dosya_kur(temiz, yol)
    with closing(sqlite3.connect(yol)) as db, db:
        db.execute("UPDATE is_ilanlari SET min_deneyim_yil = -1 WHERE id = 3")
    once = load_active_jobs(yol)
    with pytest.raises(sqlite3.IntegrityError):
        ornek_ilanlari_yukle(yol)
    assert surum(yol) == 0
    assert load_active_jobs(yol) == once


@pytest.mark.parametrize("komut", [
    "ALTER TABLE is_ilanlari ADD COLUMN ek_not TEXT",
    "CREATE INDEX kullanici_indeksi ON is_ilanlari(baslik)",
    "PRAGMA user_version = 2",
    "PRAGMA user_version = 99",
])
def test_bilinmeyen_yapiyi_degistirme(temiz, tmp_path, komut):
    yol = tmp_path / "farkli.db"
    eski_dosya_kur(temiz, yol)
    with closing(sqlite3.connect(yol)) as db, db:
        db.execute(komut)
    once = yol.read_bytes()
    with pytest.raises(ValueError):
        veritabanini_olustur(yol)
    assert yol.read_bytes() == once


def test_gecis_bir_kez_yapilir(temiz, tmp_path):
    yol = tmp_path / "tekrar.db"
    eski_dosya_kur(temiz, yol)
    veritabanini_olustur(yol)
    assert surum(yol) == 1
    ornek_ilanlari_yukle(yol)
    assert kriterler(yol) == kriterler(temiz)
    with closing(sqlite3.connect(yol)) as db, db:
        db.execute("""UPDATE is_ilanlari SET gereken_diller = NULL,
            kabul_edilen_egitim_bolumleri = NULL, kabul_edilen_pozisyonlar = NULL,
            min_ilgili_deneyim_ay = 0, gereken_sertifikalar = NULL, kritik_kriterler = NULL
            WHERE id = 1""")
    ornek_ilanlari_yukle(yol)
    assert load_active_jobs(yol)[0]["kritik_kriterler"] is None


def test_ozel_sql_kurali_kaybolmaz(tmp_path):
    yol = tmp_path / "kural.db"
    with closing(sqlite3.connect(yol)) as db, db:
        db.execute(ESKI_TABLO.replace("baslik TEXT NOT NULL", "baslik TEXT NOT NULL CHECK(length(baslik)>3)"))
    once = yol.read_bytes()
    with pytest.raises(ValueError, match="Özel tablo kuralları"):
        ornek_ilanlari_yukle(yol)
    assert yol.read_bytes() == once


def test_sql_pozisyonsuz_ilgili_deneyimi_reddeder(temiz):
    with closing(sqlite3.connect(temiz)) as db, pytest.raises(sqlite3.IntegrityError):
        db.execute("""UPDATE is_ilanlari SET min_ilgili_deneyim_ay = 6,
                   kabul_edilen_pozisyonlar = '   ' WHERE id = 1""")


def test_elle_ilan_ekleme_ve_varlik_kontrolu(tmp_path):
    yol = tmp_path / "manuel.db"
    ornek = seed_data.ORNEK_IS_ILANLARI[0]
    ilan_ekle(**ornek, db_yolu=yol)
    assert ilan_mevcut_mu(ornek["baslik"], ornek["sirket"], db_yolu=yol)
    assert not ilan_mevcut_mu("Başka bir başlık", ornek["sirket"], db_yolu=yol)
