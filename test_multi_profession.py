from datetime import date

import pytest

from job_ranker import match_professional_job, rank_jobs


PROFESSIONS = [
    ('Hemşire', 'Hemşirelik', 'Hasta bakımı', 'Enfeksiyon kontrolü'),
    ('Doktor', 'Tıp', 'Hasta muayenesi', 'Klinik değerlendirme'),
    ('Diş hekimi', 'Diş Hekimliği', 'Endodonti', 'Protetik tedavi'),
    ('Eczacı', 'Eczacılık', 'İlaç danışmanlığı', 'Stok yönetimi'),
    ('Fizyoterapist', 'Fizyoterapi ve Rehabilitasyon', 'Egzersiz planlama', 'Hareket değerlendirmesi'),
    ('Kasiyer', None, 'POS cihazı', 'Nakit işlemleri'),
    ('Satış danışmanı', None, 'Müşteri ilişkileri', 'Ürün tanıtımı'),
    ('Garson', None, 'Sipariş alma', 'Masa servisi'),
    ('Aşçı', None, 'Menü hazırlama', 'Gıda hijyeni'),
    ('Barista', None, 'Espresso hazırlama', 'Süt köpürtme'),
    ('Bankacı', 'İşletme', 'Kredi işlemleri', 'Müşteri yönetimi'),
    ('Muhasebeci', 'Muhasebe', 'Genel muhasebe', 'E-Fatura'),
    ('Finans uzmanı', 'Finans', 'Finansal analiz', 'Bütçe planlama'),
    ('Denetçi', 'İktisat', 'Finansal denetim', 'Risk değerlendirmesi'),
    ('Sigortacı', None, 'Poliçe düzenleme', 'Hasar yönetimi'),
    ('Öğretmen', 'Sınıf Öğretmenliği', 'Sınıf yönetimi', 'Ders planlama'),
    ('Psikolog', 'Psikoloji', 'Psikolojik değerlendirme', 'Görüşme teknikleri'),
    ('Akademisyen', 'Sosyoloji', 'Akademik yazım', 'Araştırma yöntemleri'),
    ('Sosyal hizmet uzmanı', 'Sosyal Hizmet', 'Vaka yönetimi', 'Sosyal değerlendirme'),
    ('Tercüman', 'Mütercim Tercümanlık', 'Yazılı çeviri', 'Terminoloji yönetimi'),
    ('Mimar', 'Mimarlık', 'AutoCAD', 'Teknik çizim'),
    ('Elektrik mühendisi', 'Elektrik Mühendisliği', 'Devre tasarımı', 'Elektrik sistemleri'),
    ('Makine mühendisi', 'Makine Mühendisliği', 'SolidWorks', 'Mekanik tasarım'),
    ('Teknisyen', None, 'Arıza tespiti', 'Bakım onarım'),
    ('Elektrikçi', None, 'Elektrik tesisatı', 'Kablo montajı'),
    ('Yazılımcı', 'Bilgisayar Mühendisliği', 'Python', 'Git'),
    ('Veri analisti', 'Yönetim Bilişim Sistemleri', 'SQL', 'Power BI'),
    ('Grafik tasarımcı', None, 'Photoshop', 'Tipografi'),
    ('Siber güvenlik uzmanı', None, 'Ağ güvenliği', 'Olay müdahalesi'),
    ('İş analisti', 'Yönetim Bilişim Sistemleri', 'Süreç analizi', 'Raporlama'),
]

REFERENCE_DATE = date(2026, 12, 14)


def make_job(case):
    role, department, first, second = case
    return {
        'baslik': role, 'gereken_yetenekler': [first, second],
        'min_deneyim_yil': 1, 'egitim_seviyesi': 'Lisans' if department else None,
        'kabul_edilen_egitim_bolumleri': [department] if department else [],
        'kabul_edilen_pozisyonlar': [role], 'min_ilgili_deneyim_ay': 12,
        'kritik_kriterler': ['zorunlu_beceriler', 'deneyim_uyumu'],
    }


def make_candidate(case):
    role, department, first, second = case
    return {
        'cv_metni': f'Beceriler:\n{first}\n{second}',
        'beceri_profili': [],
        'egitim_detaylari': [{'seviye': 'Lisans', 'bolum': department, 'durum': 'Tamamlandı'}] if department else [],
        'deneyim_ozeti': {'profesyonel_deneyim_ay': 24},
        'deneyim_detaylari': [{'pozisyon': role, 'deneyim_turu': 'Profesyonel deneyim', 'baslangic_yili': 2022, 'baslangic_ayi': 1, 'bitis_yili': 2024, 'bitis_ayi': 1, 'sure_ay': 24, 'durum': 'Tamamlandı'}],
    }


@pytest.mark.parametrize('case', PROFESSIONS, ids=[c[0] for c in PROFESSIONS])
def test_profession_matches(case):
    result = match_professional_job(make_candidate(case), make_job(case), reference_date=REFERENCE_DATE)
    assert result['zorunlu_beceriler']['eslesen'] == list(case[2:])
    assert result['puanlama']['uyum_yuzdesi'] == 100
    assert result['mesleki_uygunluk']['durum'] == 'Karşılanıyor'
    assert result['aciklama']['mesleki_uygunluk']['durum'] == 'Karşılanıyor'


def case_for(role):
    return next(case for case in PROFESSIONS if case[0] == role)


@pytest.mark.parametrize('role', ['Hemşire', 'Diş hekimi', 'Mimar'])
def test_wrong_degree_alone_blocks_professional_match(role):
    case = case_for(role)
    candidate = make_candidate(case)
    candidate['egitim_detaylari'][0]['bolum'] = 'Astronomi'
    result = match_professional_job(candidate, make_job(case), reference_date=REFERENCE_DATE)
    checks = result['mesleki_uygunluk']
    assert result['puanlama']['uyum_yuzdesi'] == 100
    assert checks['egitim_bolumu']['durum'] == 'Karşılanmıyor'
    assert checks['ilgili_deneyim']['durum'] == 'Karşılanıyor'
    assert checks['durum'] == 'Karşılanmıyor'
    assert result['aciklama']['mesleki_uygunluk']['durum'] == 'Karşılanmıyor'


@pytest.mark.parametrize('role', ['Kasiyer', 'Hemşire'])
@pytest.mark.parametrize('months, expected', [(11, 'Karşılanmıyor'), (12, 'Karşılanıyor')])
def test_relevant_experience_boundary(role, months, expected):
    case = case_for(role)
    candidate = make_candidate(case)
    record = candidate['deneyim_detaylari'][0]
    record.update(bitis_yili=2023 if months == 12 else 2022, bitis_ayi=1 if months == 12 else 12, sure_ay=months)
    candidate['deneyim_ozeti']['profesyonel_deneyim_ay'] = months
    result = match_professional_job(candidate, make_job(case), reference_date=REFERENCE_DATE)
    experience = result['mesleki_uygunluk']['ilgili_deneyim']
    assert experience['ilgili_deneyim_ay'] == months
    assert experience['eksik_ay'] == 12 - months
    assert experience['durum'] == expected
    assert result['mesleki_uygunluk']['durum'] == expected


def test_unrelated_experience_does_not_count():
    case = case_for('Kasiyer')
    candidate = make_candidate(case)
    candidate['deneyim_detaylari'][0]['pozisyon'] = 'Arşiv görevlisi'
    result = match_professional_job(candidate, make_job(case), reference_date=REFERENCE_DATE)
    assert result['puanlama']['uyum_yuzdesi'] == 100
    assert result['mesleki_uygunluk']['ilgili_deneyim']['durum'] == 'Karşılanmıyor'
    assert result['mesleki_uygunluk']['durum'] == 'Karşılanmıyor'


def test_uncertain_degree_requires_review():
    case = case_for('Diş hekimi')
    candidate = make_candidate(case)
    candidate['egitim_detaylari'][0]['durum'] = 'Belirtilmemiş'
    result = match_professional_job(candidate, make_job(case), reference_date=REFERENCE_DATE)
    assert result['mesleki_uygunluk']['egitim_bolumu']['durum'] == 'İnceleme gerekli'
    assert result['mesleki_uygunluk']['durum'] == 'İnceleme gerekli'
    assert result['aciklama']['inceleme_gerekli'] is True


def test_language_requirement_is_independent_of_skill_match():
    case = case_for('Tercüman')
    candidate = make_candidate(case)
    candidate['yabanci_dil_detaylari'] = [{'dil': 'İngilizce', 'seviye': 'B1'}]
    job = make_job(case)
    job['gereken_diller'] = [{'dil': 'English', 'seviye': 'B2'}]
    job['kritik_kriterler'].append('dil_uyumu')
    result = match_professional_job(candidate, job, reference_date=REFERENCE_DATE)
    assert result['zorunlu_beceriler']['eslesen'] == list(case[2:])
    assert result['dil_uyumu']['uyum_yuzdesi'] == 0
    assert result['mesleki_uygunluk']['durum'] == 'Karşılanmıyor'


def test_expired_certificate_cannot_satisfy_critical_requirement():
    case = case_for('Aşçı')
    candidate = make_candidate(case)
    candidate['sertifika_detaylari'] = [{'ad': 'Hijyen belgesi', 'durum': 'Geçersiz/Süresi dolmuş', 'gecerlilik_tarihi': '2020-01-01'}]
    job = make_job(case)
    job['gereken_sertifikalar'] = ['Hijyen belgesi']
    job['kritik_kriterler'].append('sertifika_uyumu')
    result = match_professional_job(candidate, job, reference_date=REFERENCE_DATE)
    assert result['sertifika_uyumu']['uyum_yuzdesi'] == 0
    assert result['mesleki_uygunluk']['durum'] == 'Karşılanmıyor'


@pytest.mark.parametrize('role', ['Kasiyer', 'Diş hekimi'])
def test_ranking_prioritizes_qualification_over_higher_score(role):
    case = case_for(role)
    candidate = make_candidate(case)
    good = make_job(case)
    good.update(min_deneyim_yil=3, kritik_kriterler=['zorunlu_beceriler'])
    bad = make_job(case)
    bad.update(baslik='Farklı pozisyon', kabul_edilen_pozisyonlar=['Arşiv görevlisi'])
    review = make_job(case)
    review.update(baslik='Belirsiz pozisyon', gereken_diller=[{'dil': 'İngilizce', 'seviye': 'B2'}], kritik_kriterler=['dil_uyumu'])
    inactive = {**good, 'baslik': 'Pasif ilan', 'aktif_mi': 0}
    results = rank_jobs(candidate, [bad, inactive, review, good], reference_date=REFERENCE_DATE)
    assert [r['ilan']['baslik'] for r in results] == [role, 'Belirsiz pozisyon', 'Farklı pozisyon']
    assert results[0]['puanlama']['uyum_yuzdesi'] < results[-1]['puanlama']['uyum_yuzdesi']
    assert [r['mesleki_uygunluk']['durum'] for r in results] == ['Karşılanıyor', 'İnceleme gerekli', 'Karşılanmıyor']
