import re
import unicodedata
from datetime import date
from cv_sections import split_cv_sections


def normalize(text):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', text).casefold().replace('i\u0307', 'i').replace('ı', 'i')).strip()


CREDENTIAL = r'\b(?:sertifika\w*|certificate\w*|certification\w*|katilim belgesi|başari belgesi|eğitim belgesi|mesleki yeterlilik\w*|ruhsat\w*|ehliyet\w*|professional licen[cs]e|qualification certificate)\b'
UNCERTAIN = r'\b(?:almadim|almayi planliyorum|almak istiyorum|henüz|yok|yoktur|değilim|planliyorum|hedefliyorum|required|requirement|planning|want to|not certified|no certificate|not completed|will obtain)\b'
META = re.compile(r'^(kurum|veren kurum|issuer|issued by|provider|tarih|date|issue date|veriliş tarihi|geçerlilik tarihi|son geçerlilik tarihi|expiry|expiration date|valid until)\s*+:\s*+(.+)$', re.I)


def credential_type(text, section):
    key = normalize(text)
    if re.search(r'\b(?:ruhsat\w*|ehliyet\w*|licen[cs]e\w*)\b', key):
        return 'Lisans/Ruhsat'
    if section == 'qualifications' or re.search(r'\bmesleki yeterlilik\w*\b', key):
        return 'Mesleki yeterlilik'
    if re.search(CREDENTIAL, key):
        return 'Sertifika/Belge'
    if re.search(r'\b(?:eğitim\w*|kurs\w*|course\w*|training)\b', key):
        return 'Eğitim/Kurs'
    return 'Belirtilmemiş'


def extract_certificate_records(cv_text, reference_date=None):
    reference_date = reference_date or date.today()
    sections = split_cv_sections(cv_text)
    records = []
    for section in ('certificates', 'qualifications', 'education', 'experience', 'summary', 'other'):
        current = None
        for raw in sections.get(section, []):
            line = raw.strip(' \t•–—-')
            key = normalize(line)
            if not key:
                continue
            if re.search(UNCERTAIN, key) or any(x in key for x in ('temsili cv', 'örnek cv', 'test amaciyla', 'tüm haklari saklidir')):
                current = None
                continue
            parts = [p.strip() for p in line.split('|') if p.strip()]
            for part in parts:
                meta = META.fullmatch(part)
                if meta:
                    if current is None:
                        continue
                    label, value = normalize(meta[1]), meta[2].strip()
                    field = 'kurum' if label in ('kurum', 'veren kurum', 'issuer', 'issued by', 'provider') else 'gecerlilik_tarihi' if label in ('geçerlilik tarihi', 'son geçerlilik tarihi', 'expiry', 'expiration date', 'valid until') else 'verilis_tarihi'
                    if current[field] is None:
                        current[field] = value
                    elif current[field] != value:
                        current['celiskili_bilgi'] = True
                    if raw not in current['kanitlar']:
                        current['kanitlar'].append(raw)
                    continue
                if section not in ('certificates', 'qualifications') and not re.search(CREDENTIAL, normalize(part)):
                    current = None
                    continue
                if not any(c.isalpha() for c in part):
                    continue
                current = {'ad': part, 'tur': credential_type(part, section), 'kurum': None, 'verilis_tarihi': None, 'gecerlilik_tarihi': None, 'durum': 'Beyan edilmiş', 'celiskili_bilgi': False, 'kanitlar': [raw]}
                if re.search(r'\b(?:devam ediyor|ongoing|in progress|incomplete|tamamlanmadi)\b', normalize(part)):
                    current['durum'] = 'Devam ediyor/Tamamlanmamış'
                elif re.search(r'\b(?:expired|süresi dolmuş|geçersiz)\b', normalize(part)):
                    current['durum'] = 'Geçersiz/Süresi dolmuş'
                records.append(current)
    unique = {}
    for record in records:
        expiry = record['gecerlilik_tarihi']
        if expiry and not record['celiskili_bilgi']:
            try:
                end = date.fromisoformat(expiry)
            except ValueError:
                end = None
            if end and end < reference_date:
                record['durum'] = 'Geçersiz/Süresi dolmuş'
        key = tuple(normalize(str(record[k])) for k in ('ad', 'kurum', 'verilis_tarihi', 'gecerlilik_tarihi', 'durum'))
        if key in unique:
            for evidence in record['kanitlar']:
                if evidence not in unique[key]['kanitlar']:
                    unique[key]['kanitlar'].append(evidence)
            unique[key]['celiskili_bilgi'] |= record['celiskili_bilgi']
        else:
            unique[key] = record
    return list(unique.values())


def detect_certificates(cv_text):
    return list(dict.fromkeys(r['ad'] for r in extract_certificate_records(cv_text) if r['durum'] == 'Beyan edilmiş'))
