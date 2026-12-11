"""Provider boundary: HTTPS only, timeouts, bounded cache, explicit failures."""
import json
import math
import time
import threading
from datetime import datetime, timezone, timedelta
from bisect import bisect_left
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import URLError

class ProviderError(Exception):
    pass

_cache = {}
_lock = threading.Lock()

def fetch(url):
    with _lock:
        cached = _cache.get(url)
    if cached and time.monotonic()-cached[0] < 600:
        return cached[1]
    try:
        with urlopen(Request(url, headers={'User-Agent': 'SpotterAssessment/1.0', 'Accept': 'application/json'}), timeout=20) as response:
            data = json.load(response)
    except (URLError, TimeoutError, ValueError, OSError) as exc:
        raise ProviderError('A routing or weather provider is unavailable. Please retry, or choose the sample trip.') from exc
    with _lock:
        if len(_cache) >= 256:
            _cache.pop(next(iter(_cache)))
        _cache[url] = (time.monotonic(), data)
    return data

def geocode(query):
    parts = query.split(',')
    if len(parts) == 2:
        try:
            lat, lon = map(float, parts)
            if not (math.isfinite(lat) and math.isfinite(lon) and -85 <= lat <= 85 and -180 <= lon <= 180):
                raise ValueError('Coordinates must be latitude, longitude within map bounds.')
            return {'name': query, 'coordinate': [lon, lat]}
        except ValueError:
            if any(c.isdigit() for c in query):
                raise ValueError('Use valid latitude, longitude coordinates.')
    data = fetch('https://geocoding-api.open-meteo.com/v1/search?' + urlencode({'name': parts[0].strip(), 'count': 10, 'language': 'en', 'format': 'json'}))
    results = data.get('results', [])
    if not results:
        raise ValueError(f'No location found for "{query}". Try a city name or latitude, longitude.')
    # Prefer a matching state/country suffix; otherwise reject ambiguity rather than silently using a wrong city.
    if len(parts) > 1:
        suffix = parts[-1].strip().lower()
        aliases = {'il':'illinois','tn':'tennessee','in':'indiana','ky':'kentucky','tx':'texas','ny':'new york','ca':'california','ga':'georgia','mo':'missouri'}
        suffix = aliases.get(suffix, suffix)
        matching = [r for r in results if suffix in (r.get('admin1','').lower(), r.get('country','').lower(), r.get('country_code','').lower())]
        if not matching:
            raise ValueError('City region was not found. Use the full state/country name or latitude, longitude.')
        results = matching
    r = results[0]
    return {'name': ', '.join(filter(None, [r['name'], r.get('admin1'), r.get('country_code')])), 'coordinate':[r['longitude'],r['latitude']]}

def route_options(origin, destination):
    def request(points, alternatives):
        coords = ';'.join(f'{p[0]:.6f},{p[1]:.6f}' for p in points)
        data = fetch(f'https://router.project-osrm.org/route/v1/driving/{coords}?' + urlencode({'alternatives':str(alternatives).lower(),'overview':'full','geometries':'geojson','annotations':'distance,duration','steps':'false'}))
        if data.get('code') != 'Ok':
            raise ProviderError('No drivable route was found between these locations.')
        return data.get('routes', [])
    raw = []
    signatures = set()

    def collect(options):
        for option in options:
            coords = option['geometry']['coordinates']
            if len(coords) < 2 or option['distance'] <= 0 or option['duration'] <= 0:
                continue
            signature = tuple(tuple(round(v, 4) for v in coords[round(i*(len(coords)-1)/20)]) for i in range(21))
            if signature not in signatures:
                raw.append(option)
                signatures.add(signature)

    collect(request([origin, destination], 3))
    # Alternative routes are not guaranteed by OSRM. Try distinct intermediate corridors.
    if len(raw) < 3:
        dx, dy = destination[0]-origin[0], destination[1]-origin[1]
        norm = math.hypot(dx, dy) or 1
        offset = min(.65, norm*.15)
        for direction in (1,-1):
            via = [(origin[0]+destination[0])/2 - direction*dy/norm*offset,
                   (origin[1]+destination[1])/2 + direction*dx/norm*offset]
            try:
                collect(request([origin,via,destination], False))
                if len(raw) >= 3:
                    break
            except ProviderError:
                continue
    unique = []
    for route in raw:
        coords = route['geometry']['coordinates']
        annotations = [leg.get('annotation',{}) for leg in route['legs']]
        unique.append({'id':f'route-{len(unique)+1}', 'name':['Balanced corridor','Alternative corridor','Outer corridor'][len(unique)],
                       'via':'Road route - OSRM', 'geometry':coords, 'distanceMeters':route['distance'],
                       'durationSeconds':route['duration'],
                       'segmentDistances':[d for a in annotations for d in a.get('distance',[])],
                       'segmentDurations':[d for a in annotations for d in a.get('duration',[])]})
        if len(unique) == 3:
            break
    if not unique:
        raise ProviderError('No route options were returned.')
    return unique

def forecasts(points):
    """Bulk hourly metric weather. Explicit conversion prevents snowfall unit ambiguity."""
    results = []
    for start in range(0, len(points), 20):
        batch = points[start:start+20]
        params = {'latitude':','.join(f'{p[1]:.4f}' for p in batch), 'longitude':','.join(f'{p[0]:.4f}' for p in batch),
                  'hourly':'wind_speed_10m,rain,showers,snowfall,temperature_2m', 'wind_speed_unit':'mph',
                  'precipitation_unit':'mm', 'temperature_unit':'fahrenheit', 'timezone':'GMT', 'forecast_days':7}
        data = fetch('https://api.open-meteo.com/v1/forecast?' + urlencode(params))
        datasets = data if isinstance(data, list) else [data]
        if len(datasets) != len(batch):
            raise ProviderError('Weather provider returned incomplete location coverage.')
        for dataset in datasets:
            hourly = dataset.get('hourly', {})
            series = []
            for i, stamp in enumerate(hourly.get('time', [])):
                try:
                    wind, rain, showers, snow, temp = (hourly[k][i] for k in ('wind_speed_10m','rain','showers','snowfall','temperature_2m'))
                    if any(v is None or not math.isfinite(v) for v in (wind,rain,showers,snow,temp)):
                        continue
                    series.append({'time':stamp+'+00:00', 'wind':wind, 'rain':(rain+showers)/25.4, 'snow':snow/2.54, 'temperature':temp})
                except (KeyError, IndexError, TypeError):
                    continue
            if not series:
                raise ProviderError('Hourly weather is missing. A safe recommendation cannot be calculated.')
            results.append(series)
    return results

def weather_at(series, at):
    # One precise UTC bucket per ETA. Never skip a missing hour.
    utc = at.astimezone(timezone.utc)
    bucket = utc.replace(minute=0, second=0, microsecond=0)
    if utc != bucket:
        bucket += timedelta(hours=1)
    index = bisect_left(series, bucket, key=lambda row: datetime.fromisoformat(row['time']))
    if index == len(series) or datetime.fromisoformat(series[index]['time']) != bucket:
        raise ProviderError('Weather coverage is missing for this hour. Choose an earlier departure or shorter trip.')
    return series[index]
