import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from backend.domain import providers
from backend.domain.service import plan
from backend.domain.geometry import METERS_PER_MILE


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.base = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)

    def test_missing_exact_hour_is_not_replaced(self):
        series = [{'time': (self.base + timedelta(hours=h)).isoformat()} for h in (0, 2)]
        with self.assertRaises(providers.ProviderError):
            providers.weather_at(series, self.base + timedelta(hours=1))
        self.assertIs(providers.weather_at(series, self.base + timedelta(minutes=61)), series[1])

    def test_incomplete_batch_fails(self):
        with patch.object(providers, 'fetch', return_value=[{}]):
            with self.assertRaises(providers.ProviderError):
                providers.forecasts([(1, 2), (3, 4)])

    def test_live_pipeline_with_duplicate_alternatives(self):
        calls = []

        def fetch(url):
            parts = urlsplit(url)
            args = parse_qs(parts.query)
            if parts.hostname == 'router.project-osrm.org':
                calls.append(url)
                lat = 40 + (len(calls) - 1) * .1
                route = {
                    'geometry': {'coordinates': [[-88, 40], [-87.5, lat], [-87, 40]]},
                    'distance': 50 * METERS_PER_MILE, 'duration': 3600,
                    'legs': [{'annotation': {'distance': [4, 4], 'duration': [900, 2700]}}],
                }
                return {'code': 'Ok', 'routes': [route] * 3}
            self.assertEqual(parts.hostname, 'api.open-meteo.com')
            count = len(args['latitude'][0].split(','))
            hours = [(self.base + timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M') for h in range(60)]
            return [{'hourly': {'time': hours, 'wind_speed_10m': list(range(60)),
                                'rain': [1.27]*60, 'showers': [1.27]*60,
                                'snowfall': [2.54]*60, 'temperature_2m': [45]*60}}] * count

        with patch.object(providers, 'fetch', side_effect=fetch):
            result = plan(dict(origin='40,-88', destination='40,-87', mode='live',
                               departure=(self.base + timedelta(hours=2)).isoformat(),
                               interval=25, load=28000))
        self.assertEqual(len(calls), 3)
        self.assertEqual(len(result['routes']), 3)
        cp = result['routes'][0]['checkpoints'][1]
        self.assertEqual(cp['elapsedSeconds'], 900)
        self.assertEqual(cp['weather']['wind'], 3)
        self.assertAlmostEqual(cp['weather']['rain'], .1)
        self.assertAlmostEqual(cp['weather']['snow'], 1)
        self.assertEqual(result['corridor'][0]['hours'][48]['risk'], 3)

    def test_all_blocked(self):
        with patch('backend.domain.demo.weather', return_value=dict(wind=55, rain=0, snow=0)):
            result = plan(dict(origin='Nashville', destination='Chicago', mode='demo',
                               departure=self.base.isoformat(), load=500))
        self.assertIsNone(result['recommendedId'])
        self.assertIn('Delay departure', result['recommendationReason'])
        self.assertTrue(all(not r['summary']['eligible'] for r in result['routes']))

