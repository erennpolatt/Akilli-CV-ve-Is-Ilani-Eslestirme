import re
from cv_sections import split_cv_sections
from skill_analyzer import normalize_skill, is_uncertain_skill


ACTIVITY_TYPES = {
    'projects': 'Proje',
    'volunteering': 'Gönüllülük',
    'achievements': 'Başarı',
    'publications': 'Yayın',
    'activities': 'Topluluk faaliyeti',
}

FIELDS = {
    'görev': 'gorev', 'rol': 'gorev', 'role': 'gorev',
    'kurum': 'kurum', 'organization': 'kurum',
    'açıklama': 'aciklama', 'description': 'aciklama',
    'tarih': 'tarih', 'date': 'tarih',
    'beceriler': 'beceriler', 'teknolojiler': 'beceriler',
    'skills': 'beceriler', 'technologies': 'beceriler',
}


def extract_activity_records(cv_text):
    sections = split_cv_sections(cv_text)
    records = []
    for section, category in ACTIVITY_TYPES.items():
        current = None
        for line in sections.get(section, []):
            text = line.strip(' \t•–—-*')
            if not text or is_uncertain_skill(text) or re.search(
                r'\b(?:planliyorum|istiyorum|katilmadim|yapmadim|planning|not completed|did not|will participate)\b',
                normalize_skill(text),
            ):
                current = None
                continue
            parts = [p.strip() for p in text.split('|') if p.strip()]
            for part in parts:
                label, sep, value = part.partition(':')
                field = FIELDS.get(label.strip().casefold()) if sep else None
                if field:
                    if current is None or not value.strip():
                        continue
                    value = value.strip()
                    if field == 'beceriler':
                        for skill in re.split(r'[,;]', value):
                            skill = skill.strip()
                            if skill and not is_uncertain_skill(skill) and skill not in current[field]:
                                current[field].append(skill)
                    else:
                        current[field] = value
                else:
                    if sep and normalize_skill(label) in ('proje', 'project', 'faaliyet', 'activity'):
                        part = value.strip()
                    if not part:
                        continue
                    current = {'ad': part, 'tur': category, 'gorev': None, 'kurum': None,
                               'aciklama': None, 'tarih': None, 'beceriler': [], 'kanitlar': []}
                    records.append(current)
                if current is not None and line not in current['kanitlar']:
                    current['kanitlar'].append(line)
    unique = []
    for record in records:
        if record not in unique:
            unique.append(record)
    return unique
