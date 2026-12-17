from collections.abc import Mapping
from math import isfinite


DEFAULT_WEIGHTS = {
    'zorunlu_beceriler': 40,
    'tercih_edilen_beceriler': 10,
    'deneyim_uyumu': 25,
    'egitim_uyumu': 15,
    'dil_uyumu': 5,
    'sertifika_uyumu': 5,
}


def numeric(value, maximum=None):
    if type(value) not in (int, float) or not isfinite(value) or value < 0 or (maximum is not None and value > maximum):
        raise ValueError('Geçersiz puan veya ağırlık.')
    return value


def skill_scores(group, possible_credit):
    total = group['toplam']
    counts = [len(group[key]) for key in ('eslesen', 'olasi', 'yetersiz_kanit')]
    if type(total) is not int or total < 0 or sum(counts) != total:
        raise ValueError('Beceri sayıları tutarsız.')
    if not total:
        return None
    exact, possible, missing = counts
    return (100 * exact / total, 100 * (exact + possible * possible_credit) / total,
            100 * (exact + possible) / total, possible > 0)


def qualification_scores(group):
    if group['durum'] == 'Aranmıyor':
        return None
    details = group.get('detaylar')
    if details:
        values = [qualification_scores(item) for item in details]
        if any(value is None for value in values):
            raise ValueError('Gereksinim detayı geçersiz.')
        return (*[sum(value[i] for value in values) / len(values) for i in range(3)], any(value[3] for value in values))
    score = group['uyum_yuzdesi']
    if score is None:
        return (0, 0, 100, True)
    score = numeric(score, 100)
    review = bool(group.get('inceleme_gerekli'))
    return (score, score, 100 if group['durum'] == 'Kısmi kanıt' else score, review)


def calculate_score(match, *, weights=None, possible_credit=0.5):
    possible_credit = numeric(possible_credit, 1)
    if possible_credit == 1:
        raise ValueError('Olası eşleşme kesin eşleşmeden düşük puan almalıdır.')
    selected = dict(DEFAULT_WEIGHTS)
    if weights is not None:
        if not isinstance(weights, Mapping) or set(weights) - set(selected):
            raise ValueError('Bilinmeyen puanlama kriteri.')
        selected.update(weights)
    for weight in selected.values():
        numeric(weight)
    if not any(selected.values()):
        raise ValueError('En az bir ağırlık pozitif olmalıdır.')
    values = {key: skill_scores(match[key], possible_credit) if key.endswith('beceriler') else qualification_scores(match[key]) for key in selected}
    active = [key for key in selected if values[key] is not None and selected[key] > 0]
    scale = max((selected[key] for key in active), default=1)
    denominator = sum(selected[key] / scale for key in active)
    details = {}
    totals = [0., 0., 0.]
    for key, value in values.items():
        weight = (selected[key] / scale / denominator * 100) if key in active else 0
        contribution = [v * weight / 100 for v in value[:3]] if value is not None else [0., 0., 0.]
        for i in range(3):
            totals[i] += contribution[i]
        details[key] = {
            'durum': 'Aranmıyor' if value is None else 'Ağırlık dışı' if not weight else 'Değerlendirildi',
            'temel_agirlik': selected[key], 'etkin_agirlik': round(weight, 4),
            'alt_puan': round(value[0], 2) if value is not None else None,
            'uyum_yuzdesi': round(value[1], 2) if value is not None else None,
            'ust_puan': round(value[2], 2) if value is not None else None,
            'puan_katkisi': round(contribution[1], 4),
            'inceleme_gerekli': bool(value and value[3]),
        }
    return {
        'uyum_yuzdesi': round(totals[1], 2) if active else None,
        'alt_puan': round(totals[0], 2) if active else None,
        'ust_puan': round(totals[2], 2) if active else None,
        'inceleme_gerekli': any(value is not None and value[3] for value in values.values()),
        'durum': 'Puanlandı' if active else 'Puanlanabilir kriter yok',
        'olasi_eslesme_katsayisi': possible_credit,
        'kriterler': details,
    }
