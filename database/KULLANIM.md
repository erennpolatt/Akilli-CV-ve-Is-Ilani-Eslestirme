# İş ilanı veritabanı

## 1. Kurulum ve eski dosyayı güncelleme

Örneklerin kaynağı [seed_data.py](seed_data.py) içindeki `ORNEK_IS_ILANLARI` listesidir. 35 kayıt 11 departmanı temsil eder. Maaşlar ve gereksinimler demo içindir. Bunları doğrulanmış güncel ilanlar veya piyasa istatistiği olarak kullanmayın.

Proje kökünde Python ortamını etkinleştirin. Mevcut dosya varsa önce Streamlit ve DB Browser'ı kapatın, veritabanını proje dışında yedekleyin. Aşağıdaki komut yalnızca örnek ilanları içermesini istediğiniz dosya içindir. Varsayılan yol `data/is_ilanlari.db`.

```bash
python -m database.seed_data
```

- **Yeni dosyada** 21 sütunlu tablo ve 35 örnek oluşur. Boş bir tablo için Python'dan yalnızca `veritabanini_olustur()` çağrılabilir.
- **Eski dosyada** bu projede dağıtılan 15 ve 21 sütunlu tablolar yükseltilir. İlk sürümdeki 20 ilanın değişmemiş olanlarında altı yeni alan ilk geçişte tamamlanır. Daha önce eklenmiş özel ilanlar korunur. Başlık ve şirketi değişmiş bir örneğin orijinali ayrı ilan olarak yeniden eklenebilir.
- **Tekrarlanan yüklemede** mevcut örnekler çoğalmaz. Silinen örnekler geri eklenir. Bir ilanı listeden çıkarmak için `aktif_mi = 0` kullanın. Çıktıdaki “atlanan” sayısı yeni satır eklenmeyen örnekleri kapsar.
- **Özel yapıda veya geçersiz eski kayıtta** yükleme hata verir ve ilgili işlem geri alınır. Dosyayı silmeyin. İlk hatayı ve varsa özel tablo kurallarını yedek kopyada inceleyin. Birden çok eşleşme uyarısı alan satırlar elle kontrol edilmelidir.

`PRAGMA user_version` başlangıçta 0'dır. Sürüm 1, eski yapının taşındığını ve örneklerin tamamlanmayı beklediğini gösterir. Sürüm 2 güncel yapıdır. `load_active_jobs()` var olan dosyayı salt okunur açar. Arayüz açılışı bu geçişi gerçekleştirmez.

### Kurulumu kontrol etme

DB Browser içindeki SQL sekmesinde şu sorguları çalıştırabilirsiniz.

```sql
PRAGMA user_version;
PRAGMA integrity_check;
SELECT count(*) AS ilan, count(DISTINCT departman) AS departman,
       count(gereken_diller) AS dil_sarti, count(kritik_kriterler) AS kritik_kriter
FROM is_ilanlari;
```

Yalnızca örnekleri içeren yeni bir dosyada beklenen sonuçlar sürüm `2`, bütünlük `ok` ve sırayla `35, 11, 28, 35`. Kendi ilanlarınız varsa sayılar farklı olabilir.

### Uygulamadan okuma

```python
import streamlit as st
from database import VARSAYILAN_DB_YOLU, tum_ilanlari_getir

if not VARSAYILAN_DB_YOLU.is_file():
    st.warning("İlan veritabanı bulunamadı. Önce python -m database.seed_data çalıştırın.")
    st.stop()

ilanlar_df = tum_ilanlari_getir()
if ilanlar_df.empty:
    st.warning("Veritabanında henüz aktif iş ilanı bulunmuyor.")
    st.stop()
```

## 2. Streamlit İlan Listeleme ve Şehir / Departman / Çalışma Biçimi Filtreleme

Yan menüdeki filtre seçeneklerini (`lokasyon`, `departman`, `calisma_sekli`, `deneyim_seviyesi`) veritabanından dinamik çekip filtreleyebilirsiniz:

```python
import streamlit as st
from database import (
    dilleri_listele,
    filtre_seceneklerini_getir,
    id_ile_ilan_getir,
    ilanlari_filtrele,
    yetenekleri_listele,
)

secenekler = filtre_seceneklerini_getir()

secilen_sehir = st.sidebar.selectbox("Şehir", ["Tümü"] + secenekler["lokasyonlar"])
secilen_departman = st.sidebar.selectbox("Departman / Sektör", ["Tümü"] + secenekler["departmanlar"])
secilen_calisma = st.sidebar.selectbox("Çalışma Biçimi", ["Tümü"] + secenekler["calisma_sekilleri"])
secilen_seviye = st.sidebar.selectbox("Deneyim Seviyesi", ["Tümü"] + secenekler["deneyim_seviyeleri"])
aranan_beceri = st.sidebar.text_input("Beceri Ara (örn. Python, Hasta bakımı, Excel)")

filtrelenmis_df = ilanlari_filtrele(
    lokasyon=None if secilen_sehir == "Tümü" else secilen_sehir,
    departman=None if secilen_departman == "Tümü" else secilen_departman,
    calisma_sekli=None if secilen_calisma == "Tümü" else secilen_calisma,
    deneyim_seviyesi=None if secilen_seviye == "Tümü" else secilen_seviye,
    yetenek=aranan_beceri or None,
)

if filtrelenmis_df.empty:
    st.info("Seçilen filtrelere uygun iş ilanı bulunamadı.")
else:
    st.dataframe(
        filtrelenmis_df[
            ["id", "baslik", "sirket", "departman", "lokasyon", "calisma_sekli", "maas_araligi"]
        ],
        use_container_width=True,
    )

# Tek bir ilanın tüm detaylarını okuma ve yardımcı dönüştürücüler:
detay = id_ile_ilan_getir(1)
if detay:
    zorunlu_beceriler = yetenekleri_listele(detay["gereken_yetenekler"])
    sertifikalar = yetenekleri_listele(detay["gereken_sertifikalar"])
    diller = dilleri_listele(detay["gereken_diller"])  # İlk örnekte İngilizce B1
```

Metin filtreleri Türkçe büyük ve küçük harf ayrımı yapmaz. Örneğin `istanbul` ile `İstanbul` eşleşir. **Beceri filtresi artık tam terim arar.** Zorunlu ve tercih edilen beceriler virgüllerden ayrılır, kenar boşlukları temizlenir ve küçük harfe dönüştürülür. Teknik adlarda I, İ, ı ve i aynı kabul edilir. `Java` araması yalnızca `JavaScript` olan ilanı getirmez. `R`, `REST API` içinde eşleşmez. `C++`, `C#` ve `.NET` noktalama işaretlerini korur. Bu örnek, filtre fonksiyonunun arayüze nasıl bağlanabileceğini gösterir.

## 3. Eşleştirme Motoru ile Doğrudan Entegrasyon (`database_integration.py`)

`database_integration.load_active_jobs()` fonksiyonu SQLite'taki aktif ilanları okurken `gereken_diller` JSON alanını otomatik olarak eşleştirme motorunun beklediği `list[dict]` formatına çevirir:

```python
from pathlib import Path
from database_integration import load_active_jobs, rank_database_cv

# 1) Tüm aktif ilanlara karşı CV dosyasını sıralama
cv_yolu = Path("ornek_cv.pdf")
sonuclar = rank_database_cv(cv_yolu.name, cv_yolu.read_bytes())

# 2) Yalnızca Streamlit'te filtrelenen ilanlara karşı sıralama yapmak isterseniz:
from job_ranker import rank_cv

filtreli_idler = set(filtrelenmis_df["id"].tolist())
secili_ilanlar = [ilan for ilan in load_active_jobs() if ilan["id"] in filtreli_idler]
filtreli_sonuclar = rank_cv(cv_yolu.name, cv_yolu.read_bytes(), secili_ilanlar)
```

---

## 4. Yeni İlan Ekleme (6 Eşleştirme Kriteri Dahil)

`ilan_ekle` altı isteğe bağlı kriteri doğrular. Bağlantı verilmezse yazma işlemini kendi yönetir. Hazır tabloya ait açık bir `baglanti` verilirse işlemi başlatma, onaylama, geri alma ve bağlantıyı kapatma sorumluluğu çağırandadır.

```python
from database import ilan_ekle

yeni_id = ilan_ekle(
    baslik="Klinik Hemşiresi",
    sirket="Örnek Sağlık Grubu",
    departman="Sağlık",
    lokasyon="İstanbul",
    calisma_sekli="Ofisten",
    deneyim_seviyesi="Junior",
    min_deneyim_yil=1,
    egitim_seviyesi="Lisans",
    kabul_edilen_egitim_bolumleri=["Hemşirelik"],
    kabul_edilen_pozisyonlar=["Hemşire", "Klinik Hemşiresi"],
    min_ilgili_deneyim_ay=12,
    gereken_yetenekler=["Hasta bakımı", "Enfeksiyon kontrolü", "İlaç uygulaması"],
    tercih_edilen_yetenekler=["Triyaj", "Hasta iletişimi"],
    gereken_diller=[{"dil": "İngilizce", "seviye": "B1"}],
    gereken_sertifikalar=["İlk Yardım Sertifikası"],
    kritik_kriterler=["zorunlu_beceriler", "egitim_uyumu", "sertifika_uyumu"],
    aciklama="Yataklı servislerde hasta bakım süreçlerini yürütecek hemşire arıyoruz.",
    maas_araligi="46.000 - 58.000 TL",
)
```

---

## 5. Tablo Sütun Özeti (`is_ilanlari` — 21 Sütun)

| Sütun | Tip | Açıklama |
| :--- | :--- | :--- |
| `id` | `INTEGER` | Otomatik artan birincil anahtar |
| `baslik` | `TEXT` | İş ilanı başlığı |
| `sirket` | `TEXT` | Şirket / kurum adı |
| `departman` | `TEXT` | Sektör / alan (`Yazılım`, `Veri Bilimi`, `Yapay Zeka`, `İş Analizi`, `Siber Güvenlik`, `Mühendislik`, `Sağlık`, `Finans`, `Eğitim`, `Perakende ve Hizmet`, `Teknik`) |
| `lokasyon` | `TEXT` | Şehir (`İstanbul`, `Ankara`, `İzmir`, `Bursa`, `Kocaeli`, `Antalya`) |
| `calisma_sekli` | `TEXT` | `Uzaktan`, `Hibrit`, `Ofisten` |
| `deneyim_seviyesi` | `TEXT` | `Stajyer`, `Junior`, `Mid-Level`, `Senior` |
| `min_deneyim_yil` | `INTEGER` | Genel minimum deneyim yılı |
| `egitim_seviyesi` | `TEXT` | `Lise`, `Ön Lisans`, `Lisans`, `Yüksek Lisans`, `Doktora` veya `Belirtilmedi` / `NULL` |
| `gereken_yetenekler` | `TEXT` | Virgülle ayrılmış zorunlu beceriler |
| `tercih_edilen_yetenekler` | `TEXT` | Virgülle ayrılmış tercih edilen beceriler |
| `aciklama` | `TEXT` | Detaylı iş tanımı |
| `maas_araligi` | `TEXT` | Tahmini maaş bandı |
| `aktif_mi` | `INTEGER` | `1` (aktif) / `0` (pasif) |
| `olusturulma_tarihi` | `TEXT` | Kayıt zamanı |
| `kabul_edilen_egitim_bolumleri` | `TEXT` | Virgülle ayrılmış kabul edilen mezuniyet bölümleri |
| `kabul_edilen_pozisyonlar` | `TEXT` | İlgili mesleki deneyim hesabında kabul edilen unvanlar |
| `min_ilgili_deneyim_ay` | `INTEGER` | İlgili pozisyonlarda aranan minimum deneyim süresi (ay) |
| `gereken_diller` | `TEXT` | JSON listesi (`[{"dil": "İngilizce", "seviye": "B2"}]`) veya `NULL` |
| `gereken_sertifikalar` | `TEXT` | Virgülle ayrılmış zorunlu sertifika/belge/ruhsatlar |
| `kritik_kriterler` | `TEXT` | Mesleki baraj kriterleri (`zorunlu_beceriler`, `egitim_uyumu`, `deneyim_uyumu`, `dil_uyumu`, `sertifika_uyumu`) |

## 6. Test ve tasarım kararları

```bash
python -m pytest -q tests/test_database.py tests/test_veritabani_gecis.py test_database_integration.py
```

[Geçiş testleri](../tests/test_veritabani_gecis.py) geçici dosyalarda çalışır. İlk 20 ilanın altı yeni alanını temiz kurulumla karşılaştırır, aynı adayı iki dosyada değerlendirir ve son ilanda hata olduğunda yapılan değişikliklerin geri alındığını doğrular.

- [SQLite, beceri listeleri ve dil verisi](../docs/adr/DB-001-depolama.md)
- [Geçiş, veri bütünlüğü ve geri alma](../docs/adr/DB-002-gecis.md)
