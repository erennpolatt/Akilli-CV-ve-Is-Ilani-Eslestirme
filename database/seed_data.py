"""Örnek iş ilanlarını SQLite veritabanına yükleyen idempotent seed scripti.

Bu script tekrar tekrar çalıştırılsa bile aynı `(baslik, sirket)` ikilisine sahip
ilanları yeniden eklemez; yalnızca veritabanında henüz bulunmayan ilanları kaydeder.

Kullanım:
    python -m database.seed_data
    veya
    python database/seed_data.py
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Union

# `python database/seed_data.py` şeklinde doğrudan çalıştırmayı desteklemek için:
PROJE_KOK_DIZINI = Path(__file__).resolve().parent.parent
if str(PROJE_KOK_DIZINI) not in sys.path:
    sys.path.insert(0, str(PROJE_KOK_DIZINI))

from database.db_manager import (
    VARSAYILAN_DB_YOLU,
    ilan_ekle,
    ilan_mevcut_mu,
    tum_ilanlari_liste_getir,
    veritabanini_olustur,
)

ORNEK_IS_ILANLARI: List[Dict[str, Any]] = [
    # --- YAZILIM (4 İlan) ---
    {
        "baslik": "Junior Python Backend Geliştirici",
        "sirket": "Anadolu Bulut Teknolojileri",
        "departman": "Yazılım",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Junior",
        "min_deneyim_yil": 1,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Python, SQL, Git, REST API, FastAPI",
        "tercih_edilen_yetenekler": "Docker, PostgreSQL, Pytest, Linux",
        "aciklama": (
            "Kurumsal web servislerimizde Python ve FastAPI kullanarak ölçeklenebilir "
            "REST API uç noktaları geliştirecek, SQL sorguları ile veritabanı işlemlerini "
            "optimize edecek ve Git tabanlı kod inceleme süreçlerine katılacak Junior "
            "Backend Geliştirici arıyoruz."
        ),
        "maas_araligi": "45.000 - 60.000 TL",
    },
    {
        "baslik": "Full-Stack Web Geliştirici",
        "sirket": "Kuzey Dijital Çözümler",
        "departman": "Yazılım",
        "lokasyon": "İzmir",
        "calisma_sekli": "Uzaktan",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 3,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Python, JavaScript, React, SQL, Git",
        "tercih_edilen_yetenekler": "TypeScript, Docker, FastAPI, PostgreSQL",
        "aciklama": (
            "Modern SaaS ürünlerimizin hem React tabanlı arayüzlerini hem de Python "
            "arka uç servislerini uçtan uca geliştirecek, ilişkisel veritabanı tasarımı "
            "ve sürüm kontrolü (Git) konusunda deneyimli Full-Stack geliştirici arıyoruz."
        ),
        "maas_araligi": "75.000 - 95.000 TL",
    },
    {
        "baslik": "Senior Backend Yazılım Mühendisi",
        "sirket": "FinTekPay Ödeme Sistemleri",
        "departman": "Yazılım",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Senior",
        "min_deneyim_yil": 5,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Python, SQL, PostgreSQL, Git, Docker, Mikroservis Mimarisi",
        "tercih_edilen_yetenekler": "Redis, Kafka, Kubernetes, CI/CD",
        "aciklama": (
            "Yüksek trafikli ödeme altyapımızda mikroservis mimarisini tasarlayacak, "
            "veritabanı performans iyileştirmelerini yönetecek ve genç geliştiricilere "
            "teknik mentorluk yapacak kıdemli Python yazılım mühendisi arıyoruz."
        ),
        "maas_araligi": "120.000 - 155.000 TL",
    },
    {
        "baslik": "Yazılım Geliştirme Stajyeri (Python ve Veri)",
        "sirket": "Gelişim Teknoloji Merkezi",
        "departman": "Yazılım",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Stajyer",
        "min_deneyim_yil": 0,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Python, Git, SQL, Temel Algoritmalar",
        "tercih_edilen_yetenekler": "Pandas, Streamlit, Excel, Pytest",
        "aciklama": (
            "Bilgisayar, Yazılım veya ilgili mühendislik bölümlerinin 3. ve 4. sınıf "
            "öğrencilerine yönelik uzun dönem yazılım stajı programımıza katılacak, "
            "Python ve SQL projelerinde ekip arkadaşlarıyla birlikte kod geliştirecek "
            "öğrenmeye açık stajyerler arıyoruz."
        ),
        "maas_araligi": "22.000 - 26.000 TL",
    },
    # --- VERİ BİLİMİ (4 İlan) ---
    {
        "baslik": "Junior Veri Analisti",
        "sirket": "Marmara Perakende Analitik",
        "departman": "Veri Bilimi",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Junior",
        "min_deneyim_yil": 1,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Python, SQL, Excel, Pandas, Veri Görselleştirme",
        "tercih_edilen_yetenekler": "Power BI, Git, İstatistik, Tableau",
        "aciklama": (
            "Mağaza ve e-ticaret satış verilerini SQL ile sorgulayacak, Python ve "
            "Pandas kullanarak veri temizleme ve keşifsel veri analizi yapacak, Excel "
            "ve yönetim panelleri üzerinden haftalık içgörüler sunacak Junior Veri Analisti "
            "arıyoruz."
        ),
        "maas_araligi": "42.000 - 55.000 TL",
    },
    {
        "baslik": "Veri Bilimci (Data Scientist)",
        "sirket": "Boğaziçi Finansal Teknolojiler",
        "departman": "Veri Bilimi",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Uzaktan",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 3,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Python, SQL, Pandas, NumPy, Scikit-learn, Git",
        "tercih_edilen_yetenekler": "Streamlit, Matplotlib, A/B Testi, Docker",
        "aciklama": (
            "Kredi riski ve müşteri kaybı (churn) tahmin modelleri geliştirecek, büyük "
            "veri setlerini Pandas ve NumPy ile işleyip Scikit-learn modelleri kuracak "
            "ve sonuçları Streamlit prototipleriyle iş birimlerine sunacak Veri Bilimci "
            "arıyoruz."
        ),
        "maas_araligi": "85.000 - 110.000 TL",
    },
    {
        "baslik": "Veri Mühendisi (Data Engineer)",
        "sirket": "Başkent Veri Sistemleri",
        "departman": "Veri Bilimi",
        "lokasyon": "Ankara",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 3,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Python, SQL, Pandas, ETL, Git, Apache Airflow",
        "tercih_edilen_yetenekler": "Apache Spark, Docker, PostgreSQL, Bulut Bilişim",
        "aciklama": (
            "Farklı veri kaynaklarından gelen günlük milyonlarca kaydı güvenilir ETL "
            "hatlarıyla veri ambarına aktaracak, Python ve SQL ile veri kalitesi kontrolleri "
            "yazacak ve Airflow iş akışlarını yönetecek Veri Mühendisi arıyoruz."
        ),
        "maas_araligi": "85.000 - 108.000 TL",
    },
    {
        "baslik": "Veri Bilimi ve Analitik Stajyeri",
        "sirket": "Bilge Analitik Yazılım",
        "departman": "Veri Bilimi",
        "lokasyon": "Ankara",
        "calisma_sekli": "Uzaktan",
        "deneyim_seviyesi": "Stajyer",
        "min_deneyim_yil": 0,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Python, Pandas, SQL, Excel, Git",
        "tercih_edilen_yetenekler": "Scikit-learn, Jupyter Notebook, Matplotlib, İstatistik",
        "aciklama": (
            "Gerçek veri setleri üzerinde veri temizleme, keşifsel analiz ve temel "
            "makine öğrenmesi denemeleri yapacak; Python, Pandas, SQL ve Excel becerilerini "
            "pratiğe dökmek isteyen üniversite öğrencileri için uzaktan staj fırsatı sunuyoruz."
        ),
        "maas_araligi": "20.000 - 24.000 TL",
    },
    # --- YAPAY ZEKA (3 İlan) ---
    {
        "baslik": "Üretken Yapay Zeka (GenAI) Uygulama Geliştirici",
        "sirket": "NovaAI Yazılım",
        "departman": "Yapay Zeka",
        "lokasyon": "Ankara",
        "calisma_sekli": "Uzaktan",
        "deneyim_seviyesi": "Junior",
        "min_deneyim_yil": 1,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Python, LLM, Prompt Mühendisliği, Streamlit, Git",
        "tercih_edilen_yetenekler": "RAG, SQL, FastAPI, Pandas, PyMuPDF",
        "aciklama": (
            "PDF ve kurumsal dokümanlardan bilgi çıkaran RAG tabanlı yapay zeka "
            "asistanları geliştirecek, Streamlit ile hızlı kullanıcı arayüzleri oluşturacak "
            "ve Python ekosistemine hakim genç geliştirici arıyoruz."
        ),
        "maas_araligi": "50.000 - 68.000 TL",
    },
    {
        "baslik": "Doğal Dil İşleme (NLP) Uzmanı",
        "sirket": "Atılım Yapay Zeka Teknolojileri",
        "departman": "Yapay Zeka",
        "lokasyon": "Ankara",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 2,
        "egitim_seviyesi": "Yüksek Lisans",
        "gereken_yetenekler": "Python, Pandas, NLP, Scikit-learn, Git",
        "tercih_edilen_yetenekler": "PyTorch, Hugging Face, Streamlit, SQL",
        "aciklama": (
            "Türkçe metin sınıflandırma, özgeçmiş analizi, anahtar kelime çıkarımı ve "
            "anlamsal benzerlik modelleri geliştirecek; Python, Pandas ve modern NLP "
            "kütüphaneleriyle deneyimli uzman arıyoruz."
        ),
        "maas_araligi": "80.000 - 105.000 TL",
    },
    {
        "baslik": "Makine Öğrenmesi Mühendisi (ML Engineer)",
        "sirket": "Vektör Zeka Sistemleri",
        "departman": "Yapay Zeka",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Uzaktan",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 3,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Python, Pandas, Scikit-learn, PyTorch, Git, Docker",
        "tercih_edilen_yetenekler": "FastAPI, SQL, MLOps, Kubernetes",
        "aciklama": (
            "Eğitilen makine öğrenmesi ve derin öğrenme modellerini canlı üretim "
            "ortamına alacak, model izleme ve yeniden eğitim boru hatlarını Docker ve "
            "Python servisleriyle yönetecek Makine Öğrenmesi Mühendisi arıyoruz."
        ),
        "maas_araligi": "95.000 - 125.000 TL",
    },
    # --- İŞ ANALİZİ (3 İlan) ---
    {
        "baslik": "İş Analisti (Business Analyst)",
        "sirket": "Trakya Lojistik ve Teknoloji",
        "departman": "İş Analizi",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Junior",
        "min_deneyim_yil": 1,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "SQL, Excel, İş Gereksinimleri Analizi, Raporlama, Agile",
        "tercih_edilen_yetenekler": "Power BI, Python, Jira, BPMN",
        "aciklama": (
            "İş birimleri ile yazılım ekipleri arasında köprü kurarak süreç analizlerini "
            "dokümante edecek, SQL ve Excel ile operasyonel performans raporları "
            "hazırlayacak ve Agile sprint planlamalarına destek verecek İş Analisti arıyoruz."
        ),
        "maas_araligi": "45.000 - 58.000 TL",
    },
    {
        "baslik": "Ürün ve Veri Odaklı İş Analisti",
        "sirket": "Körfez Dijital Bankacılık",
        "departman": "İş Analizi",
        "lokasyon": "Kocaeli",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 2,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "SQL, Excel, Python, Pandas, Veri Analizi",
        "tercih_edilen_yetenekler": "Power BI, Jira, A/B Testi, Git",
        "aciklama": (
            "Dijital bankacılık ürünlerimizin kullanıcı hunilerini SQL ve Python Pandas "
            "ile analiz edecek, yeni ürün özellikleri için veri destekli iş gereksinimleri "
            "oluşturacak ve Excel ile yönetim sunumları hazırlayacak analist arıyoruz."
        ),
        "maas_araligi": "65.000 - 85.000 TL",
    },
    {
        "baslik": "Kıdemli İş Zekası (BI) ve İş Analisti",
        "sirket": "Anka Sigorta Teknolojileri",
        "departman": "İş Analizi",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Senior",
        "min_deneyim_yil": 4,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "SQL, Excel, Power BI, Veri Modelleme, KPI Takibi",
        "tercih_edilen_yetenekler": "Python, Pandas, Tableau, DAX",
        "aciklama": (
            "Şirket geneli KPI mimarisini ve veri ambarı raporlama katmanını yönetecek, "
            "ileri düzey SQL ve Power BI ile üst yönetim karar destek panelleri kuracak "
            "Kıdemli İş Zekası ve İş Analisti arıyoruz."
        ),
        "maas_araligi": "95.000 - 120.000 TL",
    },
    # --- SİBER GÜVENLİK (3 İlan) ---
    {
        "baslik": "SOC (Güvenlik Operasyon Merkezi) Analisti",
        "sirket": "Kalkan Siber Savunma",
        "departman": "Siber Güvenlik",
        "lokasyon": "Ankara",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Junior",
        "min_deneyim_yil": 1,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Ağ Güvenliği, SIEM, Linux, Python, Olay Müdahalesi",
        "tercih_edilen_yetenekler": "SQL, Wireshark, Git, Log Analizi",
        "aciklama": (
            "SIEM alarmlarını gerçek zamanlı izleyerek şüpheli aktiviteleri analiz edecek, "
            "Linux sunucu loglarını inceleyecek ve Python scriptleri ile tekrarlayan "
            "güvenlik kontrollerini otomatize edecek SOC Analisti arıyoruz."
        ),
        "maas_araligi": "48.000 - 65.000 TL",
    },
    {
        "baslik": "Sızma Testi (Penetration Testing) Uzmanı",
        "sirket": "Hisar Bilgi Güvenliği",
        "departman": "Siber Güvenlik",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 3,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Web Uygulama Güvenliği, OWASP, Linux, Python, Ağ Güvenliği",
        "tercih_edilen_yetenekler": "Burp Suite, Metasploit, Bash, Git",
        "aciklama": (
            "Kurumsal müşterilerin web uygulamaları, API'leri ve ağ altyapıları üzerinde "
            "OWASP standartlarına uygun sızma testleri gerçekleştirecek, güvenlik açıklarını "
            "çözüm önerileriyle raporlayacak siber güvenlik uzmanı arıyoruz."
        ),
        "maas_araligi": "85.000 - 115.000 TL",
    },
    {
        "baslik": "Uygulama Güvenliği (AppSec) Mühendisi",
        "sirket": "GüvenBulut Teknolojileri",
        "departman": "Siber Güvenlik",
        "lokasyon": "Ankara",
        "calisma_sekli": "Uzaktan",
        "deneyim_seviyesi": "Senior",
        "min_deneyim_yil": 4,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Güvenli Kodlama, OWASP, Python, Git, CI/CD, Linux",
        "tercih_edilen_yetenekler": "Docker, Kubernetes, SAST/DAST, SQL",
        "aciklama": (
            "Yazılım geliştirme yaşam döngüsüne (SDLC) otomatik güvenlik taramaları "
            "entegre edecek, kod incelemelerinde zafiyet tespiti yapacak ve geliştirme "
            "ekiplerine güvenli kodlama standartları konusunda rehberlik edecek Kıdemli "
            "AppSec Mühendisi arıyoruz."
        ),
        "maas_araligi": "115.000 - 145.000 TL",
    },
    # --- MÜHENDİSLİK VE STAJYER ROLLERİ (3 İlan) ---
    {
        "baslik": "Endüstri ve Süreç Geliştirme Mühendisi",
        "sirket": "Uludağ Akıllı Üretim Sistemleri",
        "departman": "Mühendislik",
        "lokasyon": "Bursa",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Junior",
        "min_deneyim_yil": 1,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Excel, SQL, Süreç Optimizasyonu, Veri Analizi, Raporlama",
        "tercih_edilen_yetenekler": "Python, Pandas, Power BI, ERP",
        "aciklama": (
            "Üretim hatlarındaki verimlilik verilerini SQL ve Excel ile analiz edecek, "
            "darboğazları tespit ederek süreç iyileştirme projeleri yürütecek ve "
            "Python tabanlı otomasyon raporları geliştirecek Endüstri Mühendisi arıyoruz."
        ),
        "maas_araligi": "44.000 - 58.000 TL",
    },
    {
        "baslik": "Yazılım Test ve Kalite Otomasyon Mühendisi",
        "sirket": "Ege Teknoloji Mühendislik",
        "departman": "Mühendislik",
        "lokasyon": "İzmir",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 2,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Python, Pytest, SQL, Git, Test Otomasyonu",
        "tercih_edilen_yetenekler": "Selenium, CI/CD, REST API, Docker",
        "aciklama": (
            "Web ve veri uygulamalarımız için Python ve Pytest ile otomatik test "
            "senaryoları yazacak, SQL ile test verilerini doğrulayacak ve Git CI "
            "süreçlerinde kalite kapılarını yönetecek Test Mühendisi arıyoruz."
        ),
        "maas_araligi": "65.000 - 82.000 TL",
    },
    {
        "baslik": "Mühendislik Veri Analitiği Stajyeri",
        "sirket": "Marmara Enerji ve Mühendislik",
        "departman": "Mühendislik",
        "lokasyon": "Kocaeli",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Stajyer",
        "min_deneyim_yil": 0,
        "egitim_seviyesi": "Lisans",
        "gereken_yetenekler": "Excel, Python, Pandas, SQL, Raporlama",
        "tercih_edilen_yetenekler": "Git, Power BI, Veri Görselleştirme",
        "aciklama": (
            "Enerji üretim ve bakım verilerinin Excel, SQL ve Python Pandas ile "
            "analiz edilmesinde mühendislik ekibimize destek verecek, haftada en az "
            "3 gün katılım sağlayabilecek mühendislik öğrencisi stajyer arıyoruz."
        ),
        "maas_araligi": "21.000 - 25.000 TL",
    },
]


def ornek_ilanlari_yukle(
    db_yolu: Union[str, Path] = VARSAYILAN_DB_YOLU,
) -> Dict[str, int]:
    """20 örnek iş ilanını veritabanına idempotent biçimde ekler.

    Aynı başlık ve şirket adına sahip ilan zaten mevcutsa atlanır.

    Returns:
        {"eklenen": int, "atlanan": int, "toplam": int}
    """
    veritabanini_olustur(db_yolu)

    eklenen = 0
    atlanan = 0

    for ilan in ORNEK_IS_ILANLARI:
        if ilan_mevcut_mu(ilan["baslik"], ilan["sirket"], db_yolu=db_yolu):
            atlanan += 1
            continue

        ilan_ekle(
            baslik=ilan["baslik"],
            sirket=ilan["sirket"],
            departman=ilan["departman"],
            lokasyon=ilan["lokasyon"],
            calisma_sekli=ilan["calisma_sekli"],
            deneyim_seviyesi=ilan["deneyim_seviyesi"],
            min_deneyim_yil=ilan["min_deneyim_yil"],
            egitim_seviyesi=ilan["egitim_seviyesi"],
            gereken_yetenekler=ilan["gereken_yetenekler"],
            tercih_edilen_yetenekler=ilan["tercih_edilen_yetenekler"],
            aciklama=ilan["aciklama"],
            maas_araligi=ilan["maas_araligi"],
            db_yolu=db_yolu,
        )
        eklenen += 1

    toplam = len(tum_ilanlari_liste_getir(sadece_aktif=False, db_yolu=db_yolu))
    return {"eklenen": eklenen, "atlanan": atlanan, "toplam": toplam}


if __name__ == "__main__":
    ozet = ornek_ilanlari_yukle()
    print(
        f"Veritabanı hazır ({VARSAYILAN_DB_YOLU}): "
        f"{ozet['eklenen']} yeni ilan eklendi, "
        f"{ozet['atlanan']} mevcut ilan atlandı, "
        f"toplam {ozet['toplam']} ilan var."
    )
