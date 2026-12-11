"""Pure, independently testable implementation of the assessment's risk rules."""
import math

LEVELS = ('Low', 'Moderate', 'High', 'Severe', 'No Travel')

def classify(wind, rain, snow, load):
    values = (wind, rain, snow, load)
    if any(not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in values):
        raise ValueError('Weather and load must be finite, non-negative numbers.')
    wind_level = 4 if wind >= 55 else 3 if wind >= 45 else 2 if wind >= 35 else 1 if wind >= 25 else 0
    # Shared printed interval boundaries use the more conservative category.
    # Exactly 1 in rain / 3 in snow remain Severe (No Travel is strictly >).
    rain_level = 4 if rain > 1 else 3 if rain >= .5 else 2 if rain >= .25 else 1 if rain >= .1 else 0
    snow_level = 4 if snow > 3 else 3 if snow >= 2 else 2 if snow >= 1 else 1 if snow >= .5 else 0
    reasons = []
    if wind >= 55:
        reasons.append('Wind at or above 55 mph: no travel for any load.')
    elif wind >= 45 and load > 30000:
        wind_level = 4
        reasons.append('45–54 mph wind with a load above 30,000 lb: no travel.')
    elif 35 <= wind < 45 and load > 40000:
        wind_level = 3
        reasons.append('35–44 mph wind with a load above 40,000 lb: severe risk.')
    score = max(wind_level, rain_level, snow_level)
    if not reasons:
        dominant = max(((wind_level, 'Wind'), (rain_level, 'Rain'), (snow_level, 'Snow')), key=lambda v: v[0])
        reasons.append(f'{dominant[1]} determines the {LEVELS[score].lower()} risk level.' if score else 'All weather readings are below risk thresholds.')
    return {'score': score, 'level': LEVELS[score], 'reasons': reasons}

def summarize(checkpoints, total_miles, duration_seconds):
    miles = [0.0] * 5
    # A segment inherits the worse of its endpoint forecasts; covers the full route.
    for a, b in zip(checkpoints, checkpoints[1:]):
        miles[max(a['risk']['score'], b['risk']['score'])] += b['mile'] - a['mile']
    average = sum(i * m for i, m in enumerate(miles)) / total_miles if total_miles else 0
    return {'riskMiles': dict(zip(LEVELS, miles)), 'averageRisk': average,
            'maxRisk': max(c['risk']['score'] for c in checkpoints),
            'durationSeconds': duration_seconds, 'distanceMiles': total_miles,
            'eligible': all(c['risk']['score'] < 4 for c in checkpoints)}

def recommend(routes):
    eligible = [r for r in routes if r['summary']['eligible']]
    if not eligible:
        return None
    def key(route):
        s = route['summary']
        return (s['riskMiles']['Severe'], s['riskMiles']['High'], s['averageRisk'], s['durationSeconds'])
    return min(eligible, key=key)['id']
