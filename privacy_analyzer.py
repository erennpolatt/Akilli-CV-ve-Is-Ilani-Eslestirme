import re


def mask_personal_data(text):
    text = re.sub(r'(?im)^([ \t]*(?:ad[ \t]*soyad(?:ı)?|isim[ \t]*soyisim|full[ \t]*name|name|adres|address|doğum[ \t]*tarihi|date[ \t]*of[ \t]*birth)[ \t]*:[ \t]*).+$', r'\1[GİZLİ]', text)
    text = re.sub(r'(?i)\b((?:T\.?\s*C\.?\s*(?:kimlik(?:\s*(?:numarası|no))?)?|kimlik\s*(?:numarası|no)|national\s*id)\s*[:=]?\s*)\d{11}(?!\d)', r'\1[GİZLİ]', text)
    text = re.sub(r'(?<![\w.+-])[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}(?!\w)', '[E-POSTA GİZLİ]', text)
    text = re.sub(r'(?<!\w)(?:(?:\+90|0090|0)[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]?\d{3}[ .-]?\d{2}[ .-]?\d{2}(?!\w)', '[TELEFON GİZLİ]', text)
    return text


def safe_file_name(file_name):
    return file_name.replace('\\', '/').rsplit('/', 1)[-1]
