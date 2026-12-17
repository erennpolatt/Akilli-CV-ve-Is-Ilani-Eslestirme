from datetime import date
import pytest
import job_ranker as jr
from occupation_matcher import occupation_match, relevant_experience_match


def candidate(**fields):
    return {'cv_metni': 'Örnek CV', **fields}


def education(department, status='Tamamlandı'):
    return {'bolum': department, 'durum': status}


def period(role, start, end, kind='Profesyonel deneyim'):
    return {'pozisyon': role, 'deneyim_turu': kind, 'baslangic_yili': 2020, 'baslangic_ayi': start, 'bitis_yili': 2020, 'bitis_ayi': end, 'sure_ay': end-start, 'durum': 'Tamamlandı'}


@pytest.mark.parametrize('department', ['Hemşirelik', 'Diş Hekimliği', 'Mimarlık', 'Psikoloji', 'İşletme', 'Muhasebe', 'Gıda Mühendisliği', 'Hukuk'])
def test_education(department):
    result = occupation_match(candidate(egitim_detaylari=[education(department)]), {'kabul_edilen_egitim_bolumleri': [department]}, {})
    assert result['durum'] == 'Karşılanıyor'


def test_wrong_department():
    assert occupation_match(candidate(egitim_detaylari=[education('İşletme')]), {'kabul_edilen_egitim_bolumleri': ['Hemşirelik']}, {})['durum'] == 'Karşılanmıyor'


def test_unknown_department():
    assert occupation_match(candidate(), {'kabul_edilen_egitim_bolumleri': ['Diş Hekimliği']}, {})['durum'] == 'İnceleme gerekli'


def test_student():
    assert occupation_match(candidate(egitim_detaylari=[education('Hemşirelik', 'Devam ediyor')]), {'kabul_edilen_egitim_bolumleri': ['Hemşirelik']}, {})['durum'] == 'Karşılanmıyor'


def test_no_extra_requirements():
    assert occupation_match(candidate(), {}, {})['durum'] == 'Aranmıyor'


def test_overlap_and_unrelated():
    c = candidate(deneyim_detaylari=[period('Kasiyer', 1, 7), period('Kasiyer', 4, 10), period('Hemşire', 1, 12), period('Kasiyer', 1, 12, 'Staj')])
    r = relevant_experience_match(c, ['Kasiyer'], 12, date(2026, 1, 1))
    assert r['ilgili_deneyim_ay'] == 9 and r['eksik_ay'] == 3 and r['durum'] == 'Karşılanmıyor'


def test_unknown_experience():
    assert relevant_experience_match(candidate(), ['Kasiyer'], 12)['durum'] == 'İnceleme gerekli'


def test_experience_met():
    assert relevant_experience_match(candidate(deneyim_detaylari=[period('Kasiyer', 1, 7)]), ['Kasiyer'], 6)['durum'] == 'Karşılanıyor'


def test_critical_certificate_review():
    match = {'sertifika_uyumu': {'durum': 'Karşılanıyor', 'uyum_yuzdesi': 100, 'inceleme_gerekli': True}}
    assert occupation_match(candidate(), {'kritik_kriterler': ['sertifika_uyumu']}, match)['durum'] == 'İnceleme gerekli'


def test_critical_language_failure():
    match = {'dil_uyumu': {'durum': 'Karşılanmıyor', 'uyum_yuzdesi': 0, 'inceleme_gerekli': False}}
    assert occupation_match(candidate(), {'kritik_kriterler': ['dil_uyumu']}, match)['durum'] == 'Karşılanmıyor'


def test_unknown_critical():
    with pytest.raises(ValueError):
        occupation_match(candidate(), {'kritik_kriterler': ['unknown']}, {})


@pytest.mark.parametrize('months', [-1, 1.5, True, None])
def test_invalid_months(months):
    with pytest.raises(ValueError):
        relevant_experience_match(candidate(), ['Kasiyer'], months)


def test_ranking_and_passive(monkeypatch):
    calls = []
    def fake(c, j, **kwargs):
        calls.append(j['baslik'])
        return {'ilan': j, 'mesleki_uygunluk': {'durum': j['status']}, 'puanlama': {'uyum_yuzdesi': j['score'], 'alt_puan': j['score']}}
    monkeypatch.setattr(jr, 'match_professional_job', fake)
    jobs = [{'baslik': 'A', 'status': 'Karşılanmıyor', 'score': 100}, {'baslik': 'B', 'status': 'Karşılanıyor', 'score': 60}, {'baslik': 'C', 'status': 'İnceleme gerekli', 'score': 90}, {'baslik': 'D', 'status': 'Aranmıyor', 'score': 80}, {'baslik': 'E', 'aktif_mi': 0}]
    assert [r['ilan']['baslik'] for r in jr.rank_jobs(candidate(), jobs)] == ['D', 'B', 'C', 'A']
    assert calls == ['A', 'B', 'C', 'D']


def test_empty_jobs():
    assert jr.rank_jobs(candidate(), []) == []


def test_invalid_candidate():
    with pytest.raises(ValueError):
        jr.rank_jobs({}, [])


def test_unscored():
    def result(score):
        return {'mesleki_uygunluk': {'durum': 'Aranmıyor'}, 'puanlama': {'uyum_yuzdesi': score, 'alt_puan': score}}
    assert jr.ranking_key(result(0)) < jr.ranking_key(result(None))
