from dataclasses import dataclass, field

ROOM_FURNITURE = {
    "bedroom":     ["bed", "wardrobe", "bedside table", "drawers", "desk", "radiator", "clothes"],
    "kitchen":     ["fridge", "oven", "sink", "counter", "microwave", "kettle", "cupboards"],
    "bathroom":    ["toilet", "sink", "shower", "bath", "mirror"],
    "living room":      ["couch", "TV", "coffee table", "rug"],
    "hallway":     ["mirror", "painting", "console table", "plant"],
    "office":      ["desk", "computer", "office chair", "printer"],
    "dining room": ["table", "chairs", "chandelier"],
    "garage":      ["car", "bicycle"],
    "entrance":    ["door", "coats", "doormat", "mirror"],
    "stairs":      ["staircase", "banister", "steps"],
    "landing":     ["carpet", "banister", "window"],
}

OPPOSITE = {
    "north": "south",
    "south": "north",
    "east":  "west",
    "west":  "east",
}


@dataclass
class Room:
    id: int
    room_type: str
    furniture: list

    grid_x: int = 0
    grid_y: int = 0

    connections: dict = field(default_factory=dict)

    visited: bool = False


@dataclass
class Building:
    rooms: dict = field(default_factory=dict)
    start_room_id: int = 0

    def add_room(self, room):
        self.rooms[room.id] = room

    def connect(self, room_a_id, direction, room_b_id):
        self.rooms[room_a_id].connections[direction] = room_b_id
        self.rooms[room_b_id].connections[OPPOSITE[direction]] = room_a_id

    def available_exits(self, room_id):
        return dict(self.rooms[room_id].connections)

    def describe_room(self, room_id):
        room = self.rooms[room_id]
        furniture_list = ", ".join(room.furniture)
        desc = f"You can see: {furniture_list}."

        if room.connections:
            exit_parts = []
            for direction, neighbour_id in room.connections.items():
                neighbour_type = self.rooms[neighbour_id].room_type
                if neighbour_type == "stairs":
                    upstairs_rooms = {"landing", "bedroom", "bathroom"}
                    if room.room_type in upstairs_rooms:
                        exit_parts.append(f"{direction} (stairs going down)")
                    else:
                        exit_parts.append(f"{direction} (stairs going up)")
                else:
                    exit_parts.append(direction)
            desc += f" Exits: {', '.join(exit_parts)}."

        return desc

    def reset_visited(self):
        for room in self.rooms.values():
            room.visited = False