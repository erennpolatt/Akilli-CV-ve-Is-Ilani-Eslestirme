from datetime import date
import pytest
from credential_matcher import language_match, certificate_match, prepare_credentials
from language_analyzer import extract_language_records
from certificate_analyzer import extract_certificate_records
import matching_engine as me


@pytest.mark.parametrize('level,score', [('A1',0),('B1',0),('B2',100),('C1',100),('C2',100),('Akıcı',None),('Ana dil',None),('Belirtilmemiş',None),('Çelişkili beyan',None)])
def test_language_levels(level,score):
    candidate={'yabanci_dil_detaylari':[{'dil':'İngilizce','seviye':level}]}
    assert language_match(candidate,{'gereken_diller':[{'dil':'English','seviye':'B2'}]})['uyum_yuzdesi']==score


def test_real_language_parser():
    records=extract_language_records('English C1\nAlmanca A2')
    job={'gereken_diller':[{'dil':'İngilizce','seviye':'B2'},{'dil':'German','seviye':'B1'}]}
    assert language_match({'yabanci_dil_detaylari':records},job)['uyum_yuzdesi']==50


def test_duplicate_language():
    assert prepare_credentials({'gereken_diller':[{'dil':'English','seviye':'B1'},{'dil':'İngilizce','seviye':'C1'}]})['gereken_diller']==[{'dil':'İngilizce','seviye':'C1'}]


@pytest.mark.parametrize('invalid', ['English',[{'dil':'English','seviye':'D1'}],[{'seviye':'B2'}]])
def test_invalid_language(invalid):
    with pytest.raises(ValueError):
        prepare_credentials({'gereken_diller':invalid})


def test_no_requirements():
    assert language_match({}, {})['durum']==certificate_match({}, {})['durum']=='Aranmıyor'


def test_missing_language():
    assert language_match({}, {'gereken_diller':[{'dil':'English','seviye':'B2'}]})['detaylar'][0]['durum']=='Kanıt yok'


def test_exam_not_automatically_converted():
    records=extract_language_records('IELTS 7.5')
    assert language_match({'yabanci_dil_detaylari':records},{'gereken_diller':[{'dil':'English','seviye':'B2'}]})['uyum_yuzdesi'] is None


@pytest.mark.parametrize('expiry,status,conflict,score', [('2030-01-01','Beyan edilmiş',False,100),('2020-01-01','Beyan edilmiş',False,0),(None,'Beyan edilmiş',False,None),('2030','Beyan edilmiş',False,None),('2030-01-01','Beyan edilmiş',True,None),('2030-01-01','Devam ediyor/Tamamlanmamış',False,0),('2030-01-01','Geçersiz/Süresi dolmuş',False,0)])
def test_certificate(expiry,status,conflict,score):
    record={'ad':'İlk Yardım Sertifikası','durum':status,'gecerlilik_tarihi':expiry,'celiskili_bilgi':conflict}
    result=certificate_match({'sertifika_detaylari':[record]},{'gereken_sertifikalar':'İlk yardım sertifikası'},reference_date=date(2026,1,1))
    assert result['uyum_yuzdesi']==score
    assert not result['detaylar'][0]['dogrulandi']


def test_real_certificate_parser():
    records=extract_certificate_records('Sertifikalar\nİlk Yardım Sertifikası\nGeçerlilik tarihi: 2030-01-01',reference_date=date(2026,1,1))
    assert certificate_match({'sertifika_detaylari':records},{'gereken_sertifikalar':['İlk Yardım Sertifikası']},reference_date=date(2026,1,1))['uyum_yuzdesi']==100


def test_missing_certificate():
    assert certificate_match({}, {'gereken_sertifikalar':'İlk Yardım Sertifikası'})['uyum_yuzdesi'] is None


def test_integration(monkeypatch):
    monkeypatch.setattr(me,'hybrid_skill_analysis',lambda *a,**k: [])
    candidate={'cv_metni':'English B2','yabanci_dil_detaylari':extract_language_records('English B2')}
    result=me.match_analyzed_cv(candidate,{'baslik':'Hemşire','gereken_diller':[{'dil':'English','seviye':'B1'}]})
    assert result['dil_uyumu']['uyum_yuzdesi']==100 and result['sertifika_uyumu']['durum']=='Aranmıyor'
