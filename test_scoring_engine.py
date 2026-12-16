import pytest
from scoring_engine import calculate_score, DEFAULT_WEIGHTS


def skills(exact=0, possible=0, missing=0):
    return {'toplam': exact+possible+missing, 'eslesen': list(range(exact)), 'olasi': list(range(possible)), 'yetersiz_kanit': list(range(missing))}


def qual(score=None, status='Aranmıyor', review=False, **extra):
    return {'durum': status, 'uyum_yuzdesi': score, 'inceleme_gerekli': review, **extra}


def match(**extra):
    return {**{k: skills() if k.endswith('beceriler') else qual() for k in DEFAULT_WEIGHTS}, **extra}


@pytest.mark.parametrize('exact,possible,missing,expected,low,high', [(1,0,0,100,100,100),(0,1,0,50,0,100),(0,0,1,0,0,0),(1,1,2,37.5,25,50),(2,0,1,66.67,66.67,66.67)])
def test_skill_scores(exact,possible,missing,expected,low,high):
    result=calculate_score(match(zorunlu_beceriler=skills(exact,possible,missing)))
    assert (result['uyum_yuzdesi'],result['alt_puan'],result['ust_puan'])==(expected,low,high)


def test_weights_renormalize():
    result=calculate_score(match(zorunlu_beceriler=skills(1),tercih_edilen_beceriler=skills(missing=1)))
    assert result['uyum_yuzdesi']==80
    assert result['kriterler']['zorunlu_beceriler']['etkin_agirlik']==80


def test_unknown_keeps_weight():
    result=calculate_score(match(zorunlu_beceriler=skills(1),egitim_uyumu=qual(None,'Belirsiz',True)))
    assert result['uyum_yuzdesi']==72.73 and result['ust_puan']==100 and result['inceleme_gerekli']


def test_no_criteria():
    assert calculate_score(match())['uyum_yuzdesi'] is None


def test_custom_weights():
    result=calculate_score(match(zorunlu_beceriler=skills(1),tercih_edilen_beceriler=skills(missing=1)),weights={'zorunlu_beceriler':3,'tercih_edilen_beceriler':1})
    assert result['uyum_yuzdesi']==75


def test_possible_credit():
    assert calculate_score(match(zorunlu_beceriler=skills(possible=1)),possible_credit=.25)['uyum_yuzdesi']==25


@pytest.mark.parametrize('value',[-1,1,2,float('nan'),float('inf'),True,'0.5'])
def test_invalid_credit(value):
    with pytest.raises(ValueError): calculate_score(match(),possible_credit=value)


@pytest.mark.parametrize('weights',[{'x':1},{'egitim_uyumu':-1},{'egitim_uyumu':float('nan')},{'egitim_uyumu':True},{k:0 for k in DEFAULT_WEIGHTS},[]])
def test_invalid_weights(weights):
    with pytest.raises(ValueError): calculate_score(match(),weights=weights)


def test_partial_experience():
    result=calculate_score(match(deneyim_uyumu=qual(50,'Kısmi kanıt',True)))
    assert (result['alt_puan'],result['uyum_yuzdesi'],result['ust_puan'])==(50,50,100)


def test_mixed_language_details():
    group=qual(None,'Belirsiz',True,detaylar=[qual(100,'Karşılanıyor'),qual(None,'Kanıt yok',True),qual(0,'Karşılanmıyor')])
    result=calculate_score(match(dil_uyumu=group))
    assert result['uyum_yuzdesi']==33.33 and result['ust_puan']==66.67


def test_certificate_review():
    result=calculate_score(match(sertifika_uyumu=qual(100,'Beyan eşleşiyor',True)))
    assert result['uyum_yuzdesi']==100 and result['inceleme_gerekli']


def test_zero_weight():
    result=calculate_score(match(zorunlu_beceriler=skills(1)),weights={'zorunlu_beceriler':0})
    assert result['uyum_yuzdesi'] is None


def test_invalid_skill_count():
    group=skills(1); group['toplam']=2
    with pytest.raises(ValueError): calculate_score(match(zorunlu_beceriler=group))


def test_invalid_qualification_score():
    with pytest.raises(ValueError): calculate_score(match(egitim_uyumu=qual(101,'Karşılanıyor')))


def test_all_weights():
    result=calculate_score(match(zorunlu_beceriler=skills(1),tercih_edilen_beceriler=skills(missing=1),deneyim_uyumu=qual(50,'Karşılanmıyor'),egitim_uyumu=qual(100,'Karşılanıyor'),dil_uyumu=qual(0,'Karşılanmıyor'),sertifika_uyumu=qual(100,'Karşılanıyor',True)))
    assert result['uyum_yuzdesi']==72.5


def test_integration(monkeypatch):
    import matching_engine as me
    monkeypatch.setattr(me,'hybrid_skill_analysis',lambda *a,**k:[{'beceri':'Python','durum':me.EXACT}])
    result=me.match_analyzed_cv({'cv_metni':'Python'},{'baslik':'Örnek','gereken_yetenekler':'Python'})
    assert result['puanlama']['uyum_yuzdesi']==100
