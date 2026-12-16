from collections.abc import Mapping

LABELS = {
    'zorunlu_beceriler': 'Zorunlu beceriler',
    'tercih_edilen_beceriler': 'Tercih edilen beceriler',
    'deneyim_uyumu': 'Profesyonel deneyim',
    'egitim_uyumu': 'Eğitim seviyesi',
    'dil_uyumu': 'Yabancı dil',
    'sertifika_uyumu': 'Sertifikalar',
}


def explain_match(match):
    if not isinstance(match, Mapping) or not isinstance(match.get('puanlama'), Mapping):
        raise ValueError('Puanlanmış eşleştirme sonucu gereklidir.')
    scoring = match['puanlama']
    criteria = []
    strengths = []
    losses = []
    reviews = []
    evidence = []
    for key, value in scoring['kriterler'].items():
        label = LABELS.get(key, key)
        active = value['durum'] == 'Değerlendirildi'
        loss = round(max(0, value['etkin_agirlik'] - value['puan_katkisi']), 4) if active else 0
        criteria.append({'kriter': key, 'baslik': label, **value, 'puan_kaybi': loss})
        if active and value['uyum_yuzdesi'] == 100 and not value['inceleme_gerekli']:
            strengths.append(f'{label}: değerlendirmede tam uyum.')
        if loss > 0:
            losses.append({'kriter': key, 'baslik': label, 'puan_kaybi': loss})
        if value['inceleme_gerekli']:
            reviews.append(f'{label}: mevcut kanıtların incelenmesi gerekiyor.')
    for field in ('zorunlu_beceriler', 'tercih_edilen_beceriler'):
        group = match[field]
        for skill in group['eslesen']:
            strengths.append(f'{skill}: CV metninde birebir eşleşme.')
        for skill in group['olasi']:
            reviews.append(f'{skill}: olası eşleşme, kesin yeterlilik değil.')
        for skill in group['yetersiz_kanit']:
            reviews.append(f'{skill}: CV kanıtı yetersiz; becerinin bulunmadığı kesinleşmiş değildir.')
        for detail in group.get('detaylar', []):
            status = detail['durum']
            evidence.append({'kategori': field, 'beceri': detail['beceri'], 'durum': status,
                             'yontem': detail.get('yontem'), 'benzerlik': detail.get('benzerlik'),
                             'kanit': detail.get('ilgili_cv_metni') if status != 'Yetersiz kanit' else None,
                             'inceleme_gerekli': status != 'Birebir eslesme'})
    occupation = match.get('mesleki_uygunluk')
    professional = None
    if occupation is not None:
        status = occupation['durum']
        checks = []
        for key, label in (('egitim_bolumu', 'Eğitim bölümü'), ('ilgili_deneyim', 'İlgili mesleki deneyim')):
            detail = occupation.get(key, {})
            if detail.get('durum') not in (None, 'Aranmıyor'):
                checks.append({'kriter': key, 'baslik': label, **detail})
        for key, state in occupation.get('kritik_kriterler', {}).items():
            checks.append({'kriter': key, 'baslik': LABELS.get(key, key), 'durum': state})
        professional = {'durum': status, 'kontroller': checks, 'inceleme_gerekli': occupation.get('inceleme_gerekli', False)}
        for check in checks:
            if check['durum'] in ('Karşılanmıyor', 'İnceleme gerekli'):
                reviews.append(f"{check['baslik']}: {check['durum']}.")
    score = scoring['uyum_yuzdesi']
    summary = 'Puanlanabilir kriter bulunmuyor.' if score is None else f'İlan uyum puanı: %{score:.2f}. '
    summary += ' Bu puan işe alınma olasılığı değildir.'
    if professional is not None:
        summary += f" Mesleki şartlar: {professional['durum']}."
    return {'ozet': summary, 'uyum_yuzdesi': score, 'alt_puan': scoring['alt_puan'], 'ust_puan': scoring['ust_puan'],
            'kriterler': criteria, 'guclu_yonler': strengths, 'puan_kayiplari': sorted(losses, key=lambda x: -x['puan_kaybi']),
            'inceleme_nedenleri': list(dict.fromkeys(reviews)), 'beceri_kanitlari': evidence,
            'mesleki_uygunluk': professional, 'gelisim_onerileri': [dict(item) for item in match.get('gelisim_onerileri', [])],
            'inceleme_gerekli': bool(reviews or scoring.get('inceleme_gerekli') or (professional and professional['inceleme_gerekli']))}
