# DB-001 · İş ilanlarının SQLite'ta saklanması

**Durum** · Mevcut uygulamayı açıklayan taslak. Ekip incelemesi bekliyor.

## Bağlam

Streamlit ve eşleştirme motoru aynı 35 örneği okuyor. Dosyanın çevrimdışı açılabilmesi ve verinin DB Browser'da incelenebilmesi demoyu kolaylaştırıyor. CV içeriği ilan tablosuna yazılmıyor.

## Karar ve gerekçe

Tek bir SQLite dosyasındaki `is_ilanlari` tablosunu koruyoruz. Python'un `sqlite3` modülüyle ayrı bir sunucu yönetmeden işlem ve bütünlük denetimi sağlanıyor. PostgreSQL çok sayıda eşzamanlı yazıcı ve merkezi kullanıcı yönetimi gerektiren bir sürüm için aday. Salt JSON dosyasıyla dağıtım da kolay olurdu, fakat tablo kısıtları ve işlemlerin geri alınması için ek uygulama kodu gerekirdi.

Dil ve seviye birlikte anlamlıdır. `gereken_diller` bu yüzden JSON sözlüklerinin listesi olarak saklanır. Örneğin İngilizce B1 ve Almanca A2 birlikte girildiğinde her seviye doğru dil ile kalır. `ilan_ekle` değerleri doğrular. `load_active_jobs` metni listeye dönüştürür. Doğrudan SQL ile yazan araçlar Python'daki dil doğrulamasını atlayabilir.

## Sonuç ve sınırlar

Beceriler virgülle ayrılmış iki alanda saklanır. `BECERI_VAR` her satırdaki becerileri inceleyerek tam adı arar. Bu seçim mevcut veri biçimini ve zorunlu / tercih edilen ayrımını korur. Terim içinde virgül desteklenmez. SQLite fonksiyonu proje bağlantısında kayıtlıdır.

Çok sayıda ilanda beceri sorguları yavaşlarsa önce temsili veriyle süre ölçülmeli. Alternatif yapı `beceriler(id, ad)` ve `ilan_becerileri(ilan_id, beceri_id, tur)` tablolarıdır. Bu yapı beceri kimliğine göre indeksli aramayı ve tekil ad yönetimini kolaylaştırır. Karşılığında yazma, sorgu ve geçiş kodu büyür. Benzer bir ihtiyaç dil seviyesine göre filtreleme için oluşursa `ilan_dilleri` tablosu değerlendirilebilir.

**Kanıt** · [Filtre ve geçiş testleri](../../tests/test_veritabani_gecis.py) ve [motorun okuma testleri](../../test_database_integration.py).
