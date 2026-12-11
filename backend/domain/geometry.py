import math
from datetime import timedelta

METERS_PER_MILE = 1609.344

def haversine(a, b):
    lon1, lat1, lon2, lat2 = map(math.radians, (*a, *b))
    h = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 6371000 * 2 * math.asin(min(1, math.sqrt(h)))

def sample_route(route, interval, departure):
    coords = route['geometry']
    distances = route.get('segmentDistances') or [haversine(a,b) for a,b in zip(coords,coords[1:])]
    durations = route.get('segmentDurations')
    if len(coords) < 2 or len(distances) != len(coords)-1 or sum(distances) <= 0:
        raise ValueError('Routing provider returned invalid route geometry.')
    # Normalize annotations to provider totals (including turn costs).
    distance_sum = sum(distances)
    duration_sum = sum(durations or [])
    distances = [d * route['distanceMeters']/distance_sum for d in distances]
    if not durations or len(durations) != len(distances) or sum(durations) <= 0:
        durations = [d/route['distanceMeters']*route['durationSeconds'] for d in distances]
    else:
        durations = [d/duration_sum*route['durationSeconds'] for d in durations]
    total = route['distanceMeters']
    targets = [i*interval*METERS_PER_MILE for i in range(int(total/(interval*METERS_PER_MILE))+1)]
    if total-targets[-1] > .01:
        targets.append(total)
    else:
        targets[-1] = total
    result, segment, traveled, elapsed = [], 0, 0., 0.
    for target in targets:
        while segment < len(distances)-1 and traveled+distances[segment] < target:
            traveled += distances[segment]
            elapsed += durations[segment]
            segment += 1
        fraction = min(1, max(0, (target-traveled)/distances[segment])) if distances[segment] else 0
        point = [coords[segment][i]+fraction*(coords[segment+1][i]-coords[segment][i]) for i in range(2)]
        seconds = elapsed+fraction*durations[segment]
        if target == total:
            point, seconds = coords[-1], route['durationSeconds']
        result.append({'id': len(result), 'coordinate': point, 'mile': target/METERS_PER_MILE,
                       'eta': (departure+timedelta(seconds=seconds)).isoformat(), 'elapsedSeconds': seconds})
    return result
