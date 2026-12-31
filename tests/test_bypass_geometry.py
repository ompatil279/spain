"""Prevent changes to the authored kit from invalidating the pilot bypass."""
import unittest

from art.kit import config, generate


class BypassGeometry(unittest.TestCase):
    def test_both_interiors_have_clear_lanes(self):
        kit = generate(config())
        for group in ('cafe', 'books'):
            counter, = [part for part in kit if part.group == group]
            cx, cy, cz = counter.center
            for part in kit:
                x, y, z = part.center
                a, b, h = part.size
                if not part.solid or not z-h/2 < cz < z+h/2:
                    continue
                dx = max(-108 - 100*(x-cx+a/2), 100*(x-cx-a/2) - 22, 0)
                dy = max(70 - 100*(cy-y+b/2), 100*(cy-y-b/2) - 260, 0)
                self.assertGreaterEqual(dx*dx + dy*dy, 35**2, (group, part))
