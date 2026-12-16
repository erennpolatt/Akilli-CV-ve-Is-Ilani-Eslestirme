from collections.abc import Mapping

from cv_analyzer import analyze_cv, hybrid_skill_analysis
from job_analyzer import analyze_job, normalize_requirement
from semantic_analyzer import canonical_skill
from qualification_matcher import match_qualifications
from credential_matcher import prepare_credentials, language_match, certificate_match
from scoring_engine import calculate_score
from recommendation_engine import development_report


EXACT = 'Birebir eslesme'
POSSIBLE = 'Olasi eslesme'
INSUFFICIENT = 'Yetersiz kanit'


def prepare_job(job):
    normalized = analyze_job(job)
    normalized.update(prepare_credentials(job))
    if not normalized['aktif_mi']:
        raise ValueError('Pasif ilan eşleştirilemez.')
    seen = set()
    for field in ('gereken_yetenekler', 'tercih_edilen_yetenekler'):
        unique = []
        for skill in normalized[field]:
            key = canonical_skill(skill)
            if key not in seen:
                seen.add(key)
                unique.append(skill)
        normalized[field] = unique
    return normalized


def summarize_matches(skills, index):
    result = {'toplam': len(skills), 'eslesen': [], 'olasi': [], 'yetersiz_kanit': [], 'detaylar': []}
    for skill in skills:
        key = normalize_requirement(skill)
        if key not in index:
            raise ValueError('Beceri analiz sonucu eksik.')
        detail = dict(index[key])
        detail['beceri'] = skill
        status = detail.get('durum')
        if status == EXACT:
            result['eslesen'].append(skill)
        elif status == POSSIBLE:
            result['olasi'].append(skill)
            detail['inceleme_gerekli'] = True
        elif status == INSUFFICIENT:
            result['yetersiz_kanit'].append(skill)
        else:
            raise ValueError('Bilinmeyen beceri eşleşme durumu.')
        result['detaylar'].append(detail)
    return result


def build_match_result(job, analysis):
    index = {}
    for record in analysis:
        key = normalize_requirement(record['beceri'])
        if key in index:
            raise ValueError('Tekrarlanan beceri analiz sonucu.')
        index[key] = record
    return {
        'ilan': job,
        'zorunlu_beceriler': summarize_matches(job['gereken_yetenekler'], index),
        'tercih_edilen_beceriler': summarize_matches(job['tercih_edilen_yetenekler'], index),
    }


def match_cv_to_job(file_name, file_data, job, *, weights=None, possible_credit=0.5):
    normalized = prepare_job(job)
    requirements = normalized['gereken_yetenekler'] + normalized['tercih_edilen_yetenekler']
    candidate = analyze_cv(file_name, file_data, requirements)
    result = {**build_match_result(normalized, candidate['anlamsal_analiz']), **match_qualifications(candidate, normalized), 'dil_uyumu': language_match(candidate, normalized), 'sertifika_uyumu': certificate_match(candidate, normalized)}
    return {**result, 'puanlama': calculate_score(result, weights=weights, possible_credit=possible_credit), **development_report(result)}


def match_analyzed_cv(candidate, job, *, weights=None, possible_credit=0.5):
    if not isinstance(candidate, Mapping) or not isinstance(candidate.get('cv_metni'), str) or not candidate['cv_metni'].strip():
        raise ValueError('Geçerli CV analiz çıktısı gereklidir.')
    normalized = prepare_job(job)
    requirements = normalized['gereken_yetenekler'] + normalized['tercih_edilen_yetenekler']
    analysis = hybrid_skill_analysis(candidate['cv_metni'], requirements, profile=candidate.get('beceri_profili'))
    result = {**build_match_result(normalized, analysis), **match_qualifications(candidate, normalized), 'dil_uyumu': language_match(candidate, normalized), 'sertifika_uyumu': certificate_match(candidate, normalized)}
    return {**result, 'puanlama': calculate_score(result, weights=weights, possible_credit=possible_credit), **development_report(result)}
