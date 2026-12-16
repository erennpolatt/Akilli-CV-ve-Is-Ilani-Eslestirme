from collections.abc import Mapping
import math
import re
import unicodedata


def normalize_requirement(value):
    return ' '.join(unicodedata.normalize('NFKC', value).replace('İ', 'i').casefold().replace('ı', 'i').split())


def parse_skills(value):
    if value is None:
        return []
    if isinstance(value, str):
        value = re.split(r'[,;\n]+', value)
    if not isinstance(value, (list, tuple)):
        raise ValueError('Beceriler metin veya liste olmalıdır.')
    result = {}
    for item in value:
        if not isinstance(item, str):
            raise ValueError('Beceri metin olmalıdır.')
        item = item.strip()
        key = normalize_requirement(item)
        if key:
            result.setdefault(key, item)
    return list(result.values())


def optional_text(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError('Metin alanı geçersiz.')
    return value.strip() or None


def experience_months(value):
    if value is None or value == '':
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError('Deneyim yılı geçersiz.')
    try:
        years = float(value)
    except (ValueError, OverflowError) as error:
        raise ValueError('Deneyim yılı geçersiz.') from error
    if not math.isfinite(years) or years < 0 or not math.isfinite(years * 12):
        raise ValueError('Deneyim yılı geçersiz.')
    return math.ceil(years * 12)


def analyze_job(job):
    if not isinstance(job, Mapping):
        raise ValueError('İş ilanı sözlük biçiminde olmalıdır.')
    title = optional_text(job.get('baslik'))
    if not title:
        raise ValueError('İlan başlığı boş olamaz.')
    required = parse_skills(job.get('gereken_yetenekler'))
    keys = {normalize_requirement(skill) for skill in required}
    preferred = [skill for skill in parse_skills(job.get('tercih_edilen_yetenekler')) if normalize_requirement(skill) not in keys]
    active = job.get('aktif_mi', 1)
    if active not in (0, 1):
        raise ValueError('Aktif ilan değeri 0 veya 1 olmalıdır.')
    return {
        'id': job.get('id'),
        'baslik': title,
        'sirket': optional_text(job.get('sirket')),
        'departman': optional_text(job.get('departman')),
        'lokasyon': optional_text(job.get('lokasyon')),
        'calisma_sekli': optional_text(job.get('calisma_sekli')),
        'deneyim_seviyesi': optional_text(job.get('deneyim_seviyesi')),
        'min_deneyim_ay': experience_months(job.get('min_deneyim_yil')),
        'egitim_seviyesi': optional_text(job.get('egitim_seviyesi')),
        'gereken_yetenekler': required,
        'tercih_edilen_yetenekler': preferred,
        'aciklama': optional_text(job.get('aciklama')),
        'maas_araligi': optional_text(job.get('maas_araligi')),
        'aktif_mi': bool(active),
        'olusturulma_tarihi': optional_text(job.get('olusturulma_tarihi')),
    }
