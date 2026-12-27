from datetime import date
from io import BytesIO
import unittest
from zipfile import ZipFile

from traffic.timetable import instant, load, seconds


DAY = date(2026, 12, 25)
TABLES = {
    'agency': 'agency_timezone\nEurope/Madrid',
    'feed_info': 'feed_end_date\n20261231',
    'routes': 'route_id,route_type\nTEST,3',
    'calendar': 'service_id,start_date,end_date,monday,tuesday,wednesday,thursday,friday,saturday,sunday\nregular,20261201,20261231,1,1,1,1,1,0,0',
    'calendar_dates': 'service_id,date,exception_type\nregular,20261225,2\nholiday,20261225,1',
    'trips': 'route_id,trip_id,service_id,shape_id\nTEST,normal,regular,line\nTEST,night,holiday,line',
    'shapes': 'shape_id,shape_pt_sequence,shape_pt_lat,shape_pt_lon\nline,9,41.39,2.17\nline,2,41.38,2.16',
    'stops': 'stop_id,stop_lat,stop_lon\nA,41.38,2.16\nB,41.39,2.17',
    'stop_times': 'trip_id,stop_sequence,stop_id,arrival_time,departure_time\nnight,5,B,25:10:00,25:11:00\nnight,1,A,24:59:00,25:00:00\nnormal,1,A,08:00:00,08:01:00\nnormal,2,B,08:11:00,08:11:00'
}


def fixture(**changes):
    buf = BytesIO()
    with ZipFile(buf, 'w') as archive:
        for name, data in (TABLES | changes).items():
            archive.writestr(name + '.txt', data)
    return buf


class Timetable(unittest.TestCase):
    def test_holiday(self):
        for day, expected in [(DAY, 'night'), (date(2026, 12, 24), 'normal')]:
            services, stops = load(fixture(), day, {'normal', 'night'})
            self.assertEqual(set(services), {expected})
            self.assertEqual(services[expected].shape[0], stops['A'])
            self.assertEqual(services[expected].calls[1].stop, 'B')

    def test_utc_clock(self):
        self.assertEqual(instant(DAY, seconds('25:10:00')).isoformat(), '2026-12-26T00:10:00+00:00')
        for month, day, hour in [(3, 29, 10), (10, 25, 11)]:
            self.assertEqual(instant(date(2026, month, day), 43200).hour, hour)
        with self.assertRaises(ValueError):
            seconds('00:60:00')

    def test_reject(self):
        for feed in (fixture(feed_info='feed_end_date\n20261224'),
                     fixture(stop_times=TABLES['stop_times'].replace('25:10', '00:10')),
                     fixture(frequencies='trip_id\nnight'), fixture(stops='stop_id\nA')):
            with self.assertRaises(ValueError):
                load(feed, DAY, {'night'})

    def test_import_to_passenger_replay(self):
        from traffic.transit import Journey, Leg, replay
        services, _ = load(fixture(), DAY, {'night'})
        result = replay(services, {'night': 1}, {'rider': Journey(89980, (Leg('night', 0, 1),))})
        self.assertEqual(result['events'][1]['simulated'], seconds('25:10:00'))
        self.assertEqual(result['passengers']['rider'], 'arrived')
