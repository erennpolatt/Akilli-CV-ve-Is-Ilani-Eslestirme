"""SQLite tabanlı iş ilanı veritabanı yönetim fonksiyonları.

Bu modül, eşleştirme algoritması ve Streamlit arayüzü geliştiren ekip arkadaşlarının
iş ilanlarına tek satırlık temiz fonksiyonlarla ulaşabilmesi için tasarlanmıştır.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

import pandas as pd

# Proje kök dizininden bağımsız olarak her yerden doğru veritabanı dosyasını bulur.
PROJE_KOK_DIZINI = Path(__file__).resolve().parent.parent
VARSAYILAN_DB_YOLU = PROJE_KOK_DIZINI / "data" / "is_ilanlari.db"

IS_ILANLARI_TABLO_SQL = """
CREATE TABLE IF NOT EXISTS is_ilanlari (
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
);
"""


def _turkce_kucuk_harf(metin: Optional[str]) -> str:
    """Türkçe büyük/küçük harf farkını (İ/i, I/ı) doğru biçimde küçük harfe çevirir."""
    if metin is None:
        return ""
    return str(metin).replace("İ", "i").replace("I", "ı").lower().strip()


def _yetenek_metnine_cevir(
    yetenekler: Optional[Union[str, Sequence[str]]],
) -> Optional[str]:
    """Liste veya virgülle ayrılmış metni temiz, tutarlı virgüllü metne dönüştürür."""
    if yetenekler is None:
        return None
    if isinstance(yetenekler, str):
        parcalar = [parca.strip() for parca in yetenekler.split(",") if parca.strip()]
    else:
        parcalar = [str(parca).strip() for parca in yetenekler if str(parca).strip()]
    return ", ".join(parcalar)


def yetenekleri_listele(yetenek_metni: Optional[str]) -> List[str]:
    """Virgülle ayrılmış yetenek metnini temiz Python listesine çevirir.

    Örnek:
        >>> yetenekleri_listele("Python, SQL, Pandas")
        ['Python', 'SQL', 'Pandas']
    """
    if not yetenek_metni:
        return []
    return [parca.strip() for parca in yetenek_metni.split(",") if parca.strip()]


def baglanti_olustur(
    db_yolu: Union[str, Path] = VARSAYILAN_DB_YOLU,
) -> sqlite3.Connection:
    """SQLite veritabanına bağlantı açar ve Türkçe küçük harf fonksiyonunu tanımlar."""
    yol = Path(db_yolu)
    yol.parent.mkdir(parents=True, exist_ok=True)
    baglanti = sqlite3.connect(yol)
    baglanti.row_factory = sqlite3.Row
    baglanti.create_function("TR_LOWER", 1, _turkce_kucuk_harf)
    return baglanti


def veritabanini_olustur(
    db_yolu: Union[str, Path] = VARSAYILAN_DB_YOLU,
) -> Path:
    """Veritabanı dosyasını ve `is_ilanlari` tablosunu oluşturur (varsa korur)."""
    yol = Path(db_yolu)
    with baglanti_olustur(yol) as baglanti:
        baglanti.execute(IS_ILANLARI_TABLO_SQL)
        baglanti.commit()
    return yol


def ilan_mevcut_mu(
    baslik: str,
    sirket: str,
    db_yolu: Union[str, Path] = VARSAYILAN_DB_YOLU,
) -> bool:
    """Aynı başlık ve şirket adına sahip bir ilanın veritabanında olup olmadığını kontrol eder."""
    sorgu = """
        SELECT 1
        FROM is_ilanlari
        WHERE TR_LOWER(baslik) = TR_LOWER(?)
          AND TR_LOWER(sirket) = TR_LOWER(?)
        LIMIT 1
    """
    with baglanti_olustur(db_yolu) as baglanti:
        kayit = baglanti.execute(sorgu, (baslik.strip(), sirket.strip())).fetchone()
    return kayit is not None


def ilan_ekle(
    baslik: str,
    sirket: str,
    departman: str,
    lokasyon: str,
    calisma_sekli: str,
    deneyim_seviyesi: str,
    gereken_yetenekler: Union[str, Sequence[str]],
    aciklama: str,
    min_deneyim_yil: int = 0,
    egitim_seviyesi: str = "Lisans",
    tercih_edilen_yetenekler: Optional[Union[str, Sequence[str]]] = None,
    maas_araligi: str = "Belirtilmedi",
    aktif_mi: int = 1,
    db_yolu: Union[str, Path] = VARSAYILAN_DB_YOLU,
) -> int:
    """Veritabanına yeni bir iş ilanı ekler ve oluşturulan ilanın ID değerini döndürür."""
    if min_deneyim_yil < 0:
        raise ValueError("min_deneyim_yil sıfırdan küçük olamaz.")
    if aktif_mi not in (0, 1):
        raise ValueError("aktif_mi yalnızca 0 veya 1 olabilir.")

    temiz_gereken = _yetenek_metnine_cevir(gereken_yetenekler)
    if not temiz_gereken:
        raise ValueError("gereken_yetenekler boş bırakılamaz.")

    zorunlu_metinler = {
        "baslik": baslik,
        "sirket": sirket,
        "departman": departman,
        "lokasyon": lokasyon,
        "calisma_sekli": calisma_sekli,
        "deneyim_seviyesi": deneyim_seviyesi,
        "aciklama": aciklama,
    }
    for alan, deger in zorunlu_metinler.items():
        if not str(deger).strip():
            raise ValueError(f"{alan} alanı boş bırakılamaz.")

    temiz_tercih = _yetenek_metnine_cevir(tercih_edilen_yetenekler)

    sorgu = """
        INSERT INTO is_ilanlari (
            baslik,
            sirket,
            departman,
            lokasyon,
            calisma_sekli,
            deneyim_seviyesi,
            min_deneyim_yil,
            egitim_seviyesi,
            gereken_yetenekler,
            tercih_edilen_yetenekler,
            aciklama,
            maas_araligi,
            aktif_mi
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    veritabanini_olustur(db_yolu)
    with baglanti_olustur(db_yolu) as baglanti:
        imlec = baglanti.execute(
            sorgu,
            (
                baslik.strip(),
                sirket.strip(),
                departman.strip(),
                lokasyon.strip(),
                calisma_sekli.strip(),
                deneyim_seviyesi.strip(),
                int(min_deneyim_yil),
                egitim_seviyesi.strip() if egitim_seviyesi else None,
                temiz_gereken,
                temiz_tercih,
                aciklama.strip(),
                maas_araligi.strip() if maas_araligi else "Belirtilmedi",
                int(aktif_mi),
            ),
        )
        baglanti.commit()
        return int(imlec.lastrowid)


def tum_ilanlari_getir(
    sadece_aktif: bool = True,
    db_yolu: Union[str, Path] = VARSAYILAN_DB_YOLU,
) -> pd.DataFrame:
    """İş ilanlarını Pandas DataFrame olarak döndürür."""
    sorgu = "SELECT * FROM is_ilanlari"
    if sadece_aktif:
        sorgu += " WHERE aktif_mi = 1"
    sorgu += " ORDER BY id ASC"

    with baglanti_olustur(db_yolu) as baglanti:
        return pd.read_sql_query(sorgu, baglanti)


def tum_ilanlari_liste_getir(
    sadece_aktif: bool = True,
    db_yolu: Union[str, Path] = VARSAYILAN_DB_YOLU,
) -> List[Dict[str, Any]]:
    """İş ilanlarını Python sözlük listesi (list[dict]) olarak döndürür."""
    sorgu = "SELECT * FROM is_ilanlari"
    if sadece_aktif:
        sorgu += " WHERE aktif_mi = 1"
    sorgu += " ORDER BY id ASC"

    with baglanti_olustur(db_yolu) as baglanti:
        satirlar = baglanti.execute(sorgu).fetchall()
    return [dict(satir) for satir in satirlar]


def id_ile_ilan_getir(
    ilan_id: int,
    db_yolu: Union[str, Path] = VARSAYILAN_DB_YOLU,
) -> Optional[Dict[str, Any]]:
    """Verilen ID'ye sahip tek bir iş ilanını sözlük olarak döndürür (yoksa None)."""
    sorgu = "SELECT * FROM is_ilanlari WHERE id = ?"
    with baglanti_olustur(db_yolu) as baglanti:
        satir = baglanti.execute(sorgu, (int(ilan_id),)).fetchone()
    return dict(satir) if satir is not None else None


def ilanlari_filtrele(
    lokasyon: Optional[str] = None,
    calisma_sekli: Optional[str] = None,
    deneyim_seviyesi: Optional[str] = None,
    departman: Optional[str] = None,
    yetenek: Optional[str] = None,
    maks_deneyim_yil: Optional[int] = None,
    sadece_aktif: bool = True,
    db_yolu: Union[str, Path] = VARSAYILAN_DB_YOLU,
) -> pd.DataFrame:
    """Verilen kriterlere göre filtrelenmiş iş ilanlarını Pandas DataFrame olarak döndürür.

    Tüm metin filtreleri Türkçe büyük/küçük harf duyarsız çalışır.
    """
    kosullar: List[str] = []
    parametreler: List[Any] = []

    if sadece_aktif:
        kosullar.append("aktif_mi = 1")

    if lokasyon and lokasyon.strip():
        kosullar.append("TR_LOWER(lokasyon) = TR_LOWER(?)")
        parametreler.append(lokasyon.strip())

    if calisma_sekli and calisma_sekli.strip():
        kosullar.append("TR_LOWER(calisma_sekli) = TR_LOWER(?)")
        parametreler.append(calisma_sekli.strip())

    if deneyim_seviyesi and deneyim_seviyesi.strip():
        kosullar.append("TR_LOWER(deneyim_seviyesi) = TR_LOWER(?)")
        parametreler.append(deneyim_seviyesi.strip())

    if departman and departman.strip():
        kosullar.append("TR_LOWER(departman) = TR_LOWER(?)")
        parametreler.append(departman.strip())

    if yetenek and yetenek.strip():
        aranan = f"%{_turkce_kucuk_harf(yetenek)}%"
        kosullar.append(
            "(TR_LOWER(gereken_yetenekler) LIKE ? "
            "OR TR_LOWER(COALESCE(tercih_edilen_yetenekler, '')) LIKE ?)"
        )
        parametreler.extend([aranan, aranan])

    if maks_deneyim_yil is not None:
        kosullar.append("min_deneyim_yil <= ?")
        parametreler.append(int(maks_deneyim_yil))

    sorgu = "SELECT * FROM is_ilanlari"
    if kosullar:
        sorgu += " WHERE " + " AND ".join(kosullar)
    sorgu += " ORDER BY id ASC"

    with baglanti_olustur(db_yolu) as baglanti:
        return pd.read_sql_query(sorgu, baglanti, params=parametreler)


def filtre_seceneklerini_getir(
    sadece_aktif: bool = True,
    db_yolu: Union[str, Path] = VARSAYILAN_DB_YOLU,
) -> Dict[str, List[str]]:
    """Streamlit yan menü filtreleri için benzersiz seçenek listelerini döndürür."""
    aktif_kosulu = "WHERE aktif_mi = 1" if sadece_aktif else ""
    alanlar = {
        "lokasyonlar": "lokasyon",
        "calisma_sekilleri": "calisma_sekli",
        "deneyim_seviyeleri": "deneyim_seviyesi",
        "departmanlar": "departman",
    }
    secenekler: Dict[str, List[str]] = {}
    with baglanti_olustur(db_yolu) as baglanti:
        for anahtar, sutun in alanlar.items():
            sorgu = f"SELECT DISTINCT {sutun} FROM is_ilanlari {aktif_kosulu} ORDER BY {sutun} ASC"
            satirlar = baglanti.execute(sorgu).fetchall()
            secenekler[anahtar] = [satir[0] for satir in satirlar if satir[0]]
    return secenekler
