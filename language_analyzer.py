import re
import unicodedata


def normalize(text):
    return unicodedata.normalize('NFKC', text).replace('İ', 'i').casefold().replace('ı', 'i')


LANGUAGES = {
    'İngilizce': ('ingilizce', 'english'), 'Almanca': ('almanca', 'german', 'deutsch'),
    'Fransızca': ('fransizca', 'french'), 'İspanyolca': ('ispanyolca', 'spanish'),
    'İtalyanca': ('italyanca', 'italian'), 'Rusça': ('rusça', 'russian'),
    'Arapça': ('arapça', 'arabic'), 'Çince': ('çince', 'chinese', 'mandarin'),
    'Japonca': ('japonca', 'japanese'), 'Korece': ('korece', 'korean'),
    'Portekizce': ('portekizce', 'portuguese'), 'Felemenkçe': ('felemenkçe', 'dutch'),
    'Türkçe': ('türkçe', 'turkish'), 'Farsça': ('farsça', 'persian', 'farsi'),
    'Yunanca': ('yunanca', 'greek'), 'Lehçe': ('lehçe', 'polish'),
    'Ukraynaca': ('ukraynaca', 'ukrainian'), 'Hintçe': ('hintçe', 'hindi'),
    'İsveççe': ('isveççe', 'swedish'), 'Norveççe': ('norveççe', 'norwegian'),
}
LOOKUP = {normalize(alias): name for name, aliases in LANGUAGES.items() for alias in aliases}
LANG_PATTERN = re.compile(r'(?<!\w)(?:' + '|'.join(sorted(map(re.escape, LOOKUP), key=len, reverse=True)) + r')(?!\w)')
LEVELS = {'ana dil':'Ana dil','anadil':'Ana dil','native':'Ana dil','mother tongue':'Ana dil','fluent':'Akıcı','akici':'Akıcı','advanced':'İleri','ileri':'İleri','upper intermediate':'Orta üstü','upper-intermediate':'Orta üstü','intermediate':'Orta','orta':'Orta','beginner':'Başlangıç','başlangiç':'Başlangıç','basic':'Temel','temel':'Temel','elementary':'Temel'}
LEVEL_PATTERN = re.compile(r'(?<!\w)(?:[abc][12]|' + '|'.join(sorted(map(re.escape, LEVELS), key=len, reverse=True)) + r')(?!\w)')
NEGATIVE = re.compile(r'\b(?:bilmiyorum|öğrenmek istiyorum|öğreniyorum|öğrenmeyi planliyorum|bilgim yok|do not know|don[’\']t know|want to learn|learning|no knowledge|not fluent|required|şarti)\b')
EXAM = re.compile(r'\b(ielts|toefl(?:\s++ibt)?|yds|yökdil)\s*+(?:[:=–-]\s*+)?(\d{1,3}(?:[.,]\d+)?)\b')


def extract_language_records(cv_text):
    records = {}
    for raw in cv_text.splitlines():
        for clause in re.split(r'(?<!\d),(?!\d)|,(?!\d)|(?<!\d),|[;|]+|\b(?:ancak|ama|but|however)\b', raw, flags=re.I):
            clause = clause.strip()
            text = normalize(clause)
            matches = list(LANG_PATTERN.finditer(text))
            for i, match in enumerate(matches):
                end = matches[i+1].start() if i+1 < len(matches) else len(text)
                tail = text[match.end():end]
                context = text[:match.start()] + tail if i == 0 else tail
                if NEGATIVE.search(context):
                    continue
                level = LEVEL_PATTERN.search(tail)
                name = LOOKUP[match.group()]
                value = LEVELS.get(level.group(), level.group().upper()) if level else 'Belirtilmemiş'
                item = records.setdefault(name, {'dil':name,'seviye':'Belirtilmemiş','seviyeler':[],'sinavlar':[],'kanitlar':[]})
                if value != 'Belirtilmemiş' and value not in item['seviyeler']:
                    item['seviyeler'].append(value)
                if clause not in item['kanitlar']:
                    item['kanitlar'].append(clause)
            if NEGATIVE.search(text):
                continue
            for exam in EXAM.finditer(text):
                kind = exam.group(1).upper()
                score = float(exam.group(2).replace(',', '.'))
                limit = 9 if kind == 'IELTS' else 120 if kind == 'TOEFL IBT' else 100 if kind in ('YDS','YÖKDIL') else None
                if limit is not None and not 0 <= score <= limit:
                    continue
                name = 'İngilizce' if kind.startswith(('IELTS','TOEFL')) else LOOKUP[matches[0].group()] if len(matches)==1 else 'Belirtilmemiş'
                item = records.setdefault(name, {'dil':name,'seviye':'Belirtilmemiş','seviyeler':[],'sinavlar':[],'kanitlar':[]})
                entry = {'sinav':kind,'puan':score}
                if entry not in item['sinavlar']:
                    item['sinavlar'].append(entry)
                if clause not in item['kanitlar']:
                    item['kanitlar'].append(clause)
    for item in records.values():
        if len(item['seviyeler']) == 1:
            item['seviye'] = item['seviyeler'][0]
        elif len(item['seviyeler']) > 1:
            item['seviye'] = 'Çelişkili beyan'
    return list(records.values())


def detect_languages(cv_text):
    return [{'dil':r['dil'],'seviye':r['seviye']} for r in extract_language_records(cv_text) if r['dil'] != 'Belirtilmemiş']
