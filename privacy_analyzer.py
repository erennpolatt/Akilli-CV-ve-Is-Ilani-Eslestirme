import re


def _mask_labeled_value(match):
    value = match.group(2)
    leading = len(value) - len(value.lstrip(' \t'))
    return match.group(1) + value[:min(leading, len(value) - 1)] + '[GİZLİ]'


def _mask_emails(text):
    parts = []
    cursor = 0
    for local in re.finditer(r'(?<![\w.+-])[\w.+-]++@', text):
        if local.start() < cursor:
            continue
        domain = re.compile(r'[\w.-]++').match(text, local.end())
        if not domain:
            continue
        suffix_end = None
        for suffix in re.finditer(r'\.[a-zA-Z]{2,}+(?!\w)', domain.group()):
            if suffix.start() > 0:
                suffix_end = suffix.end()
        if suffix_end is not None:
            parts.extend((text[cursor:local.start()], '[E-POSTA GİZLİ]'))
            cursor = local.end() + suffix_end
    parts.append(text[cursor:])
    return ''.join(parts)


def mask_personal_data(text):
    text = re.sub(r'(?im)^([ \t]*+(?:ad[ \t]*+soyad(?:ı)?|isim[ \t]*+soyisim|full[ \t]*+name|name|adres|address|doğum[ \t]*+tarihi|date[ \t]*+of[ \t]*+birth)[ \t]*+:)(.+)$', _mask_labeled_value, text)
    text = re.sub(r'(?i)\b((?:T\.?\s*+C\.?\s*+(?:kimlik(?:\s*+(?:numarası|no))?)?|kimlik\s*+(?:numarası|no)|national\s*+id)\s*+(?:[:=]\s*+)?)\d{11}(?!\d)', r'\1[GİZLİ]', text)
    text = _mask_emails(text)
    text = re.sub(r'(?<!\w)(?:(?:\+90|0090|0)[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]?\d{3}[ .-]?\d{2}[ .-]?\d{2}(?!\w)', '[TELEFON GİZLİ]', text)
    return text


def safe_file_name(file_name):
    return file_name.replace('\\', '/').rsplit('/', 1)[-1]
