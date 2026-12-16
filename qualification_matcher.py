from collections.abc import Mapping
from job_analyzer import normalize_requirement


LEVELS = (
    ('lise', 'high school', 'high school diploma'),
    ('ön lisans', 'önlisans', 'associate degree', "associate's degree"),
    ('lisans', 'bachelor', 'bachelor degree', "bachelor's degree", 'bsc', 'b.sc.', 'ba', 'b.a.'),
    ('yüksek lisans', 'master', 'master degree', "master's degree", 'msc', 'm.sc.', 'mba', 'ma', 'm.a.'),
    ('doktora', 'doctorate', 'phd', 'ph.d.')
)
LEVEL_INDEX = {normalize_requirement(name): i for i, names in enumerate(LEVELS) for name in names}


def education_match(candidate, job):
    required = job.get('egitim_seviyesi')
    key = normalize_requirement((required or '').replace('’', "'"))
    result = {'gereken_seviye': required, 'durum': 'Belirsiz', 'uyum_yuzdesi': None, 'tamamlanan_seviye': None, 'inceleme_gerekli': True}
    if key in ('', 'belirtilmedi', 'belirtilmemiş', 'aranmıyor', 'not required'):
        return dict(result, durum='Aranmıyor', inceleme_gerekli=False)
    rank = LEVEL_INDEX.get(key)
    records = candidate.get('egitim_detaylari') or []
    completed = []
    uncertain = []
    ongoing = []
    for record in records:
        level = LEVEL_INDEX.get(normalize_requirement((record.get('seviye') or '').replace('’', "'")))
        status = record.get('durum')
        if level is None:
            uncertain.append(None)
        elif status == 'Tamamlandı':
            completed.append(level)
        elif status == 'Devam ediyor':
            ongoing.append(level)
        elif status != 'Tamamlanmamış':
            uncertain.append(level)
    highest = max(completed, default=None)
    if highest is not None:
        result['tamamlanan_seviye'] = LEVELS[highest][0]
    if rank is None:
        return result
    if highest is not None and highest >= rank:
        return dict(result, durum='Karşılanıyor', uyum_yuzdesi=100, inceleme_gerekli=False)
    if normalize_requirement(job.get('deneyim_seviyesi') or '') in ('stajyer', 'intern', 'internship') and any(x >= rank for x in ongoing):
        return dict(result, durum='Öğrencilik koşulu incelenmeli')
    if any(x is None or x >= rank for x in uncertain) or not records:
        return result
    return dict(result, durum='Karşılanmıyor', uyum_yuzdesi=0, inceleme_gerekli=False)


def valid_months(value):
    return value if type(value) is int and value >= 0 else None


def experience_match(candidate, job):
    required = valid_months(job.get('min_deneyim_ay'))
    summary = candidate.get('deneyim_ozeti') or {}
    known = valid_months(summary.get('profesyonel_deneyim_ay'))
    records = candidate.get('deneyim_detaylari') or []
    uncertain = any(r.get('deneyim_turu') in ('Profesyonel deneyim', 'Belirtilmemiş', None) and valid_months(r.get('sure_ay')) is None for r in records)
    result = {'gereken_ay': required, 'profesyonel_deneyim_ay': known, 'staj_suresi_ay': valid_months(summary.get('staj_suresi_ay')), 'gonulluluk_suresi_ay': valid_months(summary.get('gonulluluk_suresi_ay')), 'eksik_ay': None, 'uyum_yuzdesi': None, 'durum': 'Belirsiz', 'inceleme_gerekli': True}
    if required is None or required == 0:
        return dict(result, durum='Aranmıyor', eksik_ay=0 if required == 0 else None, inceleme_gerekli=False)
    if known is None:
        return result
    if known >= required:
        return dict(result, durum='Karşılanıyor', eksik_ay=0, uyum_yuzdesi=100, inceleme_gerekli=False)
    return dict(result, durum='Kısmi kanıt' if uncertain else 'Karşılanmıyor', eksik_ay=required-known, uyum_yuzdesi=round(100*known/required, 2), inceleme_gerekli=uncertain)


def match_qualifications(candidate, job):
    if not isinstance(candidate, Mapping):
        raise ValueError('Geçerli CV analiz çıktısı gereklidir.')
    return {'egitim_uyumu': education_match(candidate, job), 'deneyim_uyumu': experience_match(candidate, job)}
