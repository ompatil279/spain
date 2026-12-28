from unittest import TestCase
from unittest.mock import Mock
from simulation.frame import ORIGIN
from traffic.driver import Driver


class DriverChecks(TestCase):
    def setUp(self):
        self.api = Mock()
        self.api.simulation.getTime.return_value = .05
        self.api.simulation.getDeltaT.return_value = .05
        car = self.api.vehicle
        car.getIDList.return_value = ['test']
        car.getVehicleClass.return_value = 'passenger'
        car.getSpeed.return_value = 0.
        car.getAngle.return_value = 90.
        car.getLength.return_value = 4.
        car.getPosition.return_value = (2., 0.)
        self.offset = tuple(-v for v in ORIGIN)
        self.driver = Driver(self.api, self.offset, interactive=True)

    def test_read_only(self):
        with self.assertRaises(ValueError):
            Driver(self.api, self.offset).acquire('test', 1)
        self.api.vehicle.setSpeed.assert_not_called()

    def test_missing_or_moving(self):
        for key, distance in [('invalid', 0), ('test', 5)]:
            with self.assertRaises(ValueError):
                self.driver.acquire(key, distance)
        self.api.vehicle.getSpeed.return_value = 1
        with self.assertRaises(ValueError):
            self.driver.acquire('test', 1)
        self.api.vehicle.setSpeed.assert_not_called()

    def test_lost_target_and_stale_clock(self):
        self.driver.acquire('test', 1)
        self.api.vehicle.getIDList.return_value = []
        with self.assertRaises(RuntimeError):
            self.driver.advance(2, 0, 0, 90, 0)
        self.api.vehicle.getIDList.return_value = ['test']
        with self.assertRaises(ValueError):
            self.driver.release(True)
        self.api.vehicle.setSpeed.assert_called_once_with('test', 0.)

    def test_second_writer(self):
        self.driver.acquire('test', 1)
        self.api.simulation.getTime.return_value = .10
        with self.assertRaises(RuntimeError):
            self.driver.advance(2, 0, 0, 90, 0)
        self.api.simulationStep.assert_not_called()

    def test_corrupt_or_reverse_motion(self):
        self.driver.acquire('test', 1)
        for tick, x in [(2, float('nan')), (3, 1), (2, -1), (2, 90)]:
            with self.assertRaises(ValueError):
                self.driver.advance(tick, 0, x, 90, .4)
        self.api.vehicle.moveToXY.assert_not_called()
        with self.assertRaises(ValueError):
            self.driver.release(False)
        self.driver.release(True)
        self.api.vehicle.setSpeed.assert_called_with('test', -1)

    def test_collision_quarantines_session(self):
        self.driver.acquire('test', 1)
        self.api.simulation.getCollidingVehiclesNumber.return_value = 1
        with self.assertRaises(RuntimeError):
            self.driver.advance(2, 0, 0, 90, 0)
        self.assertTrue(self.driver.failed)
        with self.assertRaises(ValueError):
            self.driver.release(True)

    def test_two_owners_one_connection(self):
        other = Driver(self.api, self.offset, interactive=True)
        self.driver.acquire('test', 1)
        with self.assertRaises(ValueError):
            other.acquire('test', 1)
        self.driver.release(True)
        self.assertEqual(other.acquire('test', 1), 1)
        other.release(True)
