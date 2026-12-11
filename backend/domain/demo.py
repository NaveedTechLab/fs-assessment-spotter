"""Deterministic illustrative Chicago–Nashville scenario; never presented as live."""
import math
from datetime import timedelta
from .geometry import haversine

ROUTES = [
    ('Western passage','Via I-57 - I-24', [[-87.63,41.88],[-87.64,41.60],[-87.83,41.13],[-87.93,40.61],[-88.24,40.12],[-88.36,39.41],[-88.95,38.31],[-88.93,37.74],[-88.62,37.08],[-88.08,36.89],[-87.49,36.69],[-86.78,36.16]], 536, 8.45),
    ('Central passage','Via I-65 - Louisville', [[-87.63,41.88],[-87.48,41.58],[-87.31,41.47],[-87.15,40.77],[-86.88,40.42],[-86.16,39.77],[-85.92,39.20],[-85.76,38.25],[-85.86,37.70],[-86.44,36.99],[-86.62,36.58],[-86.78,36.16]], 472, 7.55),
    ('Eastern passage','Via I-65 - I-75 - Lexington', [[-87.63,41.88],[-87.31,41.47],[-86.88,40.42],[-86.16,39.77],[-85.45,39.31],[-84.51,39.10],[-84.49,38.05],[-85.09,37.88],[-85.86,37.70],[-86.44,36.99],[-86.78,36.16]], 583, 9.25),
]

def routes(reverse=False):
    return [{'id':f'route-{i+1}', 'name':name, 'via':via, 'geometry':list(reversed(points)) if reverse else points,
             'distanceMeters':miles*1609.344, 'durationSeconds':hours*3600} for i,(name,via,points,miles,hours) in enumerate(ROUTES)]

def weather(point, at, base):
    lon, lat = point
    hour = (at-base).total_seconds()/3600
    storm = math.exp(-(((lon+85.7-.018*hour)/1.05)**2+((lat-38.9+.025*hour)/1.55)**2))
    wind = 12 + 38*storm + 2*math.sin(lat+hour/7)
    return {'time':at.isoformat(), 'wind':round(wind,1), 'rain':round(.34*storm,3), 'snow':0,
            'temperature':round(58-3*(lat-36)+3*math.sin(hour/8),1)}
