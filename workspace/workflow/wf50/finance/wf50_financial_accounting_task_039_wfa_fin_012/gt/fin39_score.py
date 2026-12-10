"""Question 39: independent additive quality components, never a hard-check veto."""
import math


def apply_weights(original_scores, config):
    weights = config['quality_weights']
    if set(weights) != {'branch', 'merge', 'hard_constraints'}:
        raise ValueError('Unexpected question 39 component keys')
    if any(isinstance(w, bool) or not math.isfinite(float(w)) or float(w) <= 0 for w in weights.values()):
        raise ValueError('Invalid question 39 weight')
    if sum(weights.values()) != 100:
        raise ValueError('Question 39 weights must total 100')
    names = {'branch': '重估与折算明细', 'merge': '折算差额及集团汇总',
             'hard_constraints': '内部往来一致性'}
    scores = dict(original_scores)
    parts = []
    for key, weight in weights.items():
        rate = float(scores[key])
        if not math.isfinite(rate) or not 0 <= rate <= 1:
            raise ValueError('Invalid question 39 component rate: ' + key)
        parts.append({'id': key, 'name': names[key], 'weight_points': weight,
                      'pass_rate': rate, 'earned_points': weight * rate})
    scores['overall_score'] = sum(p['earned_points'] for p in parts) / 100
    return scores, parts
