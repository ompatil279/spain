import json
import unittest
from contracts.model import ROOT, FIELDS, schema, samples, validate


class Contracts(unittest.TestCase):
    def test_published_schemas(self):
        validate(samples())
        self.assertEqual(len(FIELDS), 10)
        for name in FIELDS:
            self.assertEqual(schema(name), json.loads((ROOT/f"{name}.schema.json").read_text()))

    def test_duplicate_ids(self):
        for name in FIELDS:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "duplicate"):
                data = samples()
                data[name].append(data[name][0])
                validate(data)

    def test_corruption(self):
        for name, field, value in [
            ("road_lane","units",{"length":"ft"}), ("building","roof_m",-2),
            ("signal_sample","sim_time_s",1), ("actor_sample","tick",.2),
            ("observation","timestamp_utc","2026-02-30T01:00:00Z"),
            ("building","source_id","other:unknown"), ("street_tree","tree_id","42"),
            ("outcome","median_trip_s",2), ("actor_sample","heading_deg",360),
            ("actor_sample","x_m",float("nan")), ("scenario","duration_s",None)
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                data = samples()
                data[name][0][field] = value
                validate(data)
