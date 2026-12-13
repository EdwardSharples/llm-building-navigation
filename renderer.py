import pygame

FPS        = 30
INFO_WIDTH = 300
MARGIN     = 60

COL_BG      = (22,  24,  28)
COL_PANEL   = (35,  38,  45)
COL_TEXT    = (255, 255, 255)
COL_DOOR    = (139, 90,  43)
COL_WALL    = (90,  90, 110)
COL_CURRENT = (60,  140, 90)
COL_VISITED = (38,  60,  50)
COL_AGENT   = (255, 200, 50)
COL_TARGET  = (255, 80,  80)

ROOM_COLOURS = {
    "hallway":     (60, 60,  90),
    "kitchen":     (80, 60,  40),
    "bathroom":    (40, 70,  90),
    "bedroom":     (70, 50,  80),
    "living room":      (50, 80,  60),
    "office":      (60, 70,  50),
    "dining room": (80, 65,  40),
    "garage":      (55, 55,  55),
}


class Renderer:
    def __init__(self, building, title="Navigation Agent"):
        pygame.init()

        self.font      = pygame.font.SysFont("monospace", 14)
        self.clock     = pygame.time.Clock()
        self.log_lines = []
        self.steps     = 0
        self.on_space  = lambda: None
        self.target    = None

        self.screen_w = 1100
        self.screen_h = 700

        self.load_building(building)
        
        self.screen = pygame.display.set_mode((self.screen_w, self.screen_h))
        pygame.display.set_caption(title)

    def load_building(self, building):
        self.building      = building
        self.agent_room_id = building.start_room_id
        self.log_lines     = []
        self.steps         = 0
        self.log_scroll    = 0

        all_x = [room.grid_x for room in building.rooms.values()]
        all_y = [room.grid_y for room in building.rooms.values()]
        cols  = max(all_x) - min(all_x) + 1
        rows  = max(all_y) - min(all_y) + 1

        map_area_w = self.screen_w - INFO_WIDTH
        map_area_h = self.screen_h

        cell = 120
        if cols > 1:
            cell = min(cell, (map_area_w - MARGIN * 2) // cols)
        if rows > 1:
            cell = min(cell, (map_area_h - MARGIN * 2) // rows)
        cell = max(cell, 70)

        self.cell    = cell
        self.padding = cell // 8
        self.door_w  = cell // 6

        self.offset_x = (map_area_w - cols * cell) // 2 - min(all_x) * cell
        self.offset_y = (map_area_h - rows * cell) // 2 - min(all_y) * cell

    def log(self, msg):
        self.log_lines.append(msg)

    def get_room_rect(self, room):
        x = self.offset_x + room.grid_x * self.cell + self.padding
        y = self.offset_y + room.grid_y * self.cell + self.padding
        size = self.cell - self.padding * 2
        return pygame.Rect(x, y, size, size)

    def draw(self):
        for room in self.building.rooms.values():
            rect = self.get_room_rect(room)

            if room.id == self.agent_room_id:
                colour = COL_CURRENT
            elif room.visited:
                colour = COL_VISITED
            else:
                colour = ROOM_COLOURS.get(room.room_type, COL_BG)

            pygame.draw.rect(self.screen, colour, rect)
            pygame.draw.rect(self.screen, COL_WALL, rect, 2)

            if self.target and room.room_type == self.target and room.id != self.agent_room_id:
                pygame.draw.rect(self.screen, COL_TARGET, rect, 3)

            for direction, neighbour_id in room.connections.items():
                neighbour_rect = self.get_room_rect(self.building.rooms[neighbour_id])
                neighbour_type = self.building.rooms[neighbour_id].room_type
                cx = rect.centerx
                cy = rect.centery
                half = self.door_w // 2

                stair_connection = (room.room_type == "stairs" and neighbour_type == "landing") or (room.room_type == "landing" and neighbour_type == "stairs")
                hallway_connection = room.room_type == "hallway" and neighbour_type == "hallway"
                hallway_stairs_connection = (room.room_type == "hallway" and neighbour_type == "stairs") or (room.room_type == "stairs" and neighbour_type == "hallway")

                if stair_connection:
                    connector_colour = (100, 100, 100)
                elif hallway_connection or hallway_stairs_connection:
                    connector_colour = ROOM_COLOURS["hallway"]
                else:
                    connector_colour = COL_DOOR

                if direction == "north":
                    door_x = cx - half
                    door_y = neighbour_rect.bottom
                    door_w = self.door_w
                    door_h = rect.top - neighbour_rect.bottom
                    pygame.draw.rect(self.screen, connector_colour, (door_x, door_y, door_w, door_h))
                    if stair_connection and door_h > 4:
                        for i in range(1, 4):
                            step_y = door_y + (door_h * i // 4)
                            pygame.draw.line(self.screen, (60, 60, 60), (door_x, step_y), (door_x + door_w, step_y), 1)
                elif direction == "south":
                    door_x = cx - half
                    door_y = rect.bottom
                    door_w = self.door_w
                    door_h = neighbour_rect.top - rect.bottom
                    pygame.draw.rect(self.screen, connector_colour, (door_x, door_y, door_w, door_h))
                    if stair_connection and door_h > 4:
                        for i in range(1, 4):
                            step_y = door_y + (door_h * i // 4)
                            pygame.draw.line(self.screen, (60, 60, 60), (door_x, step_y), (door_x + door_w, step_y), 1)
                elif direction == "west":
                    door_x = neighbour_rect.right
                    door_y = cy - half
                    door_w = rect.left - neighbour_rect.right
                    door_h = self.door_w
                    pygame.draw.rect(self.screen, connector_colour, (door_x, door_y, door_w, door_h))
                    if stair_connection and door_w > 4:
                        for i in range(1, 4):
                            step_x = door_x + (door_w * i // 4)
                            pygame.draw.line(self.screen, (60, 60, 60), (step_x, door_y), (step_x, door_y + door_h), 1)
                elif direction == "east":
                    door_x = rect.right
                    door_y = cy - half
                    door_w = neighbour_rect.left - rect.right
                    door_h = self.door_w
                    pygame.draw.rect(self.screen, connector_colour, (door_x, door_y, door_w, door_h))
                    if stair_connection and door_w > 4:
                        for i in range(1, 4):
                            step_x = door_x + (door_w * i // 4)
                            pygame.draw.line(self.screen, (60, 60, 60), (step_x, door_y), (step_x, door_y + door_h), 1)

            label = self.font.render(room.room_type, True, COL_TEXT)
            label_x = rect.centerx - label.get_width() // 2
            label_y = rect.centery - label.get_height() // 2
            self.screen.blit(label, (label_x, label_y))

            if room.id == self.agent_room_id:
                pygame.draw.circle(self.screen, COL_AGENT, rect.center, 10)

        panel_x = self.screen_w - INFO_WIDTH
        pygame.draw.rect(self.screen, COL_PANEL, (panel_x, 0, INFO_WIDTH, self.screen_h))

        current_room = self.building.rooms[self.agent_room_id]
        lines = [
            "Navigation Agent",
            "",
            f"Location : {current_room.room_type}",
            f"Steps    : {self.steps}",
            "",
            "Log:",
        ]
        lines = lines + self.log_lines

        y = 16
        char_width = self.font.size("a")[0]
        max_chars  = (INFO_WIDTH - 24) // char_width

        def wrap(text):
            words = text.split(" ")
            wrapped_lines = []
            current_line = ""
            for word in words:
                if len(current_line) + len(word) + 1 <= max_chars:
                    current_line = (current_line + " " + word).strip()
                else:
                    if current_line:
                        wrapped_lines.append(current_line)
                    current_line = word
            if current_line:
                wrapped_lines.append(current_line)
            return wrapped_lines

        all_wrapped = []
        for line in lines:
            for wrapped_line in wrap(line):
                all_wrapped.append(wrapped_line)

        self.log_scroll = min(self.log_scroll, max(0, len(all_wrapped) - 1))
        visible = all_wrapped[self.log_scroll:]
        for wrapped_line in visible:
            surf = self.font.render(wrapped_line, True, COL_TEXT)
            self.screen.blit(surf, (panel_x + 12, y))
            y += surf.get_height() + 6
            if y > self.screen_h - 10:
                break

    def tick(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_SPACE:
                    self.on_space()
            if event.type == pygame.MOUSEWHEEL:
                self.log_scroll -= event.y
                self.log_scroll = max(0, self.log_scroll)

        self.screen.fill(COL_BG)
        self.draw()
        pygame.display.flip()
        self.clock.tick(FPS)
        return True

    def close(self):
        pygame.quit()