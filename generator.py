import random
from environment import Building, Room, ROOM_FURNITURE

CONNECTION_RULES = {
    "bathroom":    ["hallway", "landing"],
    "garage":      ["hallway", "kitchen"],
    "bedroom":     ["hallway", "landing"],
    "kitchen":     ["hallway", "dining room", "living room", "garage"],
    "dining room": ["kitchen", "living room", "hallway"],
    "living room":      ["hallway", "dining room", "kitchen", "office"],
    "office":      ["hallway", "living room", "kitchen"],
    "hallway":     ["bedroom", "bathroom", "kitchen", "living room", "office", "dining room", "garage", "entrance", "stairs", "landing", "hallway"],
    "entrance":    ["hallway"],
    "landing":     ["stairs", "bedroom", "bathroom"],
    "stairs":      ["hallway", "landing"],
}

DIR_OFFSET = {
    "north": (0, -1),
    "south": (0,  1),
    "east":  (1,  0),
    "west":  (-1, 0),
}

OPPOSITE = {
    "north": "south",
    "south": "north",
    "east":  "west",
    "west":  "east",
}

MAX_CONNECTIONS = {
    "entrance": 1,
    "stairs":   2,
    "hallway":  4,
    "landing":  4,
}


def count_free_adjacent(occupied, x, y):
    free = 0
    for dx, dy in DIR_OFFSET.values():
        if (x + dx, y + dy) not in occupied:
            free += 1
    return free


def rooms_can_connect(type_a, type_b):
    a_allows_b = type_b in CONNECTION_RULES.get(type_a, [])
    b_allows_a = type_a in CONNECTION_RULES.get(type_b, [])
    return a_allows_b and b_allows_a


def try_place_room(building, occupied, next_id, room_type, parent_id):
    parent = building.rooms[parent_id]

    directions = ["north", "south", "east", "west"]
    random.shuffle(directions)

    for direction in directions:
        if direction in parent.connections:
            continue

        dx, dy = DIR_OFFSET[direction]
        new_x = parent.grid_x + dx
        new_y = parent.grid_y + dy

        if (new_x, new_y) in occupied:
            continue

        conflict = False
        for check_dir, (cdx, cdy) in DIR_OFFSET.items():
            neighbour_pos = (new_x + cdx, new_y + cdy)
            if neighbour_pos in occupied:
                opposite_dir = OPPOSITE[check_dir]
                neighbour_room = building.rooms[occupied[neighbour_pos]]
                if opposite_dir in neighbour_room.connections:
                    conflict = True
                    break
        if conflict:
            continue

        new_room = Room(
            id=next_id,
            room_type=room_type,
            furniture=list(ROOM_FURNITURE[room_type]),
            grid_x=new_x,
            grid_y=new_y,
        )
        building.add_room(new_room)
        building.connect(parent_id, direction, next_id)
        occupied[(new_x, new_y)] = next_id
        return next_id + 1, new_room.id

    return None, None


def generate_building(num_rooms=10, seed=None):
    num_rooms = min(num_rooms, 10)

    if seed is not None:
        random.seed(seed)

    building = Building()
    occupied = {}
    next_id  = 0

    hallway = Room(id=0, room_type="hallway", furniture=list(ROOM_FURNITURE["hallway"]), grid_x=0, grid_y=0)
    building.add_room(hallway)
    occupied[(0, 0)] = 0
    next_id = 1

    next_id, _ = try_place_room(building, occupied, next_id, "entrance", 0)
    if next_id is None:
        next_id = 2

    next_id, hallway2_id = try_place_room(building, occupied, next_id, "hallway", 0)
    next_id, stairs_id   = try_place_room(building, occupied, next_id, "stairs",  0)

    landing_id = None
    if stairs_id is not None:
        stairs_room = building.rooms[stairs_id]
        directions  = ["north", "south", "east", "west"]
        random.shuffle(directions)
        for direction in directions:
            if direction in stairs_room.connections:
                continue
            dx, dy  = DIR_OFFSET[direction]
            new_x   = stairs_room.grid_x + dx
            new_y   = stairs_room.grid_y + dy
            if (new_x, new_y) in occupied:
                continue
            if count_free_adjacent(occupied, new_x, new_y) >= 2:
                next_id, landing_id = try_place_room(building, occupied, next_id, "landing", stairs_id)
                break

    if landing_id is not None:
        next_id, _ = try_place_room(building, occupied, next_id, "bathroom", landing_id)
        next_id, _ = try_place_room(building, occupied, next_id, "bedroom",  landing_id)

    remaining    = num_rooms - next_id
    ground_slots = remaining

    ground_pool = ["bathroom", "dining room", "office", "garage"]
    random.shuffle(ground_pool)
    ground_rooms = ["kitchen", "living room"] + ground_pool[:ground_slots - 2]

    ground_hubs = []
    for rid, room in building.rooms.items():
        if room.room_type in ("hallway", "kitchen", "living room", "dining room"):
            if rid != landing_id:
                ground_hubs.append(rid)

    for room_type in ground_rooms:
        if next_id >= num_rooms:
            break

        hubs = list(ground_hubs)
        random.shuffle(hubs)

        if hallway2_id is not None and hallway2_id in hubs:
            hubs.remove(hallway2_id)
            hubs.insert(0, hallway2_id)

        for parent_id in hubs:
            parent = building.rooms[parent_id]
            if not rooms_can_connect(parent.room_type, room_type):
                continue
            max_allowed = MAX_CONNECTIONS.get(parent.room_type, 4)
            if len(parent.connections) >= max_allowed:
                continue
            result, new_id = try_place_room(building, occupied, next_id, room_type, parent_id)
            if result is not None:
                next_id = result
                ground_hubs.append(new_id)
                break

    valid_starts = []
    for rid, room in building.rooms.items():
        if room.room_type not in ("hallway", "stairs", "landing"):
            valid_starts.append(rid)

    if valid_starts:
        building.start_room_id = random.choice(valid_starts)

    return building