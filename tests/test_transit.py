import unittest
from traffic.transit import Call, Journey, Leg, Service, example, replay


class Transit(unittest.TestCase):
    def test_transfer(self):
        result = example()
        self.assertEqual(result, example())
        self.assertEqual(result['passengers'], dict(early='arrived', slow='missed',
                                                    late='missed', overflow='full'))
        a, b, c, d = result['events']
        self.assertEqual(b['simulated'] - b['planned'], 7)
        self.assertEqual(b['exit'], ['early', 'slow'])
        self.assertEqual(c['board'], ['early'])
        self.assertEqual(d['exit'], ['early'])
        self.assertEqual(a['denied'], ['overflow'])
        self.assertTrue(all(e['observed'] is None for e in result['events']))

    def test_capacity_freed_before_pickup(self):
        calls = tuple(Call(str(t), t, t, True, True) for t in (0, 40, 100))
        services = {'bus': Service('T', calls, ())}
        people = {'p': Journey(0, (Leg('bus', 0, 1),)), 'q': Journey(20, (Leg('bus', 1, 2),))}
        out = replay(services, {'bus': 1}, people)
        self.assertEqual([e['load'] for e in out['events']], [1, 1, 0])
        self.assertEqual(out['passengers'], {'p': 'arrived', 'q': 'arrived'})
        with self.assertRaises(ValueError):
            replay(services, {'bus': 1}, {'p': Journey(0, (Leg('bus', 0, 1), Leg('bus', 0, 2)))})

    def test_arrival_during_scheduled_hold(self):
        calls = (Call('A', 10, 40, True, True), Call('B', 100, 100, True, True))
        service = Service('T', calls, ())
        out = replay({'bus': service}, {'bus': 1}, {'p': Journey(39, (Leg('bus', 0, 1),))})
        self.assertEqual(out['events'][0]['departure'], 41)
        self.assertEqual(out['events'][1]['simulated'], 101)
