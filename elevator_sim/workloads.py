import random
from .models import Request


def generate_requests(
    num_floors: int,
    passenger_count: int,
    arrival_window: int,
    seed: int = 42,
    traffic_pattern: str = "uniform"
) -> list[Request]:

    rng = random.Random(seed)
    requests = []

    for i in range(passenger_count):
        request_time = rng.randint(0, arrival_window - 1)

        if traffic_pattern == "uniform":
            source, dest = rng.sample(range(1, num_floors + 1), 2)

        elif traffic_pattern == "morning_rush":
            source = 1
            dest = rng.randint(2, num_floors)

        elif traffic_pattern == "evening_rush":
            source = rng.randint(2, num_floors)
            dest = 1

        elif traffic_pattern == "mixed":
            if rng.random() < 0.5:
                source = 1
                dest = rng.randint(2, num_floors)
            else:
                source = rng.randint(2, num_floors)
                dest = 1

        else:
            raise ValueError(f"Unknown traffic pattern: {traffic_pattern}")

        requests.append(
            Request(request_time, f"P{i+1}", source, dest)
        )

    return sorted(requests, key=lambda request: request.time)