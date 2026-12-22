"""Örnek iş ilanlarını SQLite veritabanına yükleyen idempotent seed scripti.

Bu script tekrar tekrar çalıştırılsa bile aynı `(baslik, sirket)` ikilisine sahip
ilanları yeniden eklemez. Eski örneklerin boş kriterlerini bir defa tamamlar.
Bilişim, mühendislik, sağlık, finans, eğitim, perakende/hizmet ve teknik mesleklerden
toplam 35 gerçekçi Türkçe iş ilanı içerir.

Kullanım:
    python -m database.seed_data
    veya
    python database/seed_data.py
"""

from __future__ import annotations

import logging
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List, Union

# `python database/seed_data.py` şeklinde doğrudan çalıştırmayı desteklemek için:
PROJE_KOK_DIZINI = Path(__file__).resolve().parent.parent
if str(PROJE_KOK_DIZINI) not in sys.path:
    sys.path.insert(0, str(PROJE_KOK_DIZINI))

from database.db_manager import (
    VARSAYILAN_DB_YOLU,
    ORNEK_GECISI_BEKLIYOR,
    SEMA_SURUMU,
    _dilleri_jsona_cevir,
    _eslesen_ilanlar,
    _yazma_islemi,
    ilan_ekle,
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
        "kabul_edilen_egitim_bolumleri": (
            "Bilgisayar Mühendisliği, Yazılım Mühendisliği, Yönetim Bilişim Sistemleri"
        ),
        "kabul_edilen_pozisyonlar": "Python Geliştirici, Backend Geliştirici, Yazılımcı",
        "min_ilgili_deneyim_ay": 12,
        "gereken_yetenekler": "Python, SQL, Git, REST API, FastAPI",
        "tercih_edilen_yetenekler": "Docker, PostgreSQL, Pytest, Linux",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Bilgisayar Mühendisliği, Yazılım Mühendisliği, Matematik Mühendisliği"
        ),
        "kabul_edilen_pozisyonlar": "Full-Stack Geliştirici, Web Geliştirici, Yazılımcı",
        "min_ilgili_deneyim_ay": 36,
        "gereken_yetenekler": "Python, JavaScript, React, SQL, Git",
        "tercih_edilen_yetenekler": "TypeScript, Docker, FastAPI, PostgreSQL",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B2"}],
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler, deneyim_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Bilgisayar Mühendisliği, Yazılım Mühendisliği, Elektrik-Elektronik Mühendisliği"
        ),
        "kabul_edilen_pozisyonlar": (
            "Backend Geliştirici, Yazılım Mühendisi, Kıdemli Yazılım Mühendisi"
        ),
        "min_ilgili_deneyim_ay": 60,
        "gereken_yetenekler": "Python, SQL, PostgreSQL, Git, Docker, Mikroservis Mimarisi",
        "tercih_edilen_yetenekler": "Redis, Kafka, Kubernetes, CI/CD",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B2"}],
        "gereken_sertifikalar": "AWS Certified Solutions Architect",
        "kritik_kriterler": "zorunlu_beceriler, deneyim_uyumu, dil_uyumu",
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
        "kabul_edilen_egitim_bolumleri": None,
        "kabul_edilen_pozisyonlar": None,
        "min_ilgili_deneyim_ay": 0,
        "gereken_yetenekler": "Python, Git, SQL, Temel Algoritmalar",
        "tercih_edilen_yetenekler": "Pandas, Streamlit, Excel, Pytest",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler",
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
        "kabul_edilen_egitim_bolumleri": (
            "İstatistik, Endüstri Mühendisliği, Yönetim Bilişim Sistemleri, Matematik"
        ),
        "kabul_edilen_pozisyonlar": "Veri Analisti, İş Zekası Analisti, Raporlama Uzmanı",
        "min_ilgili_deneyim_ay": 12,
        "gereken_yetenekler": "Python, SQL, Excel, Pandas, Veri Görselleştirme",
        "tercih_edilen_yetenekler": "Power BI, Git, İstatistik, Tableau",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Bilgisayar Mühendisliği, İstatistik, Matematik Mühendisliği, Veri Bilimi"
        ),
        "kabul_edilen_pozisyonlar": "Veri Bilimci, Data Scientist, Veri Analisti",
        "min_ilgili_deneyim_ay": 36,
        "gereken_yetenekler": "Python, SQL, Pandas, NumPy, Scikit-learn, Git",
        "tercih_edilen_yetenekler": "Streamlit, Matplotlib, A/B Testi, Docker",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B2"}],
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler, deneyim_uyumu, dil_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Bilgisayar Mühendisliği, Yazılım Mühendisliği, Yönetim Bilişim Sistemleri"
        ),
        "kabul_edilen_pozisyonlar": "Veri Mühendisi, Data Engineer, ETL Geliştirici",
        "min_ilgili_deneyim_ay": 36,
        "gereken_yetenekler": "Python, SQL, Pandas, ETL, Git, Apache Airflow",
        "tercih_edilen_yetenekler": "Apache Spark, Docker, PostgreSQL, Bulut Bilişim",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B2"}],
        "gereken_sertifikalar": "Google Cloud Professional Data Engineer",
        "kritik_kriterler": "zorunlu_beceriler, deneyim_uyumu",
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
        "kabul_edilen_egitim_bolumleri": None,
        "kabul_edilen_pozisyonlar": None,
        "min_ilgili_deneyim_ay": 0,
        "gereken_yetenekler": "Python, Pandas, SQL, Excel, Git",
        "tercih_edilen_yetenekler": "Scikit-learn, Jupyter Notebook, Matplotlib, İstatistik",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler",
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
        "kabul_edilen_egitim_bolumleri": (
            "Bilgisayar Mühendisliği, Yazılım Mühendisliği, Yapay Zeka Mühendisliği"
        ),
        "kabul_edilen_pozisyonlar": (
            "Yapay Zeka Mühendisi, Python Geliştirici, Yazılımcı"
        ),
        "min_ilgili_deneyim_ay": 12,
        "gereken_yetenekler": "Python, LLM, Prompt Mühendisliği, Streamlit, Git",
        "tercih_edilen_yetenekler": "RAG, SQL, FastAPI, Pandas, PyMuPDF",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B2"}],
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler, dil_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Bilgisayar Mühendisliği, Yapay Zeka Mühendisliği, Veri Bilimi"
        ),
        "kabul_edilen_pozisyonlar": (
            "NLP Uzmanı, Yapay Zeka Mühendisi, Veri Bilimci"
        ),
        "min_ilgili_deneyim_ay": 24,
        "gereken_yetenekler": "Python, Pandas, NLP, Scikit-learn, Git",
        "tercih_edilen_yetenekler": "PyTorch, Hugging Face, Streamlit, SQL",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "C1"}],
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu, dil_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Bilgisayar Mühendisliği, Yazılım Mühendisliği, Elektrik-Elektronik Mühendisliği"
        ),
        "kabul_edilen_pozisyonlar": (
            "Makine Öğrenmesi Mühendisi, Yapay Zeka Mühendisi, Veri Bilimci"
        ),
        "min_ilgili_deneyim_ay": 36,
        "gereken_yetenekler": "Python, Pandas, Scikit-learn, PyTorch, Git, Docker",
        "tercih_edilen_yetenekler": "FastAPI, SQL, MLOps, Kubernetes",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B2"}],
        "gereken_sertifikalar": "TensorFlow Developer Certificate",
        "kritik_kriterler": "zorunlu_beceriler, deneyim_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Yönetim Bilişim Sistemleri, Endüstri Mühendisliği, İşletme"
        ),
        "kabul_edilen_pozisyonlar": "İş Analisti, Süreç Analisti",
        "min_ilgili_deneyim_ay": 12,
        "gereken_yetenekler": "SQL, Excel, İş Gereksinimleri Analizi, Raporlama, Agile",
        "tercih_edilen_yetenekler": "Power BI, Python, Jira, BPMN",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Endüstri Mühendisliği, Yönetim Bilişim Sistemleri, İşletme, İktisat"
        ),
        "kabul_edilen_pozisyonlar": "İş Analisti, Ürün Analisti, Veri Analisti",
        "min_ilgili_deneyim_ay": 24,
        "gereken_yetenekler": "SQL, Excel, Python, Pandas, Veri Analizi",
        "tercih_edilen_yetenekler": "Power BI, Jira, A/B Testi, Git",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B2"}],
        "gereken_sertifikalar": "PSPO I Sertifikası",
        "kritik_kriterler": "zorunlu_beceriler, deneyim_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Endüstri Mühendisliği, Yönetim Bilişim Sistemleri, İstatistik, İşletme"
        ),
        "kabul_edilen_pozisyonlar": (
            "İş Zekası Uzmanı, İş Analisti, Kıdemli İş Analisti"
        ),
        "min_ilgili_deneyim_ay": 48,
        "gereken_yetenekler": "SQL, Excel, Power BI, Veri Modelleme, KPI Takibi",
        "tercih_edilen_yetenekler": "Python, Pandas, Tableau, DAX",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B2"}],
        "gereken_sertifikalar": "Microsoft Power BI Data Analyst Sertifikası",
        "kritik_kriterler": "zorunlu_beceriler, deneyim_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Bilgisayar Mühendisliği, Bilgi Güvenliği Teknolojisi, Yazılım Mühendisliği"
        ),
        "kabul_edilen_pozisyonlar": "SOC Analisti, Siber Güvenlik Uzmanı",
        "min_ilgili_deneyim_ay": 12,
        "gereken_yetenekler": "Ağ Güvenliği, SIEM, Linux, Python, Olay Müdahalesi",
        "tercih_edilen_yetenekler": "SQL, Wireshark, Git, Log Analizi",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": "CompTIA Security+",
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Bilgisayar Mühendisliği, Yazılım Mühendisliği, Bilgi Güvenliği Teknolojisi"
        ),
        "kabul_edilen_pozisyonlar": (
            "Sızma Testi Uzmanı, Siber Güvenlik Uzmanı, Pentester"
        ),
        "min_ilgili_deneyim_ay": 36,
        "gereken_yetenekler": "Web Uygulama Güvenliği, OWASP, Linux, Python, Ağ Güvenliği",
        "tercih_edilen_yetenekler": "Burp Suite, Metasploit, Bash, Git",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B2"}],
        "gereken_sertifikalar": "OSCP Sertifikası, CEH Sertifikası",
        "kritik_kriterler": "zorunlu_beceriler, deneyim_uyumu, sertifika_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Bilgisayar Mühendisliği, Yazılım Mühendisliği"
        ),
        "kabul_edilen_pozisyonlar": (
            "Uygulama Güvenliği Mühendisi, Siber Güvenlik Uzmanı, DevSecOps Mühendisi"
        ),
        "min_ilgili_deneyim_ay": 48,
        "gereken_yetenekler": "Güvenli Kodlama, OWASP, Python, Git, CI/CD, Linux",
        "tercih_edilen_yetenekler": "Docker, Kubernetes, SAST/DAST, SQL",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B2"}],
        "gereken_sertifikalar": "CSSLP Sertifikası",
        "kritik_kriterler": "zorunlu_beceriler, deneyim_uyumu, dil_uyumu",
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
        "kabul_edilen_egitim_bolumleri": "Endüstri Mühendisliği, İşletme Mühendisliği",
        "kabul_edilen_pozisyonlar": "Endüstri Mühendisi, Süreç Geliştirme Mühendisi",
        "min_ilgili_deneyim_ay": 12,
        "gereken_yetenekler": "Excel, SQL, Süreç Optimizasyonu, Veri Analizi, Raporlama",
        "tercih_edilen_yetenekler": "Python, Pandas, Power BI, ERP",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": "Yalın Üretim Sertifikası",
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu",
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
        "kabul_edilen_egitim_bolumleri": (
            "Bilgisayar Mühendisliği, Yazılım Mühendisliği, Elektrik-Elektronik Mühendisliği"
        ),
        "kabul_edilen_pozisyonlar": (
            "Test Mühendisi, QA Otomasyon Mühendisi, Yazılım Test Uzmanı"
        ),
        "min_ilgili_deneyim_ay": 24,
        "gereken_yetenekler": "Python, Pytest, SQL, Git, Test Otomasyonu",
        "tercih_edilen_yetenekler": "Selenium, CI/CD, REST API, Docker",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": "ISTQB Foundation Level Sertifikası",
        "kritik_kriterler": "zorunlu_beceriler, deneyim_uyumu",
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
        "kabul_edilen_egitim_bolumleri": None,
        "kabul_edilen_pozisyonlar": None,
        "min_ilgili_deneyim_ay": 0,
        "gereken_yetenekler": "Excel, Python, Pandas, SQL, Raporlama",
        "tercih_edilen_yetenekler": "Git, Power BI, Veri Görselleştirme",
        "gereken_diller": None,
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler",
        "aciklama": (
            "Enerji üretim ve bakım verilerinin Excel, SQL ve Python Pandas ile "
            "analiz edilmesinde mühendislik ekibimize destek verecek, haftada en az "
            "3 gün katılım sağlayabilecek mühendislik öğrencisi stajyer arıyoruz."
        ),
        "maas_araligi": "21.000 - 25.000 TL",
    },
    # --- SAĞLIK (3 Yeni İlan) ---
    {
        "baslik": "Klinik Servis Hemşiresi",
        "sirket": "Anadolu Şifa Hastanesi",
        "departman": "Sağlık",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Junior",
        "min_deneyim_yil": 1,
        "egitim_seviyesi": "Lisans",
        "kabul_edilen_egitim_bolumleri": "Hemşirelik",
        "kabul_edilen_pozisyonlar": "Hemşire, Klinik Hemşiresi, Servis Hemşiresi",
        "min_ilgili_deneyim_ay": 12,
        "gereken_yetenekler": (
            "Hasta bakımı, Enfeksiyon kontrolü, İlaç uygulaması, Damar yolu açma"
        ),
        "tercih_edilen_yetenekler": "Triyaj, Yoğun bakım takibi, Hasta iletişimi",
        "gereken_diller": None,
        "gereken_sertifikalar": "İlk Yardım Sertifikası, Temel Yaşam Desteği Sertifikası",
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu, sertifika_uyumu",
        "aciklama": (
            "Yataklı servislerimizde hasta bakımı, ilaç uygulaması ve enfeksiyon "
            "kontrolü protokollerini titizlikle yürütecek, nöbet sistemine uyum "
            "sağlayabilecek Hemşirelik lisans mezunu ekip arkadaşı arıyoruz."
        ),
        "maas_araligi": "46.000 - 58.000 TL",
    },
    {
        "baslik": "Uzman Fizyoterapist",
        "sirket": "Ege Fizik Tedavi ve Rehabilitasyon Merkezi",
        "departman": "Sağlık",
        "lokasyon": "İzmir",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 2,
        "egitim_seviyesi": "Lisans",
        "kabul_edilen_egitim_bolumleri": "Fizyoterapi ve Rehabilitasyon",
        "kabul_edilen_pozisyonlar": "Fizyoterapist, Rehabilitasyon Uzmanı",
        "min_ilgili_deneyim_ay": 24,
        "gereken_yetenekler": (
            "Egzersiz planlama, Hareket değerlendirmesi, Manuel terapi, Hasta takibi"
        ),
        "tercih_edilen_yetenekler": (
            "Ortopedik rehabilitasyon, Elektroterapi, Klinik kayıt tutma"
        ),
        "gereken_diller": [{"dil": "İngilizce", "seviye": "A2"}],
        "gereken_sertifikalar": "Manuel Terapi Sertifikası",
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu, deneyim_uyumu",
        "aciklama": (
            "Ortopedik ve nörolojik rehabilitasyon hastalarının hareket değerlendirmesini "
            "yapacak, kişiye özel egzersiz planlama ve manuel terapi seanslarını "
            "uygulayacak deneyimli Fizyoterapist arıyoruz."
        ),
        "maas_araligi": "52.000 - 68.000 TL",
    },
    {
        "baslik": "Hastane Sorumlu Eczacısı",
        "sirket": "Başkent Sağlık Grubu",
        "departman": "Sağlık",
        "lokasyon": "Ankara",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 3,
        "egitim_seviyesi": "Lisans",
        "kabul_edilen_egitim_bolumleri": "Eczacılık",
        "kabul_edilen_pozisyonlar": "Eczacı, Hastane Eczacısı, Klinik Eczacı",
        "min_ilgili_deneyim_ay": 36,
        "gereken_yetenekler": (
            "İlaç danışmanlığı, Stok yönetimi, Reçete kontrolü, Farmakovijilans"
        ),
        "tercih_edilen_yetenekler": "Excel, Hastane bilgi yönetim sistemi, Kalite yönetimi",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": "Eczacılık Ruhsatnamesi",
        "kritik_kriterler": (
            "zorunlu_beceriler, egitim_uyumu, deneyim_uyumu, sertifika_uyumu"
        ),
        "aciklama": (
            "Hastane eczanesinde ilaç tedarik, stok yönetimi, reçete kontrolü ve "
            "klinik birimlere ilaç danışmanlığı süreçlerini mevzuata uygun biçimde "
            "yönetecek Eczacı arıyoruz."
        ),
        "maas_araligi": "72.000 - 92.000 TL",
    },
    # --- FİNANS (3 Yeni İlan) ---
    {
        "baslik": "Mali Müşavir ve Muhasebe Uzmanı",
        "sirket": "Marmara Mali Danışmanlık",
        "departman": "Finans",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 3,
        "egitim_seviyesi": "Lisans",
        "kabul_edilen_egitim_bolumleri": "Muhasebe, İşletme, İktisat, Maliye",
        "kabul_edilen_pozisyonlar": "Muhasebeci, Muhasebe Uzmanı, Mali Müşavir",
        "min_ilgili_deneyim_ay": 36,
        "gereken_yetenekler": (
            "Genel muhasebe, E-Fatura, Vergi mevzuatı, Excel, Beyanname hazırlama"
        ),
        "tercih_edilen_yetenekler": "Logo Tiger, SAP FI, Maliyet muhasebesi",
        "gereken_diller": None,
        "gereken_sertifikalar": "SMMM Ruhsatı",
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu, sertifika_uyumu",
        "aciklama": (
            "Şirket müşterilerimizin tekdüzen hesap planına uygun genel muhasebe, "
            "E-Fatura, KDV/Muhtasar beyanname ve dönem sonu kapanış işlemlerini "
            "yürütecek SMMM ruhsatlı muhasebe uzmanı arıyoruz."
        ),
        "maas_araligi": "68.000 - 88.000 TL",
    },
    {
        "baslik": "Kurumsal Finans ve Bütçe Uzmanı",
        "sirket": "Boğaziçi Yatırım Holding",
        "departman": "Finans",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 2,
        "egitim_seviyesi": "Lisans",
        "kabul_edilen_egitim_bolumleri": "Finans, İktisat, İşletme, Ekonometri",
        "kabul_edilen_pozisyonlar": "Finans Uzmanı, Finansal Analist, Bütçe Uzmanı",
        "min_ilgili_deneyim_ay": 24,
        "gereken_yetenekler": (
            "Finansal analiz, Bütçe planlama, Nakit akışı yönetimi, Excel, Raporlama"
        ),
        "tercih_edilen_yetenekler": "Power BI, UFRS, SQL, Değerleme modelleri",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B2"}],
        "gereken_sertifikalar": "SPK Düzey 3 Lisansı",
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu, dil_uyumu",
        "aciklama": (
            "Grup şirketlerimizin yıllık bütçe planlama, nakit akışı tahmini ve "
            "aylık sapma analizlerini hazırlayacak, uluslararası yatırımcı raporlarına "
            "destek verecek Finans Uzmanı arıyoruz."
        ),
        "maas_araligi": "65.000 - 85.000 TL",
    },
    {
        "baslik": "Bireysel Bankacılık Müşteri Temsilcisi",
        "sirket": "Anadolu Katılım Bankası",
        "departman": "Finans",
        "lokasyon": "Ankara",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Junior",
        "min_deneyim_yil": 1,
        "egitim_seviyesi": "Lisans",
        "kabul_edilen_egitim_bolumleri": (
            "İşletme, İktisat, Bankacılık ve Finans, Maliye"
        ),
        "kabul_edilen_pozisyonlar": "Bankacı, Müşteri Temsilcisi, Gişe Yetkilisi",
        "min_ilgili_deneyim_ay": 12,
        "gereken_yetenekler": (
            "Kredi işlemleri, Müşteri yönetimi, Finansal ürün satışı, Risk değerlendirmesi"
        ),
        "tercih_edilen_yetenekler": "Excel, CRM, Portföy yönetimi",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": "SEGEM Teknik Personel Yeterlilik Belgesi",
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu",
        "aciklama": (
            "Şube bireysel müşteri portföyünü yönetecek, kredi tahsis başvurularını "
            "değerlendirecek ve sigorta/yatırım ürünlerinin danışmanlığını yürütecek "
            "bankacılık müşteri temsilcisi arıyoruz."
        ),
        "maas_araligi": "44.000 - 56.000 TL",
    },
    # --- EĞİTİM (3 Yeni İlan) ---
    {
        "baslik": "İlkokul Sınıf Öğretmeni",
        "sirket": "Çağdaş Ufuklar Koleji",
        "departman": "Eğitim",
        "lokasyon": "Ankara",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 2,
        "egitim_seviyesi": "Lisans",
        "kabul_edilen_egitim_bolumleri": "Sınıf Öğretmenliği",
        "kabul_edilen_pozisyonlar": "Öğretmen, Sınıf Öğretmeni",
        "min_ilgili_deneyim_ay": 24,
        "gereken_yetenekler": (
            "Sınıf yönetimi, Ders planlama, Öğrenci gelişim takibi, Veli iletişimi"
        ),
        "tercih_edilen_yetenekler": (
            "Eğitim teknolojileri, Yaratıcı drama, Ölçme ve değerlendirme"
        ),
        "gereken_diller": None,
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu, deneyim_uyumu",
        "aciklama": (
            "İlkokul kademesinde öğrenci merkezli ders planlama ve sınıf yönetimi "
            "süreçlerini yürütecek, akademik ve sosyal gelişimi düzenli raporlayacak "
            "deneyimli Sınıf Öğretmeni arıyoruz."
        ),
        "maas_araligi": "45.000 - 58.000 TL",
    },
    {
        "baslik": "Okul Psikoloğu ve Rehberlik Uzmanı",
        "sirket": "İzmir Bilim Eğitim Kurumları",
        "departman": "Eğitim",
        "lokasyon": "İzmir",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Junior",
        "min_deneyim_yil": 1,
        "egitim_seviyesi": "Lisans",
        "kabul_edilen_egitim_bolumleri": (
            "Psikoloji, Rehberlik ve Psikolojik Danışmanlık"
        ),
        "kabul_edilen_pozisyonlar": "Psikolog, Okul Psikoloğu, Rehber Öğretmen",
        "min_ilgili_deneyim_ay": 12,
        "gereken_yetenekler": (
            "Psikolojik değerlendirme, Görüşme teknikleri, Öğrenci danışmanlığı, Raporlama"
        ),
        "tercih_edilen_yetenekler": "Gelişim testleri, Veli seminerleri, Kriz müdahalesi",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": "Pedagojik Formasyon Sertifikası",
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu",
        "aciklama": (
            "Öğrencilerin bireysel psikolojik değerlendirme ve uyum süreçlerini "
            "izleyecek, rehberlik görüşmeleri ve veli bilgilendirme seminerleri "
            "düzenleyecek Okul Psikoloğu arıyoruz."
        ),
        "maas_araligi": "44.000 - 56.000 TL",
    },
    {
        "baslik": "İngilizce Öğretmeni ve Akademik Tercüman",
        "sirket": "Küresel Dil Akademisi",
        "departman": "Eğitim",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Hibrit",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 2,
        "egitim_seviyesi": "Lisans",
        "kabul_edilen_egitim_bolumleri": (
            "İngilizce Öğretmenliği, Mütercim Tercümanlık, İngiliz Dili ve Edebiyatı"
        ),
        "kabul_edilen_pozisyonlar": "İngilizce Öğretmeni, Tercüman, Öğretmen",
        "min_ilgili_deneyim_ay": 24,
        "gereken_yetenekler": (
            "Ders planlama, Yazılı çeviri, Terminoloji yönetimi, Akademik yazım"
        ),
        "tercih_edilen_yetenekler": "Online eğitim araçları, IELTS hazırlık eğitimi",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "C1"}],
        "gereken_sertifikalar": "CELTA Sertifikası",
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu, dil_uyumu",
        "aciklama": (
            "Yetişkin ve üniversite hazırlık gruplarına ileri düzey İngilizce dersleri "
            "verecek, aynı zamanda kurumun uluslararası eğitim materyallerinin çeviri "
            "ve terminoloji yönetimini üstlenecek eğitmen arıyoruz."
        ),
        "maas_araligi": "55.000 - 72.000 TL",
    },
    # --- PERAKENDE VE HİZMET (3 Yeni İlan) ---
    {
        "baslik": "Mağaza Kasiyeri",
        "sirket": "Güneş Marketler Zinciri",
        "departman": "Perakende ve Hizmet",
        "lokasyon": "Antalya",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Junior",
        "min_deneyim_yil": 1,
        "egitim_seviyesi": "Lise",
        "kabul_edilen_egitim_bolumleri": None,
        "kabul_edilen_pozisyonlar": "Kasiyer, Mağaza Kasiyeri",
        "min_ilgili_deneyim_ay": 6,
        "gereken_yetenekler": (
            "POS cihazı, Nakit işlemleri, Kasa kapanış raporu, Müşteri karşılama"
        ),
        "tercih_edilen_yetenekler": "Barkod sistemi, İade işlemleri, İletişim",
        "gereken_diller": None,
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler",
        "aciklama": (
            "Mağazamızda POS cihazı ve nakit tahsilat işlemlerini hatasız yürütecek, "
            "gün sonu kasa mutabakatını yapacak ve güler yüzlü müşteri hizmeti "
            "sunacak deneyimli Kasiyer arıyoruz."
        ),
        "maas_araligi": "28.000 - 34.000 TL",
    },
    {
        "baslik": "Mağaza Satış Danışmanı",
        "sirket": "ModaVizyon Perakende A.Ş.",
        "departman": "Perakende ve Hizmet",
        "lokasyon": "İstanbul",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Junior",
        "min_deneyim_yil": 1,
        "egitim_seviyesi": "Lise",
        "kabul_edilen_egitim_bolumleri": None,
        "kabul_edilen_pozisyonlar": "Satış Danışmanı, Mağaza Satış Temsilcisi",
        "min_ilgili_deneyim_ay": 12,
        "gereken_yetenekler": (
            "Müşteri ilişkileri, Ürün tanıtımı, Görsel mağazacılık, Stok sayımı"
        ),
        "tercih_edilen_yetenekler": "POS cihazı, İkna kabiliyeti, Hedef odaklı satış",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "A2"}],
        "gereken_sertifikalar": None,
        "kritik_kriterler": "zorunlu_beceriler, deneyim_uyumu",
        "aciklama": (
            "Alışveriş merkezi mağazamızda müşterilere aktif ürün tanıtımı yapacak, "
            "reyon düzeni ve stok sayımı süreçlerine destek olacak perakende satış "
            "danışmanı arıyoruz."
        ),
        "maas_araligi": "32.000 - 42.000 TL",
    },
    {
        "baslik": "Mutfak Şefi ve Sıcak Mutfak Aşçısı",
        "sirket": "Akdeniz Gurme Restoran Grubu",
        "departman": "Perakende ve Hizmet",
        "lokasyon": "Antalya",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 3,
        "egitim_seviyesi": None,
        "kabul_edilen_egitim_bolumleri": None,
        "kabul_edilen_pozisyonlar": "Aşçı, Mutfak Şefi, Sıcak Mutfak Aşçısı",
        "min_ilgili_deneyim_ay": 36,
        "gereken_yetenekler": (
            "Menü hazırlama, Gıda hijyeni, Mutfak organizasyonu, Maliyet kontrolü"
        ),
        "tercih_edilen_yetenekler": "Türk ve dünya mutfağı, Stok yönetimi, Ekip yönetimi",
        "gereken_diller": None,
        "gereken_sertifikalar": "Hijyen Belgesi, Ustalık Belgesi",
        "kritik_kriterler": "zorunlu_beceriler, deneyim_uyumu, sertifika_uyumu",
        "aciklama": (
            "Restoran mutfağımızda menü hazırlama, reçete standardizasyonu ve gıda "
            "hijyeni kurallarının eksiksiz uygulanmasından sorumlu olacak, geçerli "
            "Hijyen Belgesi sahibi deneyimli Aşçı arıyoruz."
        ),
        "maas_araligi": "55.000 - 75.000 TL",
    },
    # --- TEKNİK MESLEKLER (3 Yeni İlan) ---
    {
        "baslik": "Elektrik Proje ve Saha Mühendisi",
        "sirket": "Anadolu Enerji Taahhüt",
        "departman": "Teknik",
        "lokasyon": "Ankara",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 2,
        "egitim_seviyesi": "Lisans",
        "kabul_edilen_egitim_bolumleri": (
            "Elektrik Mühendisliği, Elektrik-Elektronik Mühendisliği"
        ),
        "kabul_edilen_pozisyonlar": "Elektrik Mühendisi, Saha Mühendisi",
        "min_ilgili_deneyim_ay": 24,
        "gereken_yetenekler": (
            "Devre tasarımı, Elektrik sistemleri, AutoCAD, Orta gerilim tesisleri"
        ),
        "tercih_edilen_yetenekler": "PLC programlama, Teknik şartname hazırlama, Excel",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": "EMO SMM Belgesi, İSG Sertifikası",
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu, deneyim_uyumu",
        "aciklama": (
            "Endüstriyel tesis projelerinde alçak ve orta gerilim elektrik sistemleri "
            "tasarımını AutoCAD üzerinde hazırlayacak, saha montaj ve devreye alma "
            "testlerini yönetecek Elektrik Mühendisi arıyoruz."
        ),
        "maas_araligi": "65.000 - 85.000 TL",
    },
    {
        "baslik": "Makine Tasarım Mühendisi",
        "sirket": "Bursa Otomotiv Kalıp Sanayi",
        "departman": "Teknik",
        "lokasyon": "Bursa",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Mid-Level",
        "min_deneyim_yil": 3,
        "egitim_seviyesi": "Lisans",
        "kabul_edilen_egitim_bolumleri": "Makine Mühendisliği, Mekatronik Mühendisliği",
        "kabul_edilen_pozisyonlar": "Makine Mühendisi, Mekanik Tasarım Mühendisi",
        "min_ilgili_deneyim_ay": 36,
        "gereken_yetenekler": (
            "SolidWorks, Mekanik tasarım, Teknik çizim, Üretim süreçleri, Malzeme bilgisi"
        ),
        "tercih_edilen_yetenekler": "AutoCAD, ANSYS, Kalite kontrol, ERP",
        "gereken_diller": [{"dil": "İngilizce", "seviye": "B1"}],
        "gereken_sertifikalar": "CSWP SolidWorks Sertifikası",
        "kritik_kriterler": "zorunlu_beceriler, egitim_uyumu, deneyim_uyumu",
        "aciklama": (
            "Otomotiv yan sanayi hatları için SolidWorks ile 3B mekanik tasarım ve "
            "imalat teknik çizimlerini hazırlayacak, prototip doğrulama ve seri "
            "üretim geçişlerini takip edecek Makine Mühendisi arıyoruz."
        ),
        "maas_araligi": "70.000 - 90.000 TL",
    },
    {
        "baslik": "Endüstriyel Bakım ve Onarım Teknisyeni",
        "sirket": "Kocaeli Metal Sanayi",
        "departman": "Teknik",
        "lokasyon": "Kocaeli",
        "calisma_sekli": "Ofisten",
        "deneyim_seviyesi": "Junior",
        "min_deneyim_yil": 1,
        "egitim_seviyesi": "Ön Lisans",
        "kabul_edilen_egitim_bolumleri": "Elektrik, Makine, Mekatronik",
        "kabul_edilen_pozisyonlar": "Teknisyen, Bakım Onarım Teknisyeni, Elektrikçi",
        "min_ilgili_deneyim_ay": 12,
        "gereken_yetenekler": (
            "Arıza tespiti, Bakım onarım, Elektrik tesisatı, Pnömatik sistemler"
        ),
        "tercih_edilen_yetenekler": (
            "Teknik resim okuma, Ölçü aletleri kullanımı, Kablo montajı"
        ),
        "gereken_diller": None,
        "gereken_sertifikalar": (
            "Mesleki Yeterlilik Belgesi, Yüksekte Çalışma Sertifikası"
        ),
        "kritik_kriterler": "zorunlu_beceriler, sertifika_uyumu",
        "aciklama": (
            "Üretim tesisimizdeki makinelerin periyodik bakım onarım, arıza tespiti "
            "ve elektrik tesisatı kontrollerini gerçekleştirecek Mesleki Yeterlilik "
            "Belgesi sahibi bakım teknisyeni arıyoruz."
        ),
        "maas_araligi": "42.000 - 54.000 TL",
    },
]


# PR #1'de dağıtılan 20 örnek, bu listenin ilk 20 kaydıdır.
_ESKI_ORNEK_SAYISI = 20
_ESKI_ALANLAR = (
    "baslik", "sirket", "departman", "lokasyon", "calisma_sekli",
    "deneyim_seviyesi", "min_deneyim_yil", "egitim_seviyesi",
    "gereken_yetenekler", "tercih_edilen_yetenekler", "aciklama", "maas_araligi",
)


def _eski_ornegi_tamamla(
    db: sqlite3.Connection, satir: Dict[str, Any], ilan: Dict[str, Any]
) -> None:
    """Yalnızca eski içeriği doğrulanan, altı kriteri de boş örnekleri zenginleştir."""
    if any(satir[alan] != ilan[alan] for alan in _ESKI_ALANLAR):
        return
    db.execute(
        """UPDATE is_ilanlari SET
            kabul_edilen_egitim_bolumleri = :kabul_edilen_egitim_bolumleri,
            kabul_edilen_pozisyonlar = :kabul_edilen_pozisyonlar,
            min_ilgili_deneyim_ay = :min_ilgili_deneyim_ay,
            gereken_diller = :gereken_diller,
            gereken_sertifikalar = :gereken_sertifikalar,
            kritik_kriterler = :kritik_kriterler
        WHERE id = :id
            AND kabul_edilen_egitim_bolumleri IS NULL
            AND kabul_edilen_pozisyonlar IS NULL AND min_ilgili_deneyim_ay = 0
            AND gereken_diller IS NULL AND gereken_sertifikalar IS NULL
            AND kritik_kriterler IS NULL""",
        {**ilan, "id": satir["id"], "gereken_diller": _dilleri_jsona_cevir(ilan["gereken_diller"])},
    )


def ornek_ilanlari_yukle(
    db_yolu: Union[str, Path] = VARSAYILAN_DB_YOLU,
) -> Dict[str, int]:
    """Örnekleri tek işlemde yükle. Önceden var olan ilanları tekrar ekleme.

    atlanan, yeni satır eklenmeyen örneklerin sayısıdır. Eski örneklerin
    kriterlerinin tamamlanması bu sayıyı değiştirmez.
    """
    eklenen = 0
    with _yazma_islemi(db_yolu) as db:
        gecis = db.execute("PRAGMA user_version").fetchone()[0] == ORNEK_GECISI_BEKLIYOR
        for sira, ilan in enumerate(ORNEK_IS_ILANLARI):
            kayitlar = _eslesen_ilanlar(db, ilan["baslik"], ilan["sirket"])
            if not kayitlar:
                ilan_ekle(**ilan, baglanti=db)
                eklenen += 1
            elif gecis and sira < _ESKI_ORNEK_SAYISI:
                if len(kayitlar) == 1:
                    _eski_ornegi_tamamla(db, dict(kayitlar[0]), ilan)
                else:
                    logging.getLogger(__name__).warning(
                        "Birden fazla ilan eşleşti. Kriterler değiştirilmedi. %s / %s",
                        ilan["baslik"], ilan["sirket"],
                    )

        if gecis:
            db.execute(f"PRAGMA user_version = {SEMA_SURUMU}")
        toplam = db.execute("SELECT COUNT(*) FROM is_ilanlari").fetchone()[0]
    return {"eklenen": eklenen, "atlanan": len(ORNEK_IS_ILANLARI) - eklenen, "toplam": toplam}


if __name__ == "__main__":
    ozet = ornek_ilanlari_yukle()
    print(
        f"Veritabanı hazır ({VARSAYILAN_DB_YOLU}): "
        f"{ozet['eklenen']} yeni ilan eklendi, "
        f"{ozet['atlanan']} mevcut ilan atlandı, "
        f"toplam {ozet['toplam']} ilan var."
    )
