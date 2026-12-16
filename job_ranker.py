from collections.abc import Mapping

from job_analyzer import analyze_job
from occupation_matcher import occupation_match
from explanation_engine import explain_match


def match_professional_job(candidate, job, *, weights=None, possible_credit=0.5, reference_date=None):
    from matching_engine import match_analyzed_cv
    result = match_analyzed_cv(candidate, job, weights=weights, possible_credit=possible_credit)
    result = {**result, 'mesleki_uygunluk': occupation_match(candidate, job, result, reference_date=reference_date)}
    return {**result, 'aciklama': explain_match(result)}


def ranking_key(result):
    status = result['mesleki_uygunluk']['durum']
    priority = {'Karşılanıyor': 0, 'Aranmıyor': 0, 'İnceleme gerekli': 1, 'Karşılanmıyor': 2}[status]
    score = result['puanlama']['uyum_yuzdesi']
    lower = result['puanlama']['alt_puan']
    return priority, score is None, -(score if score is not None else 0), -(lower if lower is not None else 0)


def rank_jobs(candidate, jobs, *, weights=None, possible_credit=0.5, reference_date=None):
    if not isinstance(candidate, Mapping) or not isinstance(candidate.get('cv_metni'), str) or not candidate['cv_metni'].strip():
        raise ValueError('Geçerli CV analiz çıktısı gereklidir.')
    results = []
    for job in jobs:
        if not analyze_job(job)['aktif_mi']:
            continue
        results.append(match_professional_job(candidate, job, weights=weights, possible_credit=possible_credit, reference_date=reference_date))
    return sorted(results, key=ranking_key)


def rank_cv(file_name, file_data, jobs, *, weights=None, possible_credit=0.5, reference_date=None):
    from cv_analyzer import analyze_cv
    candidate = analyze_cv(file_name, file_data, [])
    return rank_jobs(candidate, jobs, weights=weights, possible_credit=possible_credit, reference_date=reference_date)
