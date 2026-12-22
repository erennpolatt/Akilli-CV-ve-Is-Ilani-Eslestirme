# DB-002 · Eski ilanların eşleştirme kriterlerinin korunması

**Durum** · Yerel kopyada uygulandı. Ekip incelemesi bekliyor.

## Sorun

[İlk sürüm](https://github.com/erennpolatt/Akilli-CV-ve-Is-Ilani-Eslestirme/pull/1) 15 sütun ve 20 ilan içeriyordu. [İkinci sürüm](https://github.com/erennpolatt/Akilli-CV-ve-Is-Ilani-Eslestirme/pull/5) 6 yeni alan ve 15 yeni ilan ekledi. Sütunlar eklenince eski kayıtların yeni alanları boş kalıyordu. Yükleyici aynı başlık ve şirketi görünce kaydı atlıyordu. İki bilgisayarda da 35 ilan görünmesine rağmen aynı aday farklı değerlendirilebiliyordu.

## Karar

1. `ornek_ilanlari_yukle` tek bağlantıda `BEGIN IMMEDIATE` ile başlar. Şema değişikliği ve veri yazımı bu çağrı boyunca aynı işlemde yürür.
2. Sürüm 0 için desteklenen eski tabloya yeni kısıtları uygulamak üzere tablo yeniden kurulur. Kayıt kimlikleri, zamanlar, aktiflik ve daha önce kullanılan en yüksek otomatik kimlik korunur. SQL aktiflik için 0 veya 1, yıl ve ay için negatif olmayan tam sayı, pozitif ilgili deneyim süresi için dolu pozisyon alanı ister.
3. Sürüm 1'de ilk 20 örnek için başlık ve şirketle aday kayıt aranır. Birden çok eşleşme varsa uyarı verilir. Tekil eşleşmede 12 içerik alanının aynı ve 6 yeni alanın varsayılan değerlerinde olması gerekir. Bu koşullarda yalnızca yeni kriterler doldurulur. Kimlik numarası tek başına örneğin kaynağını kanıtlamaz.
4. Eksik örnekler eklenir. Geçiş başarılıysa sürüm 2 ve satırlar birlikte kaydedilir. İşlem başarısız olursa çağrı öncesindeki durum geri gelir. `veritabanini_olustur` tek başına çağrıldığında eski dosyayı sürüm 1'de bırakabilir.

## Alternatifler ve sınırlamalar

Dosyayı baştan üretmek yerel ilanları ve düzenlemeleri kaybettirebilirdi. Her açılışta boş alanları doldurmak kullanıcının sonradan isteyerek sildiği bilgileri geri getirebilirdi. Bu yüzden geçiş yalnızca bir kez yapılır.

İlk 20 örneğin dizideki sırası ve eski alanları korunmalıdır. Kullanıcı kaydı 12 alanda örnekle birebir aynıysa kökenini kesin belirleyecek bir kimlik yoktur. Gelecek örnek sürümlerinde sabit bir örnek kimliği bu belirsizliği azaltabilir. Ek sütun, özel indeks veya tanınmayan tablo kuralı görüldüğünde otomatik geçiş durur.

**Kanıt** · [Geçiş testleri](../../tests/test_veritabani_gecis.py) kısmi düzenleme, yinelenen başlık, silinmiş kimlik, eski kısıt ihlali ve son kayıtta hata durumlarını kapsar. [Kullanım rehberi](../../database/KULLANIM.md) yedeklemeyi ve SQL doğrulamasını açıklar.
