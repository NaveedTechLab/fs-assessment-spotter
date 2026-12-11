import json
import logging
import math
from datetime import datetime, timezone, timedelta
from . import demo, providers
from .geometry import sample_route, METERS_PER_MILE, haversine
from .risk import classify, summarize, recommend

def validate(data):
    if not isinstance(data, dict):
        raise ValueError('Request must be a JSON object.')
    for key in ('origin','destination'):
        if not isinstance(data.get(key), str) or not 2 <= len(data[key].strip()) <= 160:
            raise ValueError(f'Enter a valid {key}.')
    if data['origin'].strip().lower() == data['destination'].strip().lower():
        raise ValueError('Origin and destination must be different.')
    load = data.get('load')
    if isinstance(load,bool) or not isinstance(load,(int,float)) or not math.isfinite(load) or not 0 <= load <= 100000:
        raise ValueError('Load must be between 0 and 100,000 lb.')
    interval = data.get('interval',25)
    if isinstance(interval,bool) or interval not in (10,25,50):
        raise ValueError('Checkpoint spacing must be 10, 25, or 50 miles.')
    mode = data.get('mode','live')
    if mode not in ('live','demo'):
        raise ValueError('Mode must be live or demo.')
    try:
        departure = datetime.fromisoformat(data['departure'].replace('Z','+00:00'))
    except (KeyError, ValueError, TypeError, AttributeError):
        raise ValueError('Enter a valid departure date and time.')
    if departure.tzinfo is None:
        raise ValueError('Departure must include a timezone offset.')
    departure = departure.astimezone(timezone.utc)
    now = datetime.now(timezone.utc)
    if mode == 'live' and not now-timedelta(minutes=5) <= departure <= now+timedelta(days=5):
        raise ValueError('Live departure must be within the next 5 days.')
    return departure, load, interval, mode

def explain(routes, recommended):
    if not recommended:
        return 'All routes contain No Travel conditions. Delay departure or change the trip.'
    best = next(r for r in routes if r['id'] == recommended)
    other = [r for r in routes if r is not best and r['summary']['eligible']]
    if not other:
        return best['name'] + ' is the only eligible route.'
    runner = next(r for r in other if r['id'] == recommend(other))
    a, b = best['summary'], runner['summary']
    for risk in ('Severe', 'High'):
        difference = b['riskMiles'][risk] - a['riskMiles'][risk]
        if difference > 0:
            amount = f'{difference:.1f}' if difference >= .1 else 'less than 0.1'
            return f"{best['name']} has {amount} fewer {risk.lower()} miles than {runner['name']}."
    if a['averageRisk'] < b['averageRisk']:
        return f"{best['name']} has a lower average risk than {runner['name']}."
    if a['durationSeconds'] < b['durationSeconds']:
        return f"{best['name']} is faster at equal weather risk."
    return 'Top routes tie on risk and time. Showing the first match.'


def plan(data):
    departure, load, interval, mode = validate(data)
    warnings = []
    if mode == 'demo':
        start, end = data['origin'].lower(), data['destination'].lower()
        start, end = [city.split(',')[0].strip() for city in (start, end)]
        if {start, end} != {'chicago', 'nashville'}:
            raise ValueError('The sample trip supports Chicago ↔ Nashville. Choose Live forecast for other locations.')
        reverse = 'nashville' in start
        raw = demo.routes(reverse)
        origin = {'name':'Nashville, TN' if reverse else 'Chicago, IL','coordinate':raw[0]['geometry'][0]}
        destination = {'name':'Chicago, IL' if reverse else 'Nashville, TN','coordinate':raw[0]['geometry'][-1]}
        warnings.append('Sample scenario: illustrative routes and simulated weather, not a live forecast.')
    else:
        origin, destination = providers.geocode(data['origin']), providers.geocode(data['destination'])
        if haversine(origin['coordinate'],destination['coordinate']) < 1000:
            raise ValueError('Choose locations at least one kilometer apart.')
        raw = providers.route_options(origin['coordinate'],destination['coordinate'])
        warnings.append('OSRM driving routes do not validate truck height, weight limits, closures, traffic, or driver rest stops.')
    if len(raw) < 3:
        warnings.append(f'The routing provider found only {len(raw)} distinct routes; no duplicate alternatives were invented.')
    route_points = [sample_route(r,interval,departure) for r in raw]
    if sum(map(len,route_points)) > 360:
        raise ValueError('This trip has too many checkpoints. Select 50-mile spacing or a shorter trip.')
    base = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    # Corridor is a genuine 2-D band, not just route-center weather points.
    corridor, seen = [], set()
    for points in route_points:
        stride = max(1, math.ceil(len(points)/12))
        for cp in points[::stride]+points[-1:]:
            lon, lat = cp['coordinate']
            for dx, dy in ((0,0),(-.20,.12),(.20,-.12)):
                p = [lon+dx,lat+dy]
                key = (round(p[0],1),round(p[1],1))
                if key not in seen:
                    seen.add(key)
                    corridor.append({'coordinate':p})
    if mode == 'live':
        all_points = [p['coordinate'] for cps in route_points for p in cps]+[p['coordinate'] for p in corridor]
        keys = [tuple(round(v,4) for v in p) for p in all_points]
        unique = list(dict.fromkeys(keys))
        series = dict(zip(unique,providers.forecasts(unique)))
        def get_weather(point, at):
            return providers.weather_at(series[tuple(round(v,4) for v in point)],at)
    else:
        def get_weather(point, at):
            return demo.weather(point,at,base)
    routes = []
    for route, cps in zip(raw,route_points):
        for cp in cps:
            cp['weather'] = get_weather(cp['coordinate'],datetime.fromisoformat(cp['eta']))
            w = cp['weather']
            cp['risk'] = classify(w['wind'],w['rain'],w['snow'],load)
        routes.append({**{k:v for k,v in route.items() if k not in ('segmentDistances','segmentDurations')},
                       'checkpoints':cps, 'arrival':cps[-1]['eta'],
                       'summary':summarize(cps,route['distanceMeters']/METERS_PER_MILE,route['durationSeconds'])})
    for cell in corridor:
        cell['hours'] = []
        for hour in range(49):
            w = get_weather(cell['coordinate'],base+timedelta(hours=hour))
            cell['hours'].append({'wind':w['wind'],'rain':w['rain'],'snow':w['snow'],
                                  'risk':classify(w['wind'],w['rain'],w['snow'],load)['score']})
    recommended = recommend(routes)
    return {'mode':mode, 'origin':origin, 'destination':destination, 'departure':departure.isoformat(),
            'load':load,'interval':interval,'routes':routes,'recommendedId':recommended,
            'recommendationReason':explain(routes, recommended),
            'corridor':corridor,'forecastBase':base.isoformat(),'generatedAt':datetime.now(timezone.utc).isoformat(),'warnings':warnings}

def handle_plan(body):
    try:
        if len(body) > 16384:
            return {'error':'Request is too large.'},413
        data = json.loads(body)
        return plan(data),200
    except (ValueError, UnicodeDecodeError) as exc:
        return {'error':str(exc)},400
    except providers.ProviderError as exc:
        return {'error':str(exc)},502
    except Exception:
        logging.exception('Unexpected trip planning failure')
        return {'error':'Trip planning failed unexpectedly. Please retry.'},500
