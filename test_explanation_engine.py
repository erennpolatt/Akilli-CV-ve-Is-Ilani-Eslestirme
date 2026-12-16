from copy import deepcopy
import pytest
from explanation_engine import explain_match
from scoring_engine import calculate_score
from recommendation_engine import development_report


def fixture():
    empty = {'toplam': 0, 'eslesen': [], 'olasi': [], 'yetersiz_kanit': [], 'detaylar': []}
    absent = {'durum': 'Aranmıyor', 'uyum_yuzdesi': None, 'inceleme_gerekli': False}
    m = {'zorunlu_beceriler': {'toplam': 3, 'eslesen': ['POS'], 'olasi': ['Müşteri ilişkileri'], 'yetersiz_kanit': ['Stok takibi'], 'detaylar': [
        {'beceri': 'POS', 'durum': 'Birebir eslesme', 'ilgili_cv_metni': 'POS kullandım'},
        {'beceri': 'Müşteri ilişkileri', 'durum': 'Olasi eslesme', 'yontem': 'Anlamsal analiz', 'benzerlik': .81, 'ilgili_cv_metni': 'Müşterilere destek verdim'},
        {'beceri': 'Stok takibi', 'durum': 'Yetersiz kanit', 'ilgili_cv_metni': 'İlgisiz ifade'}]}, 'tercih_edilen_beceriler': empty,
        'egitim_uyumu': dict(absent), 'deneyim_uyumu': dict(absent), 'dil_uyumu': dict(absent), 'sertifika_uyumu': dict(absent)}
    return {**m, 'puanlama': calculate_score(m), **development_report(m)}


def test_score_preserved():
    m = fixture()
    r = explain_match(m)
    assert r['uyum_yuzdesi'] == 50 and r['alt_puan'] == 33.33 and r['ust_puan'] == 66.67


def test_no_mutation():
    m = fixture()
    before = deepcopy(m)
    explain_match(m)
    assert m == before


def test_loss():
    assert explain_match(fixture())['puan_kayiplari'] == [{'kriter': 'zorunlu_beceriler', 'baslik': 'Zorunlu beceriler', 'puan_kaybi': 50}]


def test_contribution():
    assert sum(c['puan_katkisi'] for c in explain_match(fixture())['kriterler']) == 50


def test_not_required():
    assert all(c['puan_kaybi'] == 0 for c in explain_match(fixture())['kriterler'] if c['durum'] == 'Aranmıyor')


def test_exact_evidence():
    assert explain_match(fixture())['beceri_kanitlari'][0]['kanit'] == 'POS kullandım'


def test_possible_evidence():
    r = explain_match(fixture())['beceri_kanitlari'][1]
    assert r['benzerlik'] == .81 and r['inceleme_gerekli']


def test_missing_evidence():
    assert explain_match(fixture())['beceri_kanitlari'][2]['kanit'] is None


def test_missing_not_definite():
    assert any('kesinleşmiş değildir' in x for x in explain_match(fixture())['inceleme_nedenleri'])


def test_strength():
    assert any('POS' in x for x in explain_match(fixture())['guclu_yonler'])


def test_recommendations():
    m = fixture()
    assert explain_match(m)['gelisim_onerileri'] == m['gelisim_onerileri']


@pytest.mark.parametrize('status', ['Karşılanmıyor', 'İnceleme gerekli', 'Karşılanıyor', 'Aranmıyor'])
def test_professional(status):
    m = fixture()
    m['mesleki_uygunluk'] = {'durum': status, 'egitim_bolumu': {'durum': status}, 'kritik_kriterler': {}, 'inceleme_gerekli': status == 'İnceleme gerekli'}
    r = explain_match(m)
    assert r['mesleki_uygunluk']['durum'] == status and r['uyum_yuzdesi'] == 50
    assert status in r['ozet']


def test_critical_failure():
    m = fixture()
    m['mesleki_uygunluk'] = {'durum': 'Karşılanmıyor', 'kritik_kriterler': {'sertifika_uyumu': 'Karşılanmıyor'}}
    assert any('Sertifikalar: Karşılanmıyor' in x for x in explain_match(m)['inceleme_nedenleri'])


def test_unscored():
    m = fixture()
    m['zorunlu_beceriler'] = m['tercih_edilen_beceriler']
    m['puanlama'] = calculate_score(m)
    assert explain_match(m)['uyum_yuzdesi'] is None


def test_disclaimer():
    assert 'işe alınma olasılığı değildir' in explain_match(fixture())['ozet']


def test_invalid():
    with pytest.raises(ValueError):
        explain_match({})


def test_uncertain_qualification():
    m = fixture()
    m['egitim_uyumu'] = {'durum': 'Belirsiz', 'uyum_yuzdesi': None, 'inceleme_gerekli': True}
    m['puanlama'] = calculate_score(m)
    r = explain_match(m)
    assert r['inceleme_gerekli'] and r['ust_puan'] > r['uyum_yuzdesi']
