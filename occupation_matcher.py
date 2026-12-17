from collections.abc import Mapping
from datetime import date

from job_analyzer import normalize_requirement, parse_skills
from experience_analyzer import calculate_total_experience


CRITICAL_FIELDS = ('zorunlu_beceriler', 'egitim_uyumu', 'deneyim_uyumu', 'dil_uyumu', 'sertifika_uyumu')


def education_field_match(candidate, fields):
    if not fields:
        return {'durum': 'Aranmıyor', 'gereken_bolumler': [], 'eslesen_bolumler': []}
    keys = {normalize_requirement(field) for field in fields}
    records = candidate.get('egitim_detaylari') or []
    completed = [r for r in records if r.get('durum') == 'Tamamlandı' and r.get('bolum')]
    matched = [r['bolum'] for r in completed if normalize_requirement(r['bolum']) in keys]
    uncertain = not records or any(not r.get('bolum') or r.get('durum') not in ('Tamamlandı', 'Tamamlanmamış', 'Devam ediyor') for r in records)
    status = 'Karşılanıyor' if matched else 'İnceleme gerekli' if uncertain else 'Karşılanmıyor'
    return {'durum': status, 'gereken_bolumler': fields, 'eslesen_bolumler': matched}


def relevant_experience_match(candidate, roles, months, reference_date=None):
    if not roles:
        if months not in (None, 0):
            raise ValueError('Mesleki deneyim için kabul edilen pozisyonlar belirtilmelidir.')
        return {'durum': 'Aranmıyor', 'gereken_ay': None, 'ilgili_deneyim_ay': None, 'eksik_ay': None}
    if type(months) is not int or months < 0:
        raise ValueError('Mesleki deneyim şartı sıfır veya pozitif tam ay olmalıdır.')
    keys = {normalize_requirement(role) for role in roles}
    records = candidate.get('deneyim_detaylari') or []
    professional = [r for r in records if r.get('deneyim_turu') == 'Profesyonel deneyim']
    relevant = [r for r in professional if r.get('pozisyon') and normalize_requirement(r['pozisyon']) in keys]
    reference_date = reference_date or date.today()
    known = calculate_total_experience(relevant, reference_date)
    uncertain = not records or any(not r.get('pozisyon') for r in professional) or any(r.get('sure_ay') is None for r in relevant) or any(r.get('deneyim_turu') in (None, 'Belirtilmemiş') for r in records)
    if months == 0:
        status = 'Aranmıyor'
    elif known is not None and known >= months:
        status = 'Karşılanıyor'
    else:
        status = 'İnceleme gerekli' if uncertain or (relevant and known is None) else 'Karşılanmıyor'
    return {'durum': status, 'gereken_ay': months, 'ilgili_deneyim_ay': known, 'eksik_ay': max(0, months-known) if known is not None else None, 'kabul_edilen_pozisyonlar': roles}


def critical_status(group, field):
    if field == 'zorunlu_beceriler':
        if group['yetersiz_kanit'] or group['olasi']:
            return 'İnceleme gerekli'
        return 'Karşılanıyor' if group['toplam'] else 'Aranmıyor'
    if group['durum'] == 'Aranmıyor':
        return 'Aranmıyor'
    if group.get('detaylar'):
        states = [critical_status(item, field) for item in group['detaylar']]
        return combine_status(states)
    if group.get('inceleme_gerekli') or group.get('uyum_yuzdesi') is None:
        return 'İnceleme gerekli'
    if group['uyum_yuzdesi'] < 100:
        return 'Karşılanmıyor'
    return 'Karşılanıyor'


def combine_status(states):
    if 'Karşılanmıyor' in states:
        return 'Karşılanmıyor'
    if 'İnceleme gerekli' in states:
        return 'İnceleme gerekli'
    if 'Karşılanıyor' in states:
        return 'Karşılanıyor'
    return 'Aranmıyor'


def occupation_match(candidate, job, match, *, reference_date=None):
    if not isinstance(candidate, Mapping) or not isinstance(job, Mapping) or not isinstance(match, Mapping):
        raise ValueError('Geçerli aday, ilan ve eşleştirme sonucu gereklidir.')
    fields = parse_skills(job.get('kabul_edilen_egitim_bolumleri'))
    roles = parse_skills(job.get('kabul_edilen_pozisyonlar'))
    critical = parse_skills(job.get('kritik_kriterler'))
    if set(critical) - set(CRITICAL_FIELDS):
        raise ValueError('Bilinmeyen kritik kriter.')
    education = education_field_match(candidate, fields)
    experience = relevant_experience_match(candidate, roles, job.get('min_ilgili_deneyim_ay'), reference_date)
    checks = {field: critical_status(match[field], field) for field in critical}
    status = combine_status([education['durum'], experience['durum'], *checks.values()])
    return {'durum': status, 'egitim_bolumu': education, 'ilgili_deneyim': experience, 'kritik_kriterler': checks, 'inceleme_gerekli': status == 'İnceleme gerekli' or 'İnceleme gerekli' in [education['durum'], experience['durum'], *checks.values()]}
