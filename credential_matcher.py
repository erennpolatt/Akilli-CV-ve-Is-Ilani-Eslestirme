from collections.abc import Mapping
from datetime import date
from language_analyzer import LOOKUP
from job_analyzer import normalize_requirement, parse_skills


CEFR = {level: i for i, level in enumerate(('a1', 'a2', 'b1', 'b2', 'c1', 'c2'))}


def language_key(name):
    key = normalize_requirement(name)
    return normalize_requirement(LOOKUP.get(key, key))


def prepare_credentials(job):
    languages = job.get('gereken_diller')
    if languages is None:
        languages = []
    if not isinstance(languages, (list, tuple)):
        raise ValueError('Dil şartları liste olmalıdır.')
    unique = {}
    for item in languages:
        if not isinstance(item, Mapping) or not isinstance(item.get('dil'), str) or not item['dil'].strip():
            raise ValueError('Dil adı gereklidir.')
        level = item.get('seviye')
        if level is not None and (not isinstance(level, str) or normalize_requirement(level) not in CEFR):
            raise ValueError('Dil şartı A1-C2 veya None olmalıdır.')
        key = language_key(item['dil'])
        level = level.upper().strip() if level else None
        previous = unique.get(key)
        if previous is None or CEFR.get(normalize_requirement(level or ''), -1) > CEFR.get(normalize_requirement(previous['seviye'] or ''), -1):
            unique[key] = {'dil': item['dil'].strip(), 'seviye': level}
    return {'gereken_diller': list(unique.values()), 'gereken_sertifikalar': parse_skills(job.get('gereken_sertifikalar'))}


def aggregate(details):
    if not details:
        return {'durum': 'Aranmıyor', 'uyum_yuzdesi': None, 'inceleme_gerekli': False, 'detaylar': []}
    scores = [item['uyum_yuzdesi'] for item in details]
    review = any(item['inceleme_gerekli'] for item in details)
    score = None if any(s is None for s in scores) else round(sum(scores) / len(scores), 2)
    status = 'Belirsiz' if score is None else 'Karşılanıyor' if score == 100 else 'Karşılanmıyor'
    return {'durum': status, 'uyum_yuzdesi': score, 'inceleme_gerekli': review, 'detaylar': details}


def language_match(candidate, job):
    details = []
    records = candidate.get('yabanci_dil_detaylari') or []
    for requirement in prepare_credentials(job)['gereken_diller']:
        matches = [r for r in records if isinstance(r.get('dil'), str) and language_key(r['dil']) == language_key(requirement['dil'])]
        levels = {normalize_requirement(r.get('seviye') or '') for r in matches}
        result = {**requirement, 'aday_seviyeleri': sorted(levels), 'durum': 'Belirsiz', 'uyum_yuzdesi': None, 'inceleme_gerekli': True}
        if not matches:
            result['durum'] = 'Kanıt yok'
        elif len(levels) == 1 and 'çelişkili beyan' not in levels:
            level = next(iter(levels))
            required = requirement['seviye']
            if required is None and level in CEFR or required is None and level == 'ana dil':
                result.update(durum='Karşılanıyor', uyum_yuzdesi=100, inceleme_gerekli=False)
            elif required is not None and level in CEFR:
                meets = CEFR[level] >= CEFR[required.lower()]
                result.update(durum='Karşılanıyor' if meets else 'Karşılanmıyor', uyum_yuzdesi=100 if meets else 0, inceleme_gerekli=False)
        details.append(result)
    return aggregate(details)


def certificate_match(candidate, job, *, reference_date=None):
    reference_date = reference_date or date.today()
    details = []
    for name in prepare_credentials(job)['gereken_sertifikalar']:
        records = [r for r in candidate.get('sertifika_detaylari') or [] if isinstance(r.get('ad'), str) and normalize_requirement(r['ad']) == normalize_requirement(name)]
        result = {'ad': name, 'durum': 'Kanıt yok', 'uyum_yuzdesi': None, 'inceleme_gerekli': True, 'dogrulandi': False}
        states = []
        for record in records:
            status = record.get('durum')
            if record.get('celiskili_bilgi'):
                states.append('Belirsiz')
                continue
            expiry = record.get('gecerlilik_tarihi')
            issued = record.get('verilis_tarihi')
            try:
                end = date.fromisoformat(expiry) if expiry else None
                start = date.fromisoformat(issued) if issued else None
            except (ValueError, TypeError):
                states.append('Belirsiz')
                continue
            if start and (start > reference_date or end and start > end):
                states.append('Belirsiz')
            elif status == 'Geçersiz/Süresi dolmuş' or end and end < reference_date:
                states.append('Geçersiz')
            elif status == 'Devam ediyor/Tamamlanmamış':
                states.append('Tamamlanmamış')
            elif status == 'Beyan edilmiş':
                states.append('Beyan eşleşiyor' if end else 'Geçerlilik belirsiz')
            else:
                states.append('Belirsiz')
        if states:
            result['durum'] = states[0] if len(set(states)) == 1 else 'Belirsiz'
            if result['durum'] == 'Beyan eşleşiyor':
                result['uyum_yuzdesi'] = 100
            elif result['durum'] in ('Geçersiz', 'Tamamlanmamış'):
                result.update(uyum_yuzdesi=0, inceleme_gerekli=False)
        details.append(result)
    return aggregate(details)
