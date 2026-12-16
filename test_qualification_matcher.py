import pytest
from qualification_matcher import education_match, experience_match
from education_analyzer import extract_education_records
from experience_analyzer import summarize_experience


@pytest.mark.parametrize('required,level,status,expected', [
    ('Lisans','Lisans','Tamamlandı','Karşılanıyor'),
    ('Lisans','Yüksek Lisans','Tamamlandı','Karşılanıyor'),
    ('Lisans','Ön Lisans','Tamamlandı','Karşılanmıyor'),
    ('Lisans','Lisans','Devam ediyor','Karşılanmıyor'),
    ('Lisans','Lisans','Tamamlanmamış','Karşılanmıyor'),
    ('Lisans','Lisans','Belirtilmemiş','Belirsiz'),
    ('Bachelor’s degree','Lisans','Tamamlandı','Karşılanıyor'),
    ('PhD','Doktora','Tamamlandı','Karşılanıyor'),
    ('Yüksek Lisans','Lisans','Tamamlandı','Karşılanmıyor'),
    ('Lise','Lisans','Tamamlandı','Karşılanıyor'),
    ('Ön Lisans','Associate degree','Tamamlandı','Karşılanıyor'),
    ('Uzmanlık','Doktora','Tamamlandı','Belirsiz'),
    (None,'Lisans','Tamamlandı','Aranmıyor'),
])
def test_education(required,level,status,expected):
    assert education_match({'egitim_detaylari':[{'seviye':level,'durum':status}]},{'egitim_seviyesi':required})['durum']==expected


def test_no_education():
    assert education_match({}, {'egitim_seviyesi':'Lisans'})['uyum_yuzdesi'] is None


def test_intern_student():
    result=education_match({'egitim_detaylari':[{'seviye':'Lisans','durum':'Devam ediyor'}]}, {'egitim_seviyesi':'Lisans','deneyim_seviyesi':'Stajyer'})
    assert result['inceleme_gerekli'] and result['uyum_yuzdesi'] is None


def test_completed_lower_ongoing_higher():
    records=[{'seviye':'Lisans','durum':'Tamamlandı'},{'seviye':'Yüksek Lisans','durum':'Devam ediyor'}]
    assert education_match({'egitim_detaylari':records},{'egitim_seviyesi':'Lisans'})['uyum_yuzdesi']==100


@pytest.mark.parametrize('required,known,score,missing', [(36,24,66.67,12),(12,24,100,0),(12,0,0,12),(12,None,None,None),(0,None,None,0),(None,12,None,None)])
def test_experience(required,known,score,missing):
    result=experience_match({'deneyim_ozeti':{'profesyonel_deneyim_ay':known}}, {'min_deneyim_ay':required})
    assert result['uyum_yuzdesi']==score and result['eksik_ay']==missing


def test_intern_not_professional():
    result=experience_match({'deneyim_ozeti':{'staj_suresi_ay':24,'gonulluluk_suresi_ay':12}}, {'min_deneyim_ay':24})
    assert result['uyum_yuzdesi'] is None and result['staj_suresi_ay']==24


def test_partial_evidence():
    result=experience_match({'deneyim_ozeti':{'profesyonel_deneyim_ay':12},'deneyim_detaylari':[{'deneyim_turu':'Profesyonel deneyim','sure_ay':None}]},{'min_deneyim_ay':24})
    assert result['durum']=='Kısmi kanıt' and result['inceleme_gerekli']


def test_invalid_months():
    assert experience_match({'deneyim_ozeti':{'profesyonel_deneyim_ay':True}},{'min_deneyim_ay':12})['uyum_yuzdesi'] is None


def test_real_education_parser():
    records=extract_education_records('Eğitim\nLisans mezunu')
    assert education_match({'egitim_detaylari':records},{'egitim_seviyesi':'Lisans'})['uyum_yuzdesi']==100


def test_overlap_not_double_counted():
    records=[{'deneyim_turu':'Profesyonel deneyim','baslangic_yili':2020,'baslangic_ayi':1,'bitis_yili':2022,'bitis_ayi':1,'sure_ay':24}, {'deneyim_turu':'Profesyonel deneyim','baslangic_yili':2021,'baslangic_ayi':1,'bitis_yili':2023,'bitis_ayi':1,'sure_ay':24}]
    result=experience_match({'deneyim_ozeti':summarize_experience(records),'deneyim_detaylari':records},{'min_deneyim_ay':48})
    assert result['profesyonel_deneyim_ay']==36 and result['uyum_yuzdesi']==75
