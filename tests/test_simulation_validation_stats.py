"""Configuration, request validation and passenger statistics tests."""
import pytest

from elevator_sim.dispatchers import RoundRobinDispatcher
from elevator_sim.models import Request, PassengerState
from elevator_sim.simulation import Simulation
from elevator_sim.stats import summarize


def create_simulation(**overrides):
    config = dict(num_floors=10, num_elevators=1, capacity=3,
                  dispatcher=RoundRobinDispatcher(), priority_threshold=600)
    config.update(overrides)
    return Simulation(**config)


@pytest.mark.parametrize('overrides', [
    {'num_floors': 1},
    {'num_elevators': 0},
    {'capacity': 0},
    {'priority_threshold': -1},
], ids=['floors', 'elevators', 'capacity', 'wait-threshold'])
def test_invalid_configuration(overrides):
    with pytest.raises(ValueError):
        create_simulation(**overrides)


@pytest.mark.parametrize('request_args', [
    (-1, 'invalid', 1, 5),
    (0, 'invalid', 0, 5),
    (0, 'invalid', 11, 5),
    (0, 'invalid', 1, 0),
    (0, 'invalid', 1, 11),
    (0, 'invalid', 3, 3),
], ids=['negative-time', 'source-low', 'source-high',
        'destination-low', 'destination-high', 'same-floor'])
def test_invalid_request_is_skipped(request_args):
    sim = create_simulation()
    sim.run([Request(*request_args), Request(0, 'valid', 1, 5)])
    assert len(sim.passengers) == 1
    passenger = sim.passengers[0]
    assert passenger.request.passenger_id == 'valid'
    assert passenger.state == PassengerState.ARRIVED
    assert passenger.drop_off_time == 4


def test_duplicate_passenger_id_is_skipped():
    sim = create_simulation()
    sim.run([Request(0, 'P1', 1, 5), Request(0, 'P1', 1, 9)])
    assert len(sim.passengers) == 1
    assert sim.passengers[0].request.dest == 5
    assert sim.passengers[0].drop_off_time == 4


def test_invalid_request_does_not_reserve_passenger_id():
    sim = create_simulation()
    sim.run([Request(0, 'P1', 0, 5), Request(0, 'P1', 1, 5)])
    assert len(sim.passengers) == 1
    assert sim.passengers[0].state == PassengerState.ARRIVED


def test_all_invalid_requests_produce_empty_simulation():
    sim = create_simulation()
    sim.run([Request(-1, 'P1', 1, 5), Request(0, 'P2', 2, 2)])
    assert sim.passengers == []
    assert summarize(sim.passengers) == {'passenger_count': 0}


def test_statistics_empty_input():
    assert summarize([]) == {'passenger_count': 0}


def test_statistics_single_passenger():
    sim = create_simulation()
    sim.run([Request(0, 'P1', 3, 6)])
    assert summarize(sim.passengers) == {
        'passenger_count': 1,
        'wait_time': {'min': 2, 'max': 2, 'avg': 2},
        'total_time': {'min': 5, 'max': 5, 'avg': 5},
    }


def test_statistics_multiple_passengers():
    sim = create_simulation()
    sim.run([Request(0, 'P1', 1, 5), Request(0, 'P2', 3, 1)])
    # P1 boards at 0 and arrives at 4; P2 boards at 6 and arrives at 8.
    assert summarize(sim.passengers) == {
        'passenger_count': 2,
        'wait_time': {'min': 0, 'max': 6, 'avg': 3},
        'total_time': {'min': 4, 'max': 8, 'avg': 6},
    }


def test_statistics_fractional_average():
    sim = create_simulation()
    sim.run([Request(0, 'P1', 1, 5), Request(0, 'P2', 2, 5)])
    assert summarize(sim.passengers) == {
        'passenger_count': 2,
        'wait_time': {'min': 0, 'max': 1, 'avg': 0.5},
        'total_time': {'min': 4, 'max': 4, 'avg': 4},
    }
