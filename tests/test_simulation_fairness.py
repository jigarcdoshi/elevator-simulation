"""Starvation prevention and priority scheduling regression tests."""
import pytest

from elevator_sim.models import Request, Passenger, PassengerState, Direction
from elevator_sim.elevator import Elevator
from elevator_sim.simulation import Simulation
from elevator_sim.dispatchers import (
    RoundRobinDispatcher, NearestElevatorDispatcher, CostBasedDispatcher,
)


def test_priority_activates_at_threshold():
    car = Elevator(0, 2, 10, priority_threshold=5)
    oldest = Passenger(Request(10, 'old', 3, 7))
    newer = Passenger(Request(11, 'new', 3, 8))
    car.assign(oldest)
    car.assign(newer)
    assert car.get_priority_passenger(14) is None
    assert car.get_priority_passenger(15) is oldest
    assert car.get_priority_passenger(20) is oldest


def test_priority_blocks_pickups_and_ignores_waiting_targets():
    car = Elevator(0, 3, 10, start_floor=5, priority_threshold=3)
    car.direction = Direction.UP
    onboard = Passenger(Request(0, 'onboard', 1, 3))
    oldest = Passenger(Request(1, 'old', 2, 4))
    newer = Passenger(Request(4, 'new', 5, 9))
    car.boarded_passengers.append(onboard)
    car.assign(oldest)
    car.assign(newer)
    dropped, boarded = car.service_floor(5)
    assert dropped == boarded == []
    assert car.direction == Direction.DOWN
    assert car.boarded_passengers == [onboard]
    assert car.waiting_passengers == [oldest, newer]


def test_priority_routes_directly_to_oldest():
    car = Elevator(0, 3, 10, start_floor=5, priority_threshold=3)
    car.direction = Direction.UP
    oldest = Passenger(Request(0, 'old', 2, 4))
    newer = Passenger(Request(3, 'new', 5, 9))
    car.assign(oldest)
    car.assign(newer)
    dropped, boarded = car.service_floor(4)
    assert dropped == boarded == []
    assert car.direction == Direction.DOWN
    car.move()
    assert car.current_floor == 4


def test_priority_boards_only_oldest_then_resumes_normal_pickups():
    car = Elevator(0, 3, 10, start_floor=2, priority_threshold=5)
    car.direction = Direction.DOWN
    oldest = Passenger(Request(0, 'old', 2, 6))
    same_floor = Passenger(Request(4, 'same', 2, 7))
    next_floor = Passenger(Request(4, 'next', 3, 7))
    for passenger in (oldest, same_floor, next_floor):
        car.assign(passenger)
    dropped, boarded = car.service_floor(5)
    assert dropped == []
    assert boarded == [oldest]
    assert car.direction == Direction.UP
    assert car.waiting_passengers == [same_floor, next_floor]
    car.move()
    dropped, boarded = car.service_floor(6)
    assert dropped == []
    assert boarded == [next_floor]
    assert car.waiting_passengers == [same_floor]


def sustained_traffic():
    # Capacity one: alternating endpoint trips can repeatedly bypass P_old.
    requests = [Request(0, 'first', 1, 4), Request(1, 'old', 2, 3)]
    for t in range(3, 25, 3):
        source, dest = (4, 1) if (t // 3) % 2 else (1, 4)
        requests.append(Request(t, f'new_{t}', source, dest))
    return requests


@pytest.mark.parametrize('dispatcher_cls', [
    RoundRobinDispatcher, NearestElevatorDispatcher, CostBasedDispatcher,
])
def test_starvation_prevention_under_sustained_traffic(dispatcher_cls):
    # Compare identical finite traffic with early versus effectively disabled aging.
    def run(threshold):
        sim = Simulation(10, 1, 1, dispatcher_cls(), priority_threshold=threshold)
        sim.run(sustained_traffic())
        assert all(p.state == PassengerState.ARRIVED for p in sim.passengers)
        return {p.request.passenger_id: p for p in sim.passengers}

    # At t=3 the oldest passenger has waited 2 ticks. The car empties at
    # floor 4, bypasses the new pickup, and reaches floor 2 at t=5.
    fair = run(2)
    baseline = run(1000)
    assert fair['old'].pickup_time == 5
    assert fair['old'].drop_off_time == 6
    assert fair['old'].wait_time < baseline['old'].wait_time
    assert fair['new_3'].pickup_time > fair['old'].pickup_time
    assert fair['first'].drop_off_time == baseline['first'].drop_off_time == 3


def test_projection_matches_actual_fairness_schedule():
    sim = Simulation(10, 1, 1, RoundRobinDispatcher(), priority_threshold=0)
    requests = [Request(0, 'P1', 1, 4), Request(0, 'P2', 2, 3)]
    car = sim.elevators[0]
    for request in requests:
        car.assign(Passenger(request))
    projected = car.project(0)
    assert projected == {'P1': 3, 'P2': 6}
    assert car.current_floor == 1
    assert len(car.waiting_passengers) == 2
    assert not car.boarded_passengers
    # Use a fresh simulation so projection setup cannot affect the actual run.
    actual = Simulation(10, 1, 1, RoundRobinDispatcher(), priority_threshold=0)
    actual.run(requests)
    assert projected == {p.request.passenger_id: p.drop_off_time for p in actual.passengers}
