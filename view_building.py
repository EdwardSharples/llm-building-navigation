import random
from generator import generate_building
from renderer import Renderer

FILTER_ROOM = None  # set to None to show all buildings, used to find specific seed types for specific rooms


def find_seed():
    while True:
        seed     = random.randint(1, 999999)
        building = generate_building(seed=seed)
        if FILTER_ROOM is None:
            return seed, building
        for room in building.rooms.values():
            if room.room_type == FILTER_ROOM:
                return seed, building


def load(renderer):
    seed, building = find_seed()
    renderer.load_building(building)
    renderer.log(f"Seed: {seed} | Rooms: {len(building.rooms)}")


seed, building = find_seed()
renderer = Renderer(building, title="Building Viewer")
renderer.log(f"Seed: {seed} | Rooms: {len(building.rooms)}")

renderer.on_space = lambda: load(renderer)

while renderer.tick():
    pass

renderer.close()