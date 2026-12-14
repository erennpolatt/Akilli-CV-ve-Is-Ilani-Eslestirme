from collections.abc import Mapping


def analyze_gaps(match):
    if not isinstance(match, Mapping):
        raise ValueError('Geçerli eşleştirme sonucu gerekli.')
    gaps = []

    def add(category, name, status, action, priority, **extra):
        gaps.append({'kategori': category, 'gereksinim': name, 'durum': status, 'eylem': action, 'oncelik': priority, **extra})

    for field, priority in (('zorunlu_beceriler', 1), ('tercih_edilen_beceriler', 3)):
        group = match[field]
        for skill in group['yetersiz_kanit']:
            add(field, skill, 'Kanıt yetersiz', 'Kanıt ekle veya geliştir', priority)
        for skill in group['olasi']:
            add(field, skill, 'Olası eşleşme', 'Kanıtı netleştir', priority)
    education = match['egitim_uyumu']
    if education['durum'] not in ('Aranmıyor', 'Karşılanıyor'):
        add('egitim_uyumu', education.get('gereken_seviye'), education['durum'], 'Eğitim şartını kontrol et', 1)
    experience = match['deneyim_uyumu']
    if experience['durum'] not in ('Aranmıyor', 'Karşılanıyor'):
        add('deneyim_uyumu', 'Profesyonel deneyim', experience['durum'], 'Deneyimi belgele veya geliştir', 1, eksik_ay=experience.get('eksik_ay'), inceleme_gerekli=experience.get('inceleme_gerekli', True))
    for field, key in (('dil_uyumu', 'dil'), ('sertifika_uyumu', 'ad')):
        for detail in match[field].get('detaylar', []):
            if detail['durum'] == 'Karşılanıyor' and not detail.get('inceleme_gerekli'):
                continue
            add(field, detail[key], detail['durum'], 'Gereksinimi ve kanıtı kontrol et', 1, gereken_seviye=detail.get('seviye'), uyum_yuzdesi=detail.get('uyum_yuzdesi'))
    return sorted(gaps, key=lambda item: item['oncelik'])


def build_recommendations(gaps):
    result = []
    for gap in gaps:
        name = gap['gereksinim'] or 'İlanda belirtilen şart'
        category = gap['kategori']
        status = gap['durum']
        if category.endswith('beceriler'):
            text = f'{name} becerisine ilişkin mevcut deneyiminizi somut örnekle açıklayın.' if status == 'Olası eşleşme' else f'{name} beceriniz varsa CV\'de kanıtlayın; yoksa ilgili eğitim ve uygulamalarla geliştirmeyi değerlendirin.'
        elif category == 'egitim_uyumu':
            text = f'{name} eğitim şartını ve mezuniyet durumunuzu kontrol edin. İlanın kabul ettiği eğitim alanını işverenden teyit edin.'
        elif category == 'deneyim_uyumu':
            months = gap.get('eksik_ay')
            text = f'Belgelenen profesyonel deneyim ile ilan şartı arasında {months} ay fark var. ' if months is not None else ''
            text += 'İlgili çalışma dönemlerinizi ve görevlerinizi netleştirin; şart karşılanmıyorsa ilgili deneyim kazanmayı değerlendirin.'
        elif category == 'dil_uyumu':
            level = gap.get('gereken_seviye')
            text = f'{name} için istenen {level or "dil"} seviyesini kontrol edin; mevcut düzeyinizi belgeleyin veya geliştirin.'
        else:
            text = f'{name} belgesinin gerçekliğini, geçerliliğini ve ilan açısından kabulünü kontrol edin; gerekirse yetkili kurumdan bilgi alın.'
        result.append({**gap, 'oneri': text})
    return result


def development_report(match):
    gaps = analyze_gaps(match)
    return {'eksik_yetkinlikler': gaps, 'gelisim_onerileri': build_recommendations(gaps)}
