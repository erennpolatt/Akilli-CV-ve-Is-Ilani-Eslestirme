# HireMatch – Akıllı CV ve İş İlanı Eşleştirme

HireMatch, Yapay Zekâ Destekli Yazılım Geliştirme dersi kapsamında beş kişilik bir ekip tarafından geliştirilen bir karar destek uygulamasıdır. Projenin amacı, adayların özgeçmişlerinde yer alan bilgileri analiz etmek, bu bilgileri iş ilanlarının gereksinimleriyle karşılaştırmak ve adaylara hangi ilanlara daha uygun olduklarını anlaşılır bir biçimde göstermektir.

Sistem yalnızca özgeçmişte geçen kelimeleri aramakla sınırlı değildir. Eğitim, iş deneyimi, teknik ve mesleki beceriler, yabancı diller ve sertifikalar ayrı ayrı değerlendirilir. Birebir beceri eşleşmelerinin yanında yapay zekâ destekli anlamsal karşılaştırmalar da yapılır. Elde edilen sonuçlar uyum puanları, açıklamalar ve gelişim önerileri ile kullanıcıya sunulur.

## 1. Projenin amacı ve kapsamı

İş arama sürecinde bir adayın çok sayıda ilanı tek tek incelemesi ve kendi yeterlilikleriyle karşılaştırması zaman alabilmektedir. Bu projede söz konusu süreci kolaylaştıracak, farklı meslek gruplarına uyarlanabilir bir sistem geliştirilmesi hedeflenmiştir.

Proje kapsamında:

- PDF ve DOCX formatındaki özgeçmişlerin okunması,
- Taranmış PDF belgelerinden OCR ile metin çıkarılması,
- CV bilgilerinin yapılandırılmış bir aday profiline dönüştürülmesi,
- SQLite veritabanında iş ilanlarının ve ilgili gereksinimlerin tutulması,
- Aday ile ilan arasındaki uyumun birden fazla kriter üzerinden hesaplanması,
- İlanların uyum puanına göre sıralanması,
- Tespit edilen, olası ve yetersiz kanıt bulunan becerilerin ayrı gösterilmesi,
- Adayın gelişimine yönelik önerilerin oluşturulması,
- Sonuçların web tabanlı bir kullanıcı arayüzünde sunulması

sağlanmıştır.

Uygulama yalnızca bilişim sektörüne yönelik tasarlanmamıştır. Sağlık, mühendislik, finans, perakende, eğitim ve diğer meslek alanlarından ilanlarla da eşleştirme yapılabilmektedir. Türkçe ve İngilizce özgeçmişlerin işlenmesi hedeflenmiştir.

## 2. Kullanılan teknolojiler

| Teknoloji | Kullanım amacı |
| --- | --- |
| Python | Uygulamanın analiz, eşleştirme ve veri işleme işlemleri |
| Streamlit | Web tabanlı kullanıcı arayüzü ve sonuçların görselleştirilmesi |
| SQLite | İş ilanlarının ve ilan gereksinimlerinin saklanması |
| PyMuPDF | PDF belgelerinden metin çıkarılması |
| python-docx | Word belgelerinin okunması |
| Tesseract OCR | Taranmış belgelerdeki metnin tanınması |
| sentence-transformers | Becerilerin anlamsal benzerliklerinin değerlendirilmesi |
| pandas | Eşleştirme sonuçlarının işlenmesi ve tablo hâlinde sunulması |
| pytest | Otomatik testlerin hazırlanması ve çalıştırılması |
| SonarQube / SonarCloud | Kod kalitesi, güvenlik ve sürdürülebilirlik analizi |
| pip-audit | Python paketlerindeki bilinen güvenlik açıklarının kontrolü |
| Git ve GitHub | Sürüm kontrolü, ekip çalışması ve kodların birleştirilmesi |

## 3. Sistem mimarisi

Uygulama modüler bir yapıda geliştirilmiştir. CV okuma, veri analizi, ilan veritabanı, eşleştirme ve arayüz işlemleri birbirinden ayrılarak kodların geliştirilmesi, test edilmesi ve bakımının yapılması kolaylaştırılmıştır.

```mermaid
flowchart TD
    A[Streamlit: CV yükleme] --> B[PDF / DOCX doğrulama ve metin çıkarma]
    B --> C[Kişisel veri maskeleme]
    C --> D[CV bölümlerinin analizi]
    D --> E[Yapılandırılmış aday profili]
    F[(SQLite iş ilanları)] --> G[İlan gereksinimlerinin okunması]
    E --> H[Birebir ve anlamsal eşleştirme]
    G --> H
    H --> I[Kriter bazlı puanlama ve mesleki uygunluk]
    I --> J[İlanların sıralanması]
    I --> K[Eşleşme açıklamaları ve gelişim önerileri]
    J --> L[Streamlit: sonuçlar, grafikler ve filtreler]
    K --> L
```

### 3.1. Veritabanı ve iş ilanları

İş ilanlarının merkezi bir yapıda tutulması için SQLite kullanılmıştır. İlanlara ait bilgiler ve beceri gereksinimleri, eşleştirme motorunun kullanabileceği şekilde düzenlenmiştir.

Teslim öncesinde kullanılan örnek veri setinde toplam 35 ilan bulunmaktadır. İlanlar farklı sektörler ve deneyim seviyeleri dikkate alınarak hazırlanmıştır. İlan başlığı, şirket, şehir, çalışma şekli ve ilgili mesleki gereksinimler eşleştirme ve filtreleme işlemlerinde kullanılmaktadır.

Aktif ilanların alınması ve eşleştirmeye aktarılması için veritabanı ile analiz bileşenleri arasında bağlantı kurulmuştur. Varsayılan veritabanı yolu `data/is_ilanlari.db` olarak belirlenmiştir. Eşleştirme motorunun okuma bağlantısı salt okunur olarak açılmakta ve işlem tamamlandıktan sonra kapatılmaktadır.

İlanlar, uygulamanın çalışma mantığını göstermek amacıyla kullanılan örnek verilerdir. Gerçek zamanlı iş ilanı toplama veya güncel ilanların doğrulanması bu sürümün kapsamında değildir.

### 3.2. CV okuma ve bilgi çıkarımı

Kullanıcının yüklediği CV öncelikle dosya türü ve içerik açısından kontrol edilir. PDF ve DOCX belgelerindeki metinler çıkarılır. Metin katmanı bulunmayan taranmış PDF'ler için Tesseract OCR kullanılır.

Çıkarılan metin içerisinden aşağıdaki bilgiler belirlenir:

- Eğitim düzeyi, eğitim kurumu, bölüm ve mezuniyet durumu
- İş deneyimleri, stajlar ve deneyim süreleri
- Teknik, mesleki ve kişisel beceriler
- Yabancı diller ve dil seviyeleri
- Sertifikalar, kurslar ve yeterlilikler
- Projeler, gönüllülük ve diğer faaliyetler

Bilgiler ayrı analiz modülleri tarafından işlenerek ortak bir aday profili oluşturulur. Bu yapı sayesinde eşleştirme sırasında her ilan için gerekli bilgiler kullanılabilir.

### 3.3. Yapay zekâ destekli beceri analizi

Becerilerin CV içerisinde her zaman ilanlarda kullanıldığı biçimde yazılmaması nedeniyle yalnızca kelime eşleşmesi yeterli olmamaktadır. Bu nedenle projede kural tabanlı ve anlamsal yöntemler birlikte kullanılmıştır.

İlk olarak CV içerisindeki doğrudan beceri ifadeleri değerlendirilir. Ardından eş anlamlı veya benzer ifadeler incelenir. Gerekli durumlarda `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` modeli ile anlamsal benzerlik hesaplanır. Varsayılan anlamsal benzerlik eşiği 0,75'tir.

Beceriler sonuçlarda üç gruba ayrılır:

| Durum | Açıklama |
| --- | --- |
| Tespit edilen / eşleşen | CV içerisinde eşleşmeyi destekleyen doğrudan kanıt bulunmuştur. |
| Olası eşleşme | İlgili beceriye yakın bir ifade bulunmuştur ancak ek değerlendirme gerekebilir. |
| Yetersiz kanıt / eksik | CV içerisinde beceriyi destekleyecek yeterli bilgi bulunamamıştır. |

Olumsuz ifadeler, gelecekte öğrenilmesi planlanan beceriler ve referans metinleri gibi yanıltıcı olabilecek ifadeler için çeşitli kontroller uygulanmıştır. Bununla birlikte anlamsal benzerlik her zaman mesleki yeterliliğin kanıtı olarak değerlendirilemez.

Model ilk kullanımda, önbellekte bulunmuyorsa indirilir. Sonraki analizlerde yerel olarak çalışır ve ücretli bir harici CV analiz servisine ihtiyaç duymaz.

### 3.4. Eşleştirme ve puanlama motoru

Eşleştirme motoru, CV analizinden elde edilen aday profilini veritabanındaki iş ilanlarının kriterleriyle karşılaştırır.

Değerlendirmede ilan özelinde şu kriterler dikkate alınır:

- Zorunlu beceriler
- Tercih edilen beceriler
- Profesyonel deneyim
- Eğitim seviyesi
- Yabancı dil
- Sertifikalar ve mesleki gereksinimler

Her ilanda aynı kriterler bulunmayabileceğinden puanlama, değerlendirilebilir kriterlere göre belirlenecek ağırlıklar üzerinden yapılır. Kesin ve olası eşleşmeler birbirinden ayrılır. Mesleki şartların karşılanması ise genel uyum puanının yanında ayrıca değerlendirilir.

Sonuç olarak ilanlara ait uyum puanı, kriter bazında kazanılan ve kaybedilen puanlar, varsa belirsiz kriterler için puan aralığı ve ilan sıralaması oluşturulur. Böylece kullanıcı yalnızca bir yüzde değil, sonucun hangi bilgilere dayandığını da inceleyebilir.

### 3.5. Kullanıcı arayüzü ve gelişim önerileri

Uygulamanın kullanıcı arayüzü Streamlit ile geliştirilmiştir. Kullanıcı CV dosyasını yükledikten sonra eşleştirme işlemini başlatabilir ve sonuçları tek bir ekran üzerinden inceleyebilir.

Arayüz üç temel sonuç bölümü içermektedir:

- **Genel Sıralama:** Toplam ilan sayısı, filtrelenen ilan sayısı, en yüksek ve ortalama uyum puanı, ilk on ilanın karşılaştırmalı grafiği ve tüm eşleşme tablosu.
- **İlan Detayı ve Beceriler:** Seçilen ilanın bilgileri, uyum yüzdesi, kriter bazlı puan dağılımı, zorunlu ve tercih edilen beceriler, eşleşme kanıtları ve manuel inceleme gerektiren maddeler.
- **Gelişim Önerileri:** Adayın güçlü yönleri, kanıtı yetersiz olan beceriler, netleştirilmesi gereken bilgiler ve öncelikli gelişim alanları.

Kullanıcılar ilan veya şirket adına, şehre, çalışma şekline ve minimum uyum puanına göre sonuçları filtreleyebilir. Öneriler ise adayın CV'sinde mevcut olan bir becerinin daha açık belirtilmesi veya eksik görülen bir alanda gelişim sağlanması gibi ihtiyaçlara göre oluşturulur.

## 4. Temel proje dosyaları

### CV analiz bileşeni

| Dosya | Görevi |
| --- | --- |
| `cv_reader.py` | PDF ve DOCX doğrulama, belge okuma ve metin çıkarımı |
| `ocr_reader.py` | Taranmış belgeler için Türkçe ve İngilizce OCR |
| `cv_sections.py` | CV bölümlerinin ayrıştırılması |
| `education_analyzer.py` | Eğitim kayıtlarının ve eğitim durumunun analizi |
| `experience_analyzer.py` | Deneyim kayıtlarının ve sürelerinin analizi |
| `skill_analyzer.py` | Beceri çıkarımı ve beceri kanıtlarının değerlendirilmesi |
| `semantic_analyzer.py` | Anlamsal benzerlik ve model tabanlı karşılaştırma |
| `language_analyzer.py` | Yabancı dil ve seviye bilgilerinin analizi |
| `certificate_analyzer.py` | Sertifika ve yeterlilik bilgilerinin analizi |
| `activity_analyzer.py` | Proje, gönüllülük ve faaliyet kayıtlarının analizi |
| `privacy_analyzer.py` | Kişisel verilerin belirli kurallarla maskelenmesi |
| `cv_analyzer.py` | CV analiz modüllerinin ortak bir yapıda birleştirilmesi |

### İlan eşleştirme, veritabanı ve arayüz bileşenleri

| Dosya / dizin | Görevi |
| --- | --- |
| `data/is_ilanlari.db` | SQLite iş ilanı veritabanı |
| `database_integration.py` | Aktif ilanların okunması ve eşleştirme sistemine aktarılması |
| `job_analyzer.py` | İlan bilgilerinin ve kriterlerinin ayrıştırılması |
| `qualification_matcher.py` | Eğitim ve deneyim gereksinimlerinin karşılaştırılması |
| `credential_matcher.py` | Dil ve sertifika gereksinimlerinin karşılaştırılması |
| `occupation_matcher.py` | Mesleki uygunluk kriterlerinin değerlendirilmesi |
| `scoring_engine.py` | Ağırlıklı uyum puanının hesaplanması |
| `matching_engine.py` | Aday ve ilan bilgilerinin karşılaştırılması |
| `job_ranker.py` | İlanların değerlendirilmesi ve sıralanması |
| `explanation_engine.py` | Eşleştirme sonuçlarının açıklanması |
| `recommendation_engine.py` | Gelişim önerilerinin oluşturulması |
| `app.py` | Streamlit kullanıcı arayüzü |
| `requirements.txt` | Uygulamanın Python bağımlılıkları |
| `requirements-dev.txt` | Geliştirme ve test bağımlılıkları |
| `test_*.py` | Otomatik test dosyaları |

Tablolar, projenin temel çalışma bileşenlerini göstermektedir; depodaki tüm yardımcı dosyaların listesi değildir.

## 5. Kurulum ve çalıştırma (Windows / PowerShell)

Bilgisayarda Python ve Git kurulu olmalıdır. Projenin geliştirme ortamında Python 3.14 kullanılmıştır.

### 5.1. Projeyi indirme

```powershell
git clone https://github.com/erennpolatt/Akilli-CV-ve-Is-Ilani-Eslestirme.git
cd Akilli-CV-ve-Is-Ilani-Eslestirme
```

### 5.2. Gerekli Python paketlerini yükleme

Paketlerin diğer projelerden bağımsız yönetilebilmesi için sanal ortam kullanılması önerilir.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 5.3. OCR kurulumu

Taranmış PDF belgelerinin okunabilmesi için Tesseract OCR ayrıca kurulmalıdır.

```powershell
winget install --id UB-Mannheim.TesseractOCR -e
```

Tesseract'ın PATH ortam değişkeninde erişilebilir olması ve Türkçe (`tur`) ile İngilizce (`eng`) dil paketlerinin gerekli analizler için kurulu olması gerekir. Kurulum aşağıdaki komutlarla kontrol edilebilir:

```powershell
tesseract --version
tesseract --list-langs
```

Dil paketlerinin bulunmaması durumunda ilgili dil dosyaları Tesseract'ın `tessdata` dizinine eklenmeli ve gerekiyorsa `TESSDATA_PREFIX` doğru dizine göre ayarlanmalıdır.

### 5.4. Uygulamayı başlatma

Projenin ana dizininde aşağıdaki komut çalıştırılır:

```powershell
python -m streamlit run app.py
```

Uygulama varsayılan olarak tarayıcıda `http://localhost:8501` adresinden açılır. İlk anlamsal analizde model indirme ve yükleme işlemleri nedeniyle bekleme süresi diğer analizlere göre daha uzun olabilir.

## 6. Uygulamanın kullanımı

1. PDF veya DOCX formatında bir CV dosyası seçilir.
2. **Eşleştir** butonuna basılarak analiz başlatılır.
3. Genel sıralama ekranından adaya en uygun ilanlar incelenir.
4. İstenilen ilan seçilerek kriterlere göre hesaplanan puanlar ve beceri eşleşmeleri görüntülenir.
5. Belirsiz veya eksik bilgilerin bulunduğu alanlar kontrol edilir.
6. Gelişim önerileri değerlendirilir ve gerekirse ilan filtreleri uygulanır.

## 7. Örnek uygulama sonuçları

Teslim öncesi uygulama, farklı mesleki profillere sahip dört kurgusal CV ile yerel ortamda denenmiştir. Amaç, sistemin yalnızca bir alana uygun CV'leri değil, farklı meslek gruplarını ve sınırlı yeterliliğe sahip aday profillerini de ayırt edebilmesini incelemektir.

| Test profili | İlk sırada yer alan ilan | En yüksek uyum | Ortalama uyum |
| --- | --- | ---: | ---: |
| Veri analisti | Junior Veri Analisti | %81,58 | %46,80 |
| Hemşire | Klinik Servis Hemşiresi | %80,70 | %41,86 |
| Perakende çalışanı | Mağaza Satış Danışmanı | %71,93 | %22,33 |
| Sınırlı veri analitiği becerisine sahip aday | Mühendislik Veri Analitiği Stajyeri | %29,74 | %6,01 |

Örneklerde ilgili meslek alanlarındaki ilanların üst sıralarda yer aldığı, sınırlı yeterliliğe sahip profilde ise uyum puanlarının daha düşük olduğu gözlemlenmiştir. Testlerde grafikler, detay ekranı, beceri sınıflandırması ve gelişim önerileri de görüntülenmiştir.

Bu değerler uygulamanın ürettiği örnek uyum puanlarıdır. Dört CV ile yapılan denemeler bağımsız bir doğruluk araştırması veya işe alım başarısı ölçümü değildir.

## 8. Testler ve kod kalitesi

Geliştirme sürecinde yalnızca uygulamanın çalışması değil, bileşenlerin farklı senaryolarda beklenen davranışları gösterebilmesi de dikkate alınmıştır. Dosya okuma, OCR, bölüm ayrıştırma, eğitim, deneyim, beceri, dil, sertifika, kişisel veri maskeleme ve eşleştirme gibi işlemler için otomatik testler hazırlanmıştır.

Test ortamını kurmak ve testleri çalıştırmak için:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Kod kapsaması ve bağımlılık kontrollerini tekrarlamak için:

```powershell
python -m pytest --cov=. --cov-branch --cov-report=xml:coverage.xml -q
python -m pip check
python -m pip_audit
```

Projenin önceki geliştirme aşamasında, 15 Aralık 2026 tarihinde CV analizi ve eşleştirme bileşenlerinin birlikte bulunduğu yerel çalışma ortamında 767 otomatik test başarıyla tamamlanmıştır. Daha sonraki proje dokümantasyonunda bildirilen kalite sonuçları aşağıdaki gibidir:

| Metrik | Bildirilen sonuç |
| --- | --- |
| Başarılı otomatik testler | 774 / 774 |
| Kod kapsama oranı | %98 |
| SonarCloud güvenlik derecesi | A |
| SonarCloud güvenilirlik derecesi | A |
| SonarCloud sürdürülebilirlik derecesi | A |
| Kod tekrarı | %0 |
| pip-audit güvenlik bulgusu | 0 |

Bu tabloda mevcut proje kayıtlarındaki sonuçlar kullanılmıştır. Ölçümler ilgili analiz ortamı, tarih ve kapsama bağlıdır; tüm olası kullanım senaryolarında hatasızlık veya tam güvenlik garantisi anlamına gelmez. Otomatik testlerin başarılı olması da eşleştirme modelinin genel doğruluk oranı olarak değerlendirilmemelidir.

## 9. Veri gizliliği ve güvenlik

CV'lerin kişisel bilgiler içerebilmesi nedeniyle dosya işleme sürecinde bazı koruyucu önlemler uygulanmıştır:

- PDF ve DOCX dosyaları için uzantı ve içerik doğrulaması yapılır.
- Dosya boyutu 10 MiB, PDF sayfa sayısı 50 ile sınırlandırılır.
- OCR işlemlerinde işlem sayısı, görsel boyutu ve zaman aşımı kontrolleri uygulanır.
- DOCX belgelerinde açılmış içerik boyutu ve metin uzunluğu sınırları kullanılır.
- Telefon, e-posta ve belirli etiketli kişisel bilgiler analiz öncesinde maskelenir.
- Dosya adı işlenirken dizin yolu yerine temel dosya adı kullanılır.

Bu önlemler tam anonimleştirme veya mevzuata eksiksiz uyum garantisi vermez. Etiketsiz isimler, serbest biçimli adresler ve farklı yazılmış kişisel bilgiler tespit edilemeyebilir. Gerçek adayların CV belgeleri, ham analiz çıktıları ve kişisel bilgileri GitHub deposuna eklenmemelidir. Erişim anahtarları ve benzeri gizli bilgiler de sürüm kontrolü dışında tutulmalıdır.

## 10. Geliştirme sürecinde karşılaşılan zorluklar

| Karşılaşılan durum | Uygulanan yaklaşım |
| --- | --- |
| Farklı CV tasarımlarının okunması | PDF, Word tablosu, çok sütunlu metin ve taranmış belge senaryolarının ayrı işlenmesi |
| Türkçe karakterlerin OCR sırasında hatalı okunması | Türkçe dil paketi ve Tesseract yapılandırmasının düzenlenmesi |
| Aynı becerinin farklı ifadelerle yazılması | Eş anlamlı ifadeler ile anlamsal benzerlik yöntemlerinin birlikte kullanılması |
| İlanların farklı kriterlere sahip olması | İlan özelinde değerlendirilebilir kriterlere göre ağırlıklı puanlama yapılması |
| Modelin ilk kullanımda yüklenme süresi | Model önbelleklemesi ve tekrar kullanılabilen beceri profili |
| Farklı dallarda geliştirilen kodların birlikte çalışması | Pull request yoluyla birleştirme, bağımlılık kontrolleri ve entegrasyon testleri |
| Kişisel bilgilerin analiz çıktısına yansıması | Kural tabanlı kişisel veri maskeleme ve dosya sınırları |

## 11. Yapay zekânın geliştirme sürecindeki kullanımı

Projenin geliştirilmesi sırasında üretken yapay zekâ araçlarından modül tasarımı, kod taslakları, test senaryoları, hataların incelenmesi, düzenli ifadelerin iyileştirilmesi ve dokümantasyon oluşturulması gibi konularda yararlanılmıştır.

Ekip üyeleri oluşturulan önerileri kendi geliştirme ortamlarında uygulamış, çıktıları incelemiş ve gerekli düzenlemeleri yapmıştır. Kodların çalışması otomatik testler, yerel uygulama denemeleri ve kod kalitesi kontrolleri ile değerlendirilmiştir.

Geliştirme sürecinde kullanılan yapay zekâ asistanları ile uygulamanın içerisinde becerileri karşılaştırmak için kullanılan anlamsal analiz modeli birbirinden farklıdır.

## 12. Ekip üyeleri ve görev dağılımı

Proje, Siyah Takım bünyesinde beş ekip üyesinin farklı sorumluluklar üstlenmesiyle geliştirilmiştir.

| Ekip üyesi | Temel sorumluluk ve katkı |
| --- | --- |
| [Hıfsı Eren Polat](https://github.com/erennpolatt) | Proje koordinasyonu, GitHub depo yönetimi, ekip dallarının birleştirilmesi, nihai entegrasyon ve genel kalite kontrolleri |
| [Muhammed Emin Aydın](https://github.com/meminay) | SQLite veritabanı tasarımı, iş ilanlarının ve gereksinimlerinin hazırlanması, veri erişim işlemleri |
| [Mertcan Çekiç](https://github.com/mertcancekic) | CV okuma, OCR, eğitim ve deneyim analizi, dinamik beceri çıkarımı, anlamsal analiz, dil, sertifika, faaliyet ve gizlilik modülleri ile ilgili testler |
| [Muhammed Emin Bekereci](https://github.com/minclaw) | İlan analizi, aday-ilan eşleştirme motoru, ağırlıklı puanlama, mesleki uygunluk, ilan sıralaması, açıklamalar ve gelişim önerileri ile ilgili testler |
| [Nida Nur Karpınar](https://github.com/karpinarnidanur-oss) | Streamlit kullanıcı arayüzü, CV yükleme ekranı, ilan filtreleri, sonuç tabloları, grafikler ve detay ekranlarının oluşturulması |

Ekip üyeleri kendi sorumluluk alanlarına ait geliştirmeleri ayrı Git dallarında yürütmüş, tamamlanan çalışmalar pull request üzerinden ortak ana dala aktarılmıştır. Modüllerin birbirleriyle uyumlu çalışabilmesi için entegrasyon sürecinde ekip olarak düzenlemeler yapılmıştır. Bireysel katkılar GitHub commit ve pull request geçmişinden de incelenebilir.

## 13. Mevcut sınırlılıklar ve geliştirme planı

Proje, ders kapsamında işlevsel bir karar destek prototipi olarak geliştirilmiştir. Mevcut sürümde temel iş akışı çalışmakla birlikte ileride iyileştirilebilecek bazı alanlar bulunmaktadır:

- Örnek ilan sayısının ve sektör çeşitliliğinin artırılması.
- Anlamsal eşleşmelerdeki yanlış pozitif ve yanlış negatif sonuçların bağımsız, etiketlenmiş bir veri seti ile ölçülmesi.
- Farklı CV tasarımları, tarama kaliteleri ve ifade biçimleri için analizlerin daha kapsamlı test edilmesi.
- Zorunlu mesleki yeterliliklerin, sertifikaların ve ilgili eğitim alanlarının daha ayrıntılı değerlendirilmesi.
- Mesleki açıdan ilgisiz ilanlarda puanlamanın daha iyi ayırt edici hâle getirilmesi.
- Kişisel veri maskelemesinin ve dosya güvenliği kontrollerinin genişletilmesi.
- Temiz kurulum, uçtan uca test, performans ve kullanıcı deneyimi çalışmalarının çeşitlendirilmesi.

Uyum yüzdesi, adayın işe alınma olasılığını veya mesleki yeterliliğinin kesin olarak doğrulandığını göstermez. Sistem, CV ve ilan bilgilerinden hareketle bir değerlendirme sunar; nihai karar insan incelemesine aittir.

## 14. Sonuç

Bu proje ile CV analizi, yapay zekâ destekli beceri karşılaştırması, iş ilanı veritabanı, ağırlıklı eşleştirme ve web tabanlı kullanıcı arayüzü tek bir uygulamada bir araya getirilmiştir.

Geliştirme sürecinde modüler yazılım tasarımı, takım hâlinde sürüm kontrolü, veritabanı yönetimi, yapay zekâ destekli geliştirme, otomatik test ve kod kalitesi kontrolleri konularında uygulamalı deneyim kazanılmıştır. Ortaya çıkan uygulama, adayların ilanlar arasındaki uyumu karşılaştırabilmesini ve hangi alanlarda gelişim sağlayabileceklerini daha açık biçimde görebilmesini amaçlamaktadır.

## Yararlanılan teknik kaynaklar

- [Python](https://docs.python.org/3/)
- [Streamlit](https://docs.streamlit.io/)
- [SQLite](https://www.sqlite.org/docs.html)
- [PyMuPDF](https://pymupdf.readthedocs.io/)
- [python-docx](https://python-docx.readthedocs.io/)
- [Tesseract OCR](https://tesseract-ocr.github.io/)
- [Sentence Transformers](https://www.sbert.net/)
- [Kullanılan çok dilli anlamsal model](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)
- [pytest](https://docs.pytest.org/)
- [GitHub Docs](https://docs.github.com/)
