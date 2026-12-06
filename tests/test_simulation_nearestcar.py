"""Simulation regression and strategy-specific tests for NearestElevatorDispatcher."""

from elevator_sim.simulation import Simulation
from elevator_sim.models import Request, PassengerState, Passenger, Direction
from elevator_sim.dispatchers import NearestElevatorDispatcher


def create_simulation(num_elevators=1, capacity=3):
    return Simulation(num_floors=10, num_elevators=num_elevators,
                      capacity=capacity, dispatcher=NearestElevatorDispatcher())


def assert_journey(passenger, pickup, drop_off):
    assert passenger.state == PassengerState.ARRIVED
    assert passenger.pickup_time == pickup
    assert passenger.drop_off_time == drop_off
    assert passenger.wait_time == pickup - passenger.request.time
    assert passenger.total_time == drop_off - passenger.request.time


def test_single_passenger():
    sim = create_simulation()
    sim.run([Request(0, 'P1', 1, 5)])
    assert_journey(sim.passengers[0], 0, 4)
    assert sim.position_history == [(t, [t + 1]) for t in range(5)]


def test_pickup_on_different_floor():
    sim = create_simulation()
    sim.run([Request(0, 'P1', 3, 6)])
    assert_journey(sim.passengers[0], 2, 5)


def test_multiple_passengers_same_direction():
    sim = create_simulation()
    sim.run([Request(0, 'P1', 1, 5), Request(0, 'P2', 3, 7)])
    p1, p2 = sim.passengers
    assert_journey(p1, 0, 4)
    assert_journey(p2, 2, 6)


def test_opposite_directions():
    sim = create_simulation()
    sim.run([Request(0, 'P1', 1, 5), Request(0, 'P2', 3, 1)])
    p1, p2 = sim.passengers
    assert_journey(p1, 0, 4)
    assert_journey(p2, 6, 8)


def test_capacity_limit():
    sim = create_simulation()
    sim.run([Request(0, f'P{i}', 1, 5) for i in range(1, 5)])
    for p in sim.passengers[:3]:
        assert_journey(p, 0, 4)
    assert_journey(sim.passengers[3], 8, 12)


def test_multiple_elevators():
    sim = create_simulation(num_elevators=2)
    sim.run([Request(0, 'P1', 1, 5), Request(0, 'P2', 1, 3),
             Request(0, 'P3', 1, 7)])
    p1, p2, p3 = sim.passengers
    # At t=0 both cars are idle at floor 1. With sufficient capacity,
    # these compatible requests tie on score/cost; first car wins ties.
    assert [p.assigned_elevator for p in sim.passengers] == [0, 0, 0]
    assert_journey(p1, 0, 4)
    assert_journey(p2, 0, 2)
    assert_journey(p3, 0, 6)
    assert sim.position_history[-1] == (6, [7, 1])


def test_different_arrival_times():
    sim = create_simulation()
    sim.run([Request(0, 'P1', 1, 5), Request(10, 'P2', 5, 2)])
    p1, p2 = sim.passengers
    assert_journey(p1, 0, 4)
    assert_journey(p2, 10, 13)
    assert sim.current_time == 13
    assert all(sim.position_history[t] == (t, [5]) for t in range(4, 11))


def test_unsorted_requests():
    sim = create_simulation()
    sim.run([Request(10, 'P2', 5, 2), Request(0, 'P1', 1, 5)])
    passengers = {p.request.passenger_id: p for p in sim.passengers}
    assert_journey(passengers['P1'], 0, 4)
    assert_journey(passengers['P2'], 10, 13)


def test_empty_input():
    sim = create_simulation()
    sim.run([])
    assert sim.passengers == []
    assert sim.current_time == 0
    assert sim.position_history == [(0, [1])]


def test_mixed_complex_traffic():
    sim = create_simulation(num_elevators=2, capacity=2)
    requests = [Request(0, 'P1', 1, 8), Request(0, 'P2', 1, 6),
                Request(0, 'P3', 1, 4), Request(0, 'P4', 1, 9),
                Request(0, 'P5', 1, 7), Request(2, 'P6', 3, 1),
                Request(3, 'P7', 4, 10), Request(8, 'P8', 8, 2)]
    sim.run(requests)
    assert len(sim.passengers) == len(requests)
    assert {p.request.passenger_id for p in sim.passengers} == {r.passenger_id for r in requests}
    history = sim.position_history
    assert history[0] == (0, [1, 1])
    assert len(history) == sim.current_time + 1
    for p in sim.passengers:
        assert p.state == PassengerState.ARRIVED
        assert p.pickup_time >= p.request.time
        assert p.drop_off_time - p.pickup_time >= abs(p.request.dest - p.request.source)
        assert history[p.pickup_time][1][p.assigned_elevator] == p.request.source
        assert history[p.drop_off_time][1][p.assigned_elevator] == p.request.dest
    for t, (timestamp, positions) in enumerate(history):
        assert timestamp == t
        assert len(positions) == 2
        assert all(1 <= floor <= 10 for floor in positions)
        if t:
            assert all(abs(a-b) <= 1 for a, b in zip(positions, history[t-1][1]))
        for eid in range(2):
            occupancy = sum(p.assigned_elevator == eid and p.pickup_time <= t < p.drop_off_time
                            for p in sim.passengers)
            assert occupancy <= 2
    assert all(not e.waiting_passengers and not e.boarded_passengers for e in sim.elevators)



def test_nearest_prefers_car_heading_toward_pickup():
    sim = create_simulation(num_elevators=2)
    first, second = sim.elevators
    first.current_floor = 6
    first.direction = Direction.UP
    second.current_floor = 2
    second.direction = Direction.UP
    passenger = Passenger(Request(0, 'P1', 5, 9))
    assert sim.dispatcher.select_elevator(passenger, sim.elevators) is second


def test_nearest_prefers_compatible_direction():
    sim = create_simulation(num_elevators=2)
    first, second = sim.elevators
    first.current_floor = 6
    first.direction = Direction.DOWN
    second.current_floor = 2
    second.direction = Direction.UP
    passenger = Passenger(Request(0, 'P1', 5, 9))
    assert sim.dispatcher.select_elevator(passenger, sim.elevators) is second


def test_nearest_assigns_to_closer_idle_car():
    sim = create_simulation(num_elevators=2)
    sim.run([Request(0, 'P1', 1, 8), Request(10, 'P2', 2, 5)])
    p1, p2 = sim.passengers
    assert [p.assigned_elevator for p in sim.passengers] == [0, 1]
    assert_journey(p1, 0, 7)
    assert_journey(p2, 11, 14)
