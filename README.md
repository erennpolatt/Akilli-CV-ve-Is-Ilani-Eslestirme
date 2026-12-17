# Akilli-CV-ve-Is-Ilani-Eslestirme

Yapay Zeka Destekli Yazılım Geliştirme dersi kapsamında geliştirilen ekip projesidir. Amaç, adayların özgeçmişlerindeki mesleki bilgileri yapılandırmak ve iş ilanlarının gereksinimleriyle açıklanabilir biçimde karşılaştırmaktır. Sistem yalnızca yazılım sektörüne yönelik değildir; Türkçe ve İngilizce CV'leri desteklemeyi hedefler.

## Proje kapsamı ve durum

Bu dokümantasyon üçüncü ekip üyesinin CV analiz altyapısını ve dördüncü ekip üyesinin eşleştirme motorunu kapsar. İlanların sıralanması, gelişim önerileri ve SQLite ilan deposuna yönelik okuma entegrasyonu geliştirilmiştir. Ayrı veritabanı bileşeni ve kullanıcı arayüzünün ortak dalda nihai entegrasyonu henüz doğrulanmamıştır.

## Kurulum (Windows / PowerShell)

Python ve Git kurulu olmalıdır. Taranmış PDF belgeleri için Tesseract OCR ayrıca kurulmalı, PATH'e eklenmeli ve Türkçe (`tur`) veya İngilizce (`eng`) dil paketi bulunmalıdır.

```powershell
python -m pip install -r requirements-dev.txt
tesseract --version
tesseract --list-langs
python -m pytest -q
```

### Tesseract OCR ve Türkçe Dil Paketi Kurulumu (Windows)

Taranmış PDF'lerin ve Türkçe karakter içeren görsellerin okunabilmesi (OCR) için Tesseract'ın bilgisayarda kurulu olması gerekir:

1. **Tesseract OCR'ı kur:**
   ```powershell
   winget install --id UB-Mannheim.TesseractOCR -e
   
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
    I --> J[Genel eşleştirme ve öneriler]
    K[SQLite aktif ilanları] --> F
    K --> J
    J --> L[Mesleki uygunluk ve ilan sıralaması]
    L --> M[Açıklamalar ve gelişim önerileri]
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

CV analiz bileşeninin önceki test aşamasında 428 test başarılı olmuştur. 15 Aralık 2026 tarihinde CV analizi ve eşleştirme motorunun birlikte bulunduğu çalışma klasöründe 767 otomatik test başarıyla tamamlanmıştır. Testler dosya okuma, OCR, bölüm ayrıştırma, eğitim, deneyim, beceri, dil, sertifika, faaliyet, gizlilik, entegrasyon ve optimizasyon senaryolarını kapsar. Sonuçlar geliştiricinin paylaştığı yerel terminal ve SonarQube çıktılarından alınmıştır; bu belge düzenlenirken testler yeniden çalıştırılmamıştır.

Gerçek modelle gözlemlenen dört örnek (eşik 0.75):

| CV ifadesi | Aranan beceri | Önceki | İyileştirme sonrası |
|---|---|---:|---:|
| Verileri inceleyerek raporlar hazırladım | Veri analizi | 0.6406 | 0.7650 |
| Worked effectively with team members | Takım çalışması | 0.7223 | 0.8164 |
| Hasta bakımı | Hasta teşhisi | Yetersiz kanıt | Yetersiz kanıt |
| Seramik onarımı | Seramik restorasyonu | 0.7781 | 0.7781 |

Bu dört örnek geliştirmede kullanılmıştır; bağımsız doğruluk ölçümü değildir. Otomatik test başarısı da modelin genel doğruluk oranı olarak yorumlanmamalıdır.

## Eşleştirme motoru ve ilan sıralama

| Dosya | Sorumluluk |
|---|---|
| `job_analyzer.py` | İlan bilgilerinin ve gereksinimlerinin ayrıştırılması |
| `qualification_matcher.py` | Eğitim ve mesleki deneyim karşılaştırması |
| `credential_matcher.py` | Dil ve sertifika gereksinimlerinin karşılaştırılması |
| `scoring_engine.py` | Ağırlıklı uyumluluk puanının hesaplanması |
| `recommendation_engine.py` | Eksik beceriler ve gelişim önerileri |
| `matching_engine.py` | Aday ve ilan analizlerinin birleştirilmesi |
| `occupation_matcher.py` | Mesleki uygunluk kriterlerinin değerlendirilmesi |
| `job_ranker.py` | Birden fazla ilanın değerlendirilmesi ve sıralanması |
| `explanation_engine.py` | Eşleşme sonuçlarının açıklanması |
| `database_integration.py` | Aktif SQLite ilanlarının okunması ve eşleştirmeye aktarılması |

### Puanlama yaklaşımı

Beceri, deneyim, eğitim, yabancı dil ve sertifika kriterleri ayrı değerlendirilir. İlanda tanımlanan kriterler üzerinden ağırlıklı genel uyum puanı hesaplanır; uygulanabilir kriterlere göre ağırlıklar yeniden düzenlenir. Birebir eşleşme ile inceleme gerektiren olası eşleşme ayrı tutulur. Mesleki uygunluk ve kritik gereksinimler genel puandan ayrıca değerlendirilir. Yüksek puan tek başına zorunlu mesleki şartların karşılandığı anlamına gelmez.

Sonuçlar işe alım olasılığı değildir. Sistem karar desteği sağlar; nihai karar insan değerlendirmesine aittir.

### SQLite entegrasyonu

`load_active_jobs` aktif ilanları okur. `rank_database_jobs` yapılandırılmış aday profilini, `rank_database_cv` ise CV dosyasını ilanlarla karşılaştırmak için kullanılır. Varsayılan veritabanı yolu `data/is_ilanlari.db` olup farklı bir yol da verilebilir. Bağlantı salt okunur açılır ve işlem sonunda kapatılır. Ayrı veritabanı bileşeninin dosyası entegrasyon sırasında sağlanmalıdır.

```python
from pathlib import Path
from database_integration import rank_database_cv

cv = Path("ornek_cv.docx")
results = rank_database_cv(cv.name, cv.read_bytes(), Path("data/is_ilanlari.db"))
for result in results:
    print(result["ilan"]["baslik"], result["puanlama"]["uyum_yuzdesi"])
```

Örnek kullanım mevcut geliştirme sürecindeki fonksiyon sözleşmesine dayanır; bu belge hazırlanırken örnek yeniden çalıştırılmamıştır. Ayrı veritabanı dalındaki 20 örnek aktif ilanla sıralama denenmiştir. Örnek ilanların ağırlıklı olarak teknoloji alanında olması, bütün meslekler için gerçek veri doğrulaması yapıldığı anlamına gelmez.

## Kalite, güvenlik ve performans sonuçları

15 Aralık 2026 tarihli yerel geliştirme ölçümleri:

| Ölçüm | İlk ölçüm | Son ölçüm |
|---|---:|---:|
| Otomatik test | 710 | 767 |
| SonarQube güvenlik | A | A |
| SonarQube güvenilirlik | C | A |
| SonarQube sürdürülebilirlik | A | A |
| Açık SonarQube bulgusu | 15 | 0 |
| Kod kapsaması (Overall Code) | %93,9 | %93,9 |
| Kod tekrarı | %0,0 | %0,0 |
| Kabul edilerek bırakılan bulgu | 0 | 0 |
| pip-audit bulgu kaydı | 91 | 0 |
| pip check bağımlılık uyumsuzluğu | 0 | 0 |

SonarQube bulguları düzenli ifadelerdeki potansiyel geri izleme maliyetleriyle ilgiliydi. Sekiz analiz modülünde iyileştirme yapıldı; ilk 15 bulgu ikinci analizde 2'ye, üçüncü analizde 0'a düştü. 57 regresyon testi eklendi. Git geçmişi uyarıları commit sonrasında yeniden kontrol edilmelidir. İlk Quality Gate sonucu Passed idi; son Quality Gate durumu ayrıca doğrulanmalıdır.

Paket taraması proje ile sınırlı olmayan yerel Python ortamında yapıldı. Raporda yinelenen kayıtlar bulunduğundan 91 sayısı benzersiz açık sayısı değildir. pip 25.2 -> 26.3.1, Django 5.2.7 -> 5.2.20 ve sqlparse 0.5.3 -> 0.6.1 güncellendi. Ardından `pip check` uyumsuzluk, `pip-audit` bilinen açık raporlamadı; 767 test 24,89 saniyede geçti. Bu üç paket otomatik olarak uygulamanın doğrudan bağımlılığı sayılmamalıdır. Sıfır bulgu tam güvenlik garantisi değildir.

### Kontrollerin tekrarlanması

```powershell
python -m pip check
python -m pip install -r requirements-dev.txt
python -m pip_audit
python -m pytest --cov=. --cov-branch --cov-report=xml:coverage.xml -q
python -m pytest -q --durations=15
```

Yerel SonarQube sunucusu çalışırken ve `SONAR_TOKEN` ortam değişkeni güvenli biçimde ayarlanmışken:

```powershell
pysonar `
  --sonar-host-url=http://localhost:9000 `
  --sonar-project-key=hirematch `
  "-Dsonar.sources=." `
  "-Dsonar.tests=." `
  "-Dsonar.inclusions=**/*.py" `
  "-Dsonar.exclusions=**/test_*.py" `
  "-Dsonar.test.inclusions=**/test_*.py" `
  "-Dsonar.python.coverage.reportPaths=coverage.xml" `
  "-Dsonar.sourceEncoding=UTF-8"
```

Analiz sunucusu ve proje anahtarı yerel kurulum örneğidir. Token, geçici tarama dosyaları ve gerçek CV belgeleri depoya eklenmemelidir. Ölçümler CV analiz ve eşleştirme çalışma klasörüne aittir; ayrı veritabanı testleri ve arayüz bu sonuçlara dahil değildir.

### Performans ölçümü

`pytest --durations=15` çalıştırmasında 767 test 25,13 saniyede geçti. En uzun test çağrısı 19,15 saniye sürdü. Aynı Python oturumunda `data analysis` ve `veri analizi` karşılaştırmasının ilk çağrısı (model yükleme dahil) 11,311 saniye, ikinci çağrısı 0,012 saniye sürdü. İki çağrıda da benzerlik 0,871 olarak ölçüldü. Model önbelleklemesi sonraki çağrılarda yükleme maliyetini azaltır. Bu tek ölçüm bütün CV işleme hızını veya genel performans garantisini göstermez.

## Yapay zekâ destekli geliştirme

ChatGPT; modül tasarımı, kod taslakları, test senaryoları, hata inceleme, regex iyileştirmeleri ve dokümantasyon için kullanıldı. Geliştiriciler yerel ortamda dosyaları uygulayarak test, statik analiz ve paket taraması sonuçlarını kontrol etti. Yapay zekâ önerileri tek başına doğrulama olarak kabul edilmez. Uygulamanın kendi anlamsal analiz modeli ile geliştirme sırasında kullanılan yapay zekâ asistanı farklı bileşenlerdir.

## Teknik borç ve sonraki çalışmalar

| Konu | Öncelik | Planlanan doğrulama |
|---|---|---|
| Bağımlılık sürümleri | Yüksek | Çalışan ortamın doğrudan bağımlılıklarını sabitleme, temiz ortam testi |
| Anlamsal yanlış pozitif/negatifler | Orta | Ayrı etiketli değerlendirme seti, precision/recall/F1 |
| OCR ve karmaşık tasarımlar | Orta | Farklı tarama kalitesi ve düzenlerle test |
| Kişisel veri maskelemesi | Orta | Etiketsiz alanlar ve farklı biçimlerde sızıntı testleri |
| Performans | Orta | İlk/sıcak çağrı ölçüldü; farklı belgelerle tekrarlı uçtan uca süre ve bellek ölçümü yapılmalı |
| Ekip entegrasyonu | Yüksek | Ortak dalda veritabanı ve arayüz ile uçtan uca doğrulama |
| Mesleki uygunluk | Orta | Eksik ilan kriterleri ve farklı sektörlerde bağımsız örneklerle değerlendirme |
| Git ve kalite takibi | Orta | Commit sonrası SonarQube geçmişi ve Quality Gate kontrolü |
| Sertifika doğrulama | Düşük | Belgeyi veren kurumdan doğrulama (mevcut kapsam dışında) |

Mevcut sistemde beceri profili yeniden kullanılmakta, anlamsal adaylar toplu kodlanmakta ve model önbelleğe alınmaktadır. Uçtan uca hızlanma yüzdesi kontrollü önce/sonra ölçümü yapılmadan iddia edilmez.

## Ekip çalışması

Proje GitHub üzerinden özellik dalları, anlamlı commitler ve pull request incelemeleriyle yürütülür. CV analiz bileşeninin giriş/çıkış sözleşmesi, ilan veritabanı, eşleştirme ve arayüz bileşenlerinin entegrasyonuna temel oluşturur. Nihai işe alım kararı insan değerlendirmesine bırakılmalıdır.




## Kod Kalitesi, Test ve Guvenlik Metrikleri
- **SonarCloud Kalite Notu:** Security A (0 acik), Reliability A (0 hata), Maintainability A (0 code smell), Duplications %0.0
- **Otomatik Testler (pytest):** 774/774 test basarili, %98 kod kapsama orani (Test Coverage)
- **Guvenlik Taramasi (pip-audit):** 0 guvenlik acigi (No known vulnerabilities found)

## Yapay Zeka ve NLP Kullanimi
- **Yerel Anlamsal Analiz:** sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 modeli ile Turkce/Ingilizce vektor benzerligi
- **OCR:** Turkce (tur) ve Ingilizce (eng) dil destekli Tesseract OCR entegrasyonu
- **Gelistirme Sureci:** Mimari tasarim, birim test senaryolari ve entegrasyon iyilestirmelerinde uretken yapay zeka araclarindan yararlanilmistir.

## Karsilasilan Zorluklar ve Cozumler
1. **Coklu Ekip Dali ve Bagimlilik Cakismalari:** Farkli dallarda gelistirilen moduller Pull Request is akisiyla birlestirildi, eksik pandas bagimliligi requirements.txt dosyasina eklenerek temiz ortamda dogrulandi.
2. **Taranmis PDF ve Turkce Karakter OCR Dogrulugu:** Tesseract OCR kurulumuna tur.traineddata dil paketi ve TESSDATA_PREFIX yapilandirmasi eklenerek Turkce karakter hatalari giderildi.
3. **Kisisel Verilerin Korunmasi:** privacy_analyzer.py modulu ile analiz oncesinde kisisel veriler maskelendi.
