# Akilli-CV-ve-Is-Ilani-Eslestirme

Yapay Zeka Destekli Yazılım Geliştirme dersi kapsamında geliştirilen ekip projesidir. Amaç, adayların özgeçmişlerindeki mesleki bilgileri yapılandırmak ve iş ilanlarının gereksinimleriyle açıklanabilir biçimde karşılaştırmaktır. Sistem yalnızca yazılım sektörüne yönelik değildir; Türkçe ve İngilizce CV'leri desteklemeyi hedefler.

## Proje kapsamı ve durum

Bu dokümantasyon üçüncü ekip üyesinin CV analiz modülünü kapsamaktadır. SQLite ilan deposu, ağırlıklı genel uyumluluk puanı, gelişim önerileri ve kullanıcı arayüzü ekip projesinin diğer bileşenleridir; bu aşamada tamamlandıkları iddia edilmemektedir.

## Kurulum (Windows / PowerShell)

Python ve Git kurulu olmalıdır. Taranmış PDF belgeleri için Tesseract OCR ayrıca kurulmalı, PATH'e eklenmeli ve Türkçe (`tur`) veya İngilizce (`eng`) dil paketi bulunmalıdır.

```powershell
python -m pip install -r requirements.txt
tesseract --version
tesseract --list-langs
python -m pytest -q
```

Geliştirme ortamında Python 3.14 kullanılmıştır. Bağımlılıkların kesin sürümleri çalışan ortamdan doğrulanmalıdır. Anlamsal analiz modeli `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` ilk kullanımda indirilir (önbellekte yoksa internet gerekir). Sonraki analizler yerel modelle yapılır; ücretli bir harici CV analiz API'si kullanılmaz.

## Modüller

| Dosya | Sorumluluk |
|---|---|
| `cv_reader.py` | PDF/DOCX doğrulama ve metin çıkarma; çok sütunlu PDF, Word tabloları ve karma PDF içeriği |
| `ocr_reader.py` | Tesseract ile Türkçe/İngilizce görüntü metni çıkarma |
| `cv_sections.py` | CV bölümlerini bağlama göre ayrıştırma |
| `education_analyzer.py` | Eğitim düzeyi, kurum, bölüm, tarih ve durum |
| `experience_analyzer.py` | İş, staj ve gönüllülük kayıtları; süre ve çakışan dönem analizi |
| `skill_analyzer.py` | Açık ve bağlamsal beceri çıkarımı, sınırlı eş anlamlı sözlüğü, kanıtlar ve ifade dönüşümleri |
| `semantic_analyzer.py` | Yerel model, kosinüs benzerliği, kanıt filtreleme ve toplu vektör üretimi |
| `language_analyzer.py` | Dil, seviye ve sınav bilgileri |
| `certificate_analyzer.py` | Sertifika, kurs ve mesleki yeterlilik kayıtları |
| `activity_analyzer.py` | Proje, gönüllülük, başarı, yayın ve topluluk faaliyetleri |
| `privacy_analyzer.py` | Kural tabanlı kişisel veri maskeleme ve dosya adı normalizasyonu |
| `cv_analyzer.py` | Modülleri birleştiren ana analiz fonksiyonu |

## Sistem mimarisi

```mermaid
flowchart TD
    A[PDF veya DOCX] --> B[Dosya doğrulama ve metin çıkarma]
    B --> C[Kişisel veri maskeleme]
    C --> D[Bölüm ayrıştırma ve bilgi çıkarımı]
    D --> E[Yapılandırılmış aday profili]
    F[İlanın gerekli becerileri] --> G[Hibrit beceri analizi]
    E --> G
    G --> H[Birebir, olası ve yetersiz kanıt]
    E --> I[Analiz çıktısı]
    H --> I
    I -. Sonraki aşama .-> J[Genel eşleştirme ve öneriler]
```

## Kullanım ve entegrasyon

Ana giriş noktası `analyze_cv(file_name, file_data, required_skills)` fonksiyonudur. Dosya içeriği `bytes`, gerekli beceriler ise metinlerden oluşan bir liste olarak iletilir. İlan olmadan profil çıkarmak için boş liste kullanılabilir.

```python
from pathlib import Path
from cv_analyzer import analyze_cv

path = Path("ornek_cv.docx")
result = analyze_cv(path.name, path.read_bytes(), ["Python", "SQL", "Excel"])
print(result["tespit_edilen_beceriler"])
print(result["olasi_beceriler"])
print(result["eksik_beceriler"])
```

| Çıktı anahtarları | Açıklama |
|---|---|
| `dosya_adi`, `cv_metni`, `bolumler` | Dosya adı, maskelenmiş metin ve bölümler |
| `egitim`, `egitim_detaylari` | Eğitim düzeyleri ve yapılandırılmış kayıtlar |
| `deneyim`, `deneyim_detaylari`, `deneyim_ozeti` | Deneyim kayıtları ve süre özeti |
| `yabanci_diller`, `yabanci_dil_detaylari` | Dil ve sınav kayıtları |
| `sertifikalar`, `sertifika_detaylari` | Belge bilgileri |
| `faaliyet_detaylari` | Proje ve diğer faaliyetler |
| `beceri_profili`, `toplam_profil_becerisi` | Dinamik beceri profili ve sayısı |
| `tespit_edilen_beceriler`, `olasi_beceriler`, `eksik_beceriler` | İlanın beceri gereksinimlerine ilişkin üç sonuç grubu |
| `anlamsal_analiz` | Beceri bazında yöntem, durum, kanıt ve varsa benzerlik |
| `toplam_tespit_edilen_beceri` | Birebir eşleşme sayısı |

Hibrit analiz önce birebir metin kanıtını, sonra eş anlamlı beceri profilini, son olarak anlamsal benzerliği kullanır. Varsayılan anlamsal eşik 0.75'tir. Olumsuz, planlanan veya referans bölümündeki ifadeler için filtreler uygulanır. Anlamsal eşleşmeler inceleme gerektiren adaylardır; benzerlik puanı işe alınma olasılığı veya genel CV uyumluluk puanı değildir. Yetersiz kanıt, becerinin kişide kesinlikle bulunmadığını göstermez.

## Gizlilik ve güvenlik

- PDF/DOCX uzantısı ve içerik kontrolleri, 10 MiB dosya sınırı, 50 PDF sayfası sınırı.
- OCR için belge başına 20 işlem, işlem başına 20 milyon piksel ve Tesseract çağrısı başına 15 saniye zaman aşımı.
- DOCX paketinde 1000 giriş, toplam 64 MiB açılmış içerik, giriş başına 16 MiB ve metinde 500.000 karakter sınırı.
- Telefon, e-posta ve belirli etiketli kişisel alanlar için analiz öncesi maskeleme. Dosya adı yalnızca temel ada indirgenir.
- Maskeleme tam anonimleştirme değildir. Etiketsiz adlar, dosya adları ve serbest biçimli adresler kişisel bilgi içerebilir. Gerçek CV'leri, ham analiz çıktılarını ve kimlik bilgilerini GitHub'a veya loglara eklemeyin.
- Bu kontroller antivirüs, işlem izolasyonu veya mevzuata tam uyumluluk garantisi değildir.

## Testler ve doğrulama

```powershell
python -m pytest -q
```

Geliştiricinin yerel bildirimine göre son otomatik test sayısı 428'dir. Testler dosya okuma, OCR, bölüm ayrıştırma, eğitim, deneyim, beceri, dil, sertifika, faaliyet, gizlilik, entegrasyon ve optimizasyon senaryolarını kapsar. Bu README güncellemesi sırasında tüm testler yeniden çalıştırılmamıştır.

Gerçek modelle gözlemlenen dört örnek (eşik 0.75):

| CV ifadesi | Aranan beceri | Önceki | İyileştirme sonrası |
|---|---|---:|---:|
| Verileri inceleyerek raporlar hazırladım | Veri analizi | 0.6406 | 0.7650 |
| Worked effectively with team members | Takım çalışması | 0.7223 | 0.8164 |
| Hasta bakımı | Hasta teşhisi | Yetersiz kanıt | Yetersiz kanıt |
| Seramik onarımı | Seramik restorasyonu | 0.7781 | 0.7781 |

Bu dört örnek geliştirmede kullanılmıştır; bağımsız doğruluk ölçümü değildir. Otomatik test başarısı da modelin genel doğruluk oranı olarak yorumlanmamalıdır.

## Teknik borç ve sonraki çalışmalar

| Konu | Öncelik | Planlanan doğrulama |
|---|---|---|
| Bağımlılık sürümleri | Yüksek | Çalışan ortamın doğrudan bağımlılıklarını sabitleme, temiz ortam testi |
| Anlamsal yanlış pozitif/negatifler | Orta | Ayrı etiketli değerlendirme seti, precision/recall/F1 |
| OCR ve karmaşık tasarımlar | Orta | Farklı tarama kalitesi ve düzenlerle test |
| Kişisel veri maskelemesi | Orta | Etiketsiz alanlar ve farklı biçimlerde sızıntı testleri |
| Performans | Orta | Aynı cihaz ve belgelerle soğuk/sıcak model süresi ve bellek ölçümü |
| Sertifika doğrulama | Düşük | Belgeyi veren kurumdan doğrulama (mevcut kapsam dışında) |

Mevcut sistemde beceri profili yeniden kullanılmakta, anlamsal adaylar toplu kodlanmakta ve model önbelleğe alınmaktadır. Uçtan uca hızlanma yüzdesi kontrollü önce/sonra ölçümü yapılmadan iddia edilmez.

## Ekip çalışması

Proje GitHub üzerinden özellik dalları, anlamlı commitler ve pull request incelemeleriyle yürütülür. CV analiz bileşeninin giriş/çıkış sözleşmesi, ilan veritabanı, eşleştirme ve arayüz bileşenlerinin entegrasyonuna temel oluşturur. Nihai işe alım kararı insan değerlendirmesine bırakılmalıdır.
