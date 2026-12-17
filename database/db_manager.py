"""SQLite tabanlı iş ilanı veritabanı yönetim fonksiyonları.

Bu modül, eşleştirme algoritması ve Streamlit arayüzü geliştiren ekip arkadaşlarının
iş ilanlarına tek satırlık temiz fonksiyonlarla ulaşabilmesi için tasarlanmıştır.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import pandas as pd

# Proje kök dizininden bağımsız olarak her yerden doğru veritabanı dosyasını bulur.
PROJE_KOK_DIZINI = Path(__file__).resolve().parent.parent
VARSAYILAN_DB_YOLU = PROJE_KOK_DIZINI / "data" / "is_ilanlari.db"
VARSAYILAN_MAAS = "Belirtilmedi"

GECERLI_DIL_SEVIYELERI: Tuple[str, ...] = ("A1", "A2", "B1", "B2", "C1", "C2")

GECERLI_KRITIK_KRITERLER: Tuple[str, ...] = (
    "zorunlu_beceriler",
    "egitim_uyumu",
    "deneyim_uyumu",
    "dil_uyumu",
    "sertifika_uyumu",
)

GECERLI_EGITIM_ANAHTARLARI = frozenset(
    {
        "lise",
        "ön lisans",
        "önlisans",
        "lisans",
        "yüksek lisans",
        "doktora",
        "aranmıyor",
        "belirtilmedi",
        "belirtilmemiş",
        "not required",
        "high school",
        "associate degree",
        "bachelor",
        "master",
        "doctorate",
        "phd",
    }
)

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
    olusturulma_tarihi TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    kabul_edilen_egitim_bolumleri TEXT,
    kabul_edilen_pozisyonlar TEXT,
    min_ilgili_deneyim_ay INTEGER NOT NULL DEFAULT 0,
    gereken_diller TEXT,
    gereken_sertifikalar TEXT,
    kritik_kriterler TEXT
);
"""

EK_SUTUN_TANIMLARI: Tuple[Tuple[str, str], ...] = (
    ("kabul_edilen_egitim_bolumleri", "TEXT"),
    ("kabul_edilen_pozisyonlar", "TEXT"),
    ("min_ilgili_deneyim_ay", "INTEGER NOT NULL DEFAULT 0"),
    ("gereken_diller", "TEXT"),
    ("gereken_sertifikalar", "TEXT"),
    ("kritik_kriterler", "TEXT"),
)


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
    return ", ".join(parcalar) if parcalar else None


def yetenekleri_listele(yetenek_metni: Optional[str]) -> List[str]:
    """Virgülle ayrılmış yetenek metnini temiz Python listesine çevirir."""
    if not yetenek_metni:
        return []
    return [parca.strip() for parca in yetenek_metni.split(",") if parca.strip()]


def _tek_dil_kaydini_dogrula(kayit: Any) -> Dict[str, Optional[str]]:
    """Tek bir `{'dil': ..., 'seviye': ...}` sözlüğünü doğrular ve normalize eder."""
    if not isinstance(kayit, Mapping):
        raise ValueError("Her dil şartı {'dil': ..., 'seviye': ...} sözlüğü olmalıdır.")
    dil = kayit.get("dil")
    if not isinstance(dil, str) or not dil.strip():
        raise ValueError("Dil adı boş bırakılamaz.")
    seviye = kayit.get("seviye")
    if seviye is None:
        temiz_seviye = None
    elif isinstance(seviye, str) and seviye.strip().upper() in GECERLI_DIL_SEVIYELERI:
        temiz_seviye = seviye.strip().upper()
    else:
        raise ValueError("Dil seviyesi A1-C2 aralığında veya None olmalıdır.")
    return {"dil": dil.strip(), "seviye": temiz_seviye}


def dilleri_listele(
    dil_degeri: Optional[Union[str, Sequence[Mapping[str, Any]]]],
) -> List[Dict[str, Optional[str]]]:
    """JSON metni veya sözlük listesi biçimindeki dil şartlarını temiz listeye çevirir."""
    if dil_degeri is None:
        return []
    ham_liste: Any = dil_degeri
    if isinstance(dil_degeri, str):
        metin = dil_degeri.strip()
        if not metin:
            return []
        try:
            ham_liste = json.loads(metin)
        except json.JSONDecodeError as hata:
            raise ValueError("gereken_diller geçerli bir JSON listesi olmalıdır.") from hata
    if not isinstance(ham_liste, (list, tuple)):
        raise ValueError("gereken_diller liste biçiminde olmalıdır.")
    return [_tek_dil_kaydini_dogrula(kayit) for kayit in ham_liste]


def _dilleri_jsona_cevir(
    dil_degeri: Optional[Union[str, Sequence[Mapping[str, Any]]]],
) -> Optional[str]:
    """Doğrulanmış dil şartlarını SQLite'ta saklamak üzere JSON metnine çevirir."""
    temiz_diller = dilleri_listele(dil_degeri)
    if not temiz_diller:
        return None
    return json.dumps(temiz_diller, ensure_ascii=False)


def _egitim_seviyesini_dogrula(egitim_seviyesi: Optional[str]) -> Optional[str]:
    """Eğitim seviyesinin eşleştirme motorunun tanıdığı değerlerden biri olduğunu doğrular."""
    if egitim_seviyesi is None or not str(egitim_seviyesi).strip():
        return None
    temiz = str(egitim_seviyesi).strip()
    anahtar = _turkce_kucuk_harf(temiz)
    if anahtar not in GECERLI_EGITIM_ANAHTARLARI:
        raise ValueError(f"Geçersiz egitim_seviyesi: {temiz}")
    if anahtar == "aranmıyor":
        return None
    return temiz


def _tam_sayi_dogrula(deger: Any, alan_adi: str) -> int:
    """Negatif olmayan tam sayı kontrolü yapar (bool değerleri reddeder)."""
    if isinstance(deger, bool) or not isinstance(deger, int) or deger < 0:
        raise ValueError(f"{alan_adi} sıfır veya pozitif tam sayı olmalıdır.")
    return deger


def _ilgili_deneyimi_dogrula(
    temiz_pozisyonlar: Optional[str],
    min_ilgili_deneyim_ay: Optional[int],
) -> int:
    """Mesleki deneyim süresi ile kabul edilen pozisyonların tutarlılığını doğrular."""
    ay = 0 if min_ilgili_deneyim_ay is None else _tam_sayi_dogrula(
        min_ilgili_deneyim_ay, "min_ilgili_deneyim_ay"
    )
    if ay > 0 and not temiz_pozisyonlar:
        raise ValueError(
            "min_ilgili_deneyim_ay > 0 olduğunda kabul_edilen_pozisyonlar belirtilmelidir."
        )
    return ay


def _kritik_kriterleri_dogrula(
    kritik_kriterler: Optional[Union[str, Sequence[str]]],
) -> Optional[str]:
    """Kritik kriterlerin yalnızca desteklenen 5 anahtar adından oluştuğunu doğrular."""
    temiz_metin = _yetenek_metnine_cevir(kritik_kriterler)
    if not temiz_metin:
        return None
    secilenler = yetenekleri_listele(temiz_metin)
    gecersizler = [kriter for kriter in secilenler if kriter not in GECERLI_KRITIK_KRITERLER]
    if gecersizler:
        raise ValueError(f"Bilinmeyen kritik kriter: {', '.join(gecersizler)}")
    return ", ".join(secilenler)


def _zorunlu_metinleri_dogrula(alanlar: Mapping[str, str]) -> None:
    """Zorunlu metin alanlarının boş olmadığını doğrular."""
    for alan, deger in alanlar.items():
        if not isinstance(deger, str) or not deger.strip():
            raise ValueError(f"{alan} alanı boş bırakılamaz.")


def _eksik_sutunlari_ekle(baglanti: sqlite3.Connection) -> None:
    """Eski 15 sütunlu veritabanlarına yeni 6 sütunu veri kaybı olmadan ekler."""
    mevcut_sutunlar = {
        satir[1]
        for satir in baglanti.execute("PRAGMA table_info(is_ilanlari)").fetchall()
    }
    for sutun_adi, sutun_tipi in EK_SUTUN_TANIMLARI:
        if sutun_adi not in mevcut_sutunlar:
            baglanti.execute(
                f"ALTER TABLE is_ilanlari ADD COLUMN {sutun_adi} {sutun_tipi}"
            )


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
    """Veritabanı dosyasını oluşturur ve eksik yeni sütunlar varsa tabloyu günceller."""
    yol = Path(db_yolu)
    with baglanti_olustur(yol) as baglanti:
        baglanti.execute(IS_ILANLARI_TABLO_SQL)
        _eksik_sutunlari_ekle(baglanti)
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
    egitim_seviyesi: Optional[str] = "Lisans",
    tercih_edilen_yetenekler: Optional[Union[str, Sequence[str]]] = None,
    maas_araligi: str = VARSAYILAN_MAAS,
    aktif_mi: int = 1,
    kabul_edilen_egitim_bolumleri: Optional[Union[str, Sequence[str]]] = None,
    kabul_edilen_pozisyonlar: Optional[Union[str, Sequence[str]]] = None,
    min_ilgili_deneyim_ay: Optional[int] = 0,
    gereken_diller: Optional[Union[str, Sequence[Mapping[str, Any]]]] = None,
    gereken_sertifikalar: Optional[Union[str, Sequence[str]]] = None,
    kritik_kriterler: Optional[Union[str, Sequence[str]]] = None,
    db_yolu: Union[str, Path] = VARSAYILAN_DB_YOLU,
) -> int:
    """Veritabanına yeni bir iş ilanı ekler ve oluşturulan ilanın ID değerini döndürür."""
    temiz_deneyim_yil = _tam_sayi_dogrula(min_deneyim_yil, "min_deneyim_yil")
    if isinstance(aktif_mi, bool) or aktif_mi not in (0, 1):
        raise ValueError("aktif_mi yalnızca 0 veya 1 olabilir.")

    temiz_gereken = _yetenek_metnine_cevir(gereken_yetenekler)
    if not temiz_gereken:
        raise ValueError("gereken_yetenekler boş bırakılamaz.")

    _zorunlu_metinleri_dogrula(
        {
            "baslik": baslik,
            "sirket": sirket,
            "departman": departman,
            "lokasyon": lokasyon,
            "calisma_sekli": calisma_sekli,
            "deneyim_seviyesi": deneyim_seviyesi,
            "aciklama": aciklama,
        }
    )

    temiz_egitim = _egitim_seviyesini_dogrula(egitim_seviyesi)
    temiz_tercih = _yetenek_metnine_cevir(tercih_edilen_yetenekler)
    temiz_bolumler = _yetenek_metnine_cevir(kabul_edilen_egitim_bolumleri)
    temiz_pozisyonlar = _yetenek_metnine_cevir(kabul_edilen_pozisyonlar)
    temiz_ilgili_ay = _ilgili_deneyimi_dogrula(temiz_pozisyonlar, min_ilgili_deneyim_ay)
    temiz_diller = _dilleri_jsona_cevir(gereken_diller)
    temiz_sertifikalar = _yetenek_metnine_cevir(gereken_sertifikalar)
    temiz_kritik = _kritik_kriterleri_dogrula(kritik_kriterler)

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
            aktif_mi,
            kabul_edilen_egitim_bolumleri,
            kabul_edilen_pozisyonlar,
            min_ilgili_deneyim_ay,
            gereken_diller,
            gereken_sertifikalar,
            kritik_kriterler
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                temiz_deneyim_yil,
                temiz_egitim,
                temiz_gereken,
                temiz_tercih,
                aciklama.strip(),
                maas_araligi.strip() if maas_araligi else VARSAYILAN_MAAS,
                aktif_mi,
                temiz_bolumler,
                temiz_pozisyonlar,
                temiz_ilgili_ay,
                temiz_diller,
                temiz_sertifikalar,
                temiz_kritik,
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

    esitlik_filtreleri = (
        ("lokasyon", lokasyon),
        ("calisma_sekli", calisma_sekli),
        ("deneyim_seviyesi", deneyim_seviyesi),
        ("departman", departman),
    )
    for sutun, deger in esitlik_filtreleri:
        if deger and deger.strip():
            kosullar.append(f"TR_LOWER({sutun}) = TR_LOWER(?)")
            parametreler.append(deger.strip())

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
