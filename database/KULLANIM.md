# Veritabanı Modülü Kullanım Rehberi (`database`)

Bu rehber, **Akıllı CV ve İş İlanı Eşleştirme** projesinde çalışan diğer ekip arkadaşlarının (eşleştirme algoritması ve Streamlit arayüzü) SQLite veritabanındaki iş ilanlarına hızlı ve temiz şekilde erişebilmesi için hazırlanmıştır.

---

## 1. Hızlı Başlangıç

Veritabanı dosyası `data/is_ilanlari.db` konumunda hazır olarak bulunur. Sıfırdan oluşturmak veya eksik örnek ilanları eklemek isterseniz proje kök dizininde şu komutu çalıştırabilirsiniz (aynı ilanları tekrar eklemez):

```bash
python -m database.seed_data
```

---

## 2. Tüm İlanları Çekme

### Pandas DataFrame olarak (Streamlit ve analiz için önerilen)

```python
from database import tum_ilanlari_getir

df = tum_ilanlari_getir()  # Varsayılan olarak yalnızca aktif ilanları getirir
print(df.shape)
print(df[["id", "baslik", "sirket", "lokasyon", "gereken_yetenekler"]].head())
```

Pasif ilanları da görmek isterseniz:

```python
tum_df = tum_ilanlari_getir(sadece_aktif=False)
```

### Python sözlük listesi (`list[dict]`) olarak

```python
from database import tum_ilanlari_liste_getir

ilanlar = tum_ilanlari_liste_getir()
for ilan in ilanlar:
    print(ilan["baslik"], "->", ilan["gereken_yetenekler"])
```

---

## 3. Eşleştirme Algoritması İçin Örnek Kullanım

Her ilanın `gereken_yetenekler` ve `tercih_edilen_yetenekler` alanları virgülle ayrılmış metin olarak saklanır. Bunları kolayca Python listesine çevirmek için `yetenekleri_listele` yardımcı fonksiyonunu kullanabilirsiniz:

```python
from database import tum_ilanlari_getir, yetenekleri_listele

df = tum_ilanlari_getir()

for _, ilan in df.iterrows():
    gerekenler = yetenekleri_listele(ilan["gereken_yetenekler"])
    tercihler = yetenekleri_listele(ilan["tercih_edilen_yetenekler"])
    aciklama_metni = ilan["aciklama"]
    # Örnek: PyMuPDF ile CV'den çıkarılan metin/yeteneklerle karşılaştırma yapın
    print(ilan["id"], ilan["baslik"], gerekenler)
```

---

## 4. Streamlit Arayüzü İçin Filtreleme ve Detay Görüntüleme

Yan menüdeki açılır listeleri (selectbox) veritabanındaki gerçek değerlerle otomatik doldurup seçime göre filtreleme yapabilirsiniz:

```python
import streamlit as st
from database import filtre_seceneklerini_getir, id_ile_ilan_getir, ilanlari_filtrele

secenekler = filtre_seceneklerini_getir()

lokasyon = st.sidebar.selectbox("Şehir", ["Tümü"] + secenekler["lokasyonlar"])
calisma_sekli = st.sidebar.selectbox("Çalışma Şekli", ["Tümü"] + secenekler["calisma_sekilleri"])
deneyim = st.sidebar.selectbox("Deneyim Seviyesi", ["Tümü"] + secenekler["deneyim_seviyeleri"])
yetenek = st.sidebar.text_input("Yetenek Ara (örn. Python, SQL, Pandas)")

filtrelenmis_df = ilanlari_filtrele(
    lokasyon=None if lokasyon == "Tümü" else lokasyon,
    calisma_sekli=None if calisma_sekli == "Tümü" else calisma_sekli,
    deneyim_seviyesi=None if deneyim == "Tümü" else deneyim,
    yetenek=yetenek or None,
)

st.dataframe(filtrelenmis_df)

# Tek bir ilanın detayını ID ile çekme
detay = id_ile_ilan_getir(1)
if detay:
    st.subheader(detay["baslik"])
    st.write(detay["aciklama"])
```

> **Not:** `ilanlari_filtrele` Türkçe büyük/küçük harf duyarsız çalışır (`"istanbul"` yazsanız da `"İstanbul"` kayıtlarını bulur). İsteğe bağlı olarak `departman` ve `maks_deneyim_yil` parametreleri de kullanılabilir.

---

## 5. Yeni İlan Ekleme

Arayüzden veya başka bir scriptten yeni iş ilanı eklemek için `ilan_ekle` fonksiyonunu kullanabilirsiniz (`gereken_yetenekler` ister virgüllü metin ister liste olarak verilebilir):

```python
from database import ilan_ekle

yeni_id = ilan_ekle(
    baslik="Junior Veri Mühendisi",
    sirket="Örnek Teknoloji A.Ş.",
    departman="Veri Bilimi",
    lokasyon="İstanbul",
    calisma_sekli="Uzaktan",
    deneyim_seviyesi="Junior",
    min_deneyim_yil=1,
    egitim_seviyesi="Lisans",
    gereken_yetenekler=["Python", "SQL", "Pandas", "Git"],
    tercih_edilen_yetenekler=["Docker", "PostgreSQL"],
    aciklama="Veri akışlarını kuracak ve SQL raporlarını otomatize edecek ekip arkadaşı arıyoruz.",
    maas_araligi="48.000 - 62.000 TL",
)
print("Eklenen ilanın ID'si:", yeni_id)
```

---

## 6. Tablo Sütun Özeti (`is_ilanlari`)

| Sütun | Tip | Açıklama |
| :--- | :--- | :--- |
| `id` | `INTEGER` | Otomatik artan birincil anahtar |
| `baslik` | `TEXT` | İş ilanı başlığı |
| `sirket` | `TEXT` | Şirket adı |
| `departman` | `TEXT` | Alan (`Yazılım`, `Veri Bilimi`, `Yapay Zeka`, `İş Analizi`, `Siber Güvenlik`, `Mühendislik`) |
| `lokasyon` | `TEXT` | Şehir |
| `calisma_sekli` | `TEXT` | `Uzaktan`, `Hibrit`, `Ofisten` |
| `deneyim_seviyesi` | `TEXT` | `Stajyer`, `Junior`, `Mid-Level`, `Senior` |
| `min_deneyim_yil` | `INTEGER` | Minimum deneyim yılı |
| `egitim_seviyesi` | `TEXT` | Eğitim düzeyi |
| `gereken_yetenekler` | `TEXT` | Virgülle ayrılmış zorunlu beceriler |
| `tercih_edilen_yetenekler` | `TEXT` | Virgülle ayrılmış artı puan beceriler |
| `aciklama` | `TEXT` | Detaylı iş tanımı |
| `maas_araligi` | `TEXT` | Tahmini maaş bandı |
| `aktif_mi` | `INTEGER` | `1` (aktif) / `0` (pasif) |
| `olusturulma_tarihi` | `TEXT` | Kayıt zamanı |
