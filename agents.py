import json
import random
import os
import requests


class BaseAgent:

    def reset(self):
        pass

    def choose_action(self, *args):
        pass

    def random_exit(self, building, room_id):
        exits = list(building.rooms[room_id].connections.keys())
        return random.choice(exits)


class HeuristicAgent(BaseAgent):

    def __init__(self):
        self.visited = set()
        self.stack   = []

    def reset(self):
        self.visited = set()
        self.stack   = []

    def choose_action(self, building, current_room_id, _):
        if current_room_id not in self.visited:
            self.visited.add(current_room_id)
            self.stack.append(current_room_id)

        exits = building.available_exits(current_room_id)

        if not exits:
            return self.random_exit(building, current_room_id)

        unvisited_exits = []
        for direction, neighbour_id in exits.items():
            if neighbour_id not in self.visited:
                unvisited_exits.append(direction)

        if unvisited_exits:
            return random.choice(unvisited_exits)

        if len(self.stack) > 1:
            backtrack_target = self.stack[-2]
            for direction, neighbour_id in exits.items():
                if neighbour_id == backtrack_target:
                    self.stack.pop()
                    return direction

        return self.random_exit(building, current_room_id)


class LLMAgent(BaseAgent):

    SYSTEM_PROMPT = """
You are a robot navigating an unknown building.
You have no map. Each message describes what you can see around you and what exits are available.
You are NOT told what type of room you are in. You must deduce it from what you can see.
Your target room type will be given at the start and remains the same throughout.

Your job is to navigate efficiently to the target room.

Rules:
- You can only move through exits that are explicitly listed in the current message.
- Deduce what kind of room you are in from the objects you can see, then use your knowledge of building layouts to decide where to go.
- Remember where you have already been from your previous responses and avoid repeating dead ends.
- Prefer exits that lead somewhere new over backtracking.
- If you believe the target room is accessible from your current position, go there.
- If you are still receiving messages, you have not yet reached the target room. Keep navigating.

Respond in this exact JSON format and nothing else:
{
  "reasoning": "what you think this room is, and why you are choosing this direction",
  "action": "direction"
}

Where "direction" is one of the exits listed in the current message.
"""

    def __init__(self, model="claude-haiku-4-5-20251001", verbose=False):
        self.model        = model
        self.verbose      = verbose
        self.conversation = []

    def reset(self):
        self.conversation = []

    def choose_action(self, building, current_room_id, target_room_type):
        exits = building.available_exits(current_room_id)

        if not exits:
            return self.random_exit(building, current_room_id)

        exit_list = ", ".join(exits.keys())

        if not self.conversation:
            user_message = (
                f"Target room type: {target_room_type}\n"
                f"What you can see: {building.describe_room(current_room_id)}\n"
                f"Available exits: {exit_list}"
            )
        elif building.rooms[current_room_id].room_type == target_room_type:
            user_message = (
                f"You moved.\n"
                f"What you can see: {building.describe_room(current_room_id)}\n"
                f"Available exits: {exit_list}\n"
            )
        else:
            user_message = (
                f"You moved.\n"
                f"What you can see: {building.describe_room(current_room_id)}\n"
                f"Available exits: {exit_list}"
            )

        self.conversation.append({"role": "user", "content": user_message})

        try:
            raw       = self.call_api()
            print(f"[LLM OUTPUT] {raw}")
            data      = json.loads(raw)
            action    = data.get("action", "").strip().lower()
            reasoning = data.get("reasoning", "")

            self.conversation.append({"role": "assistant", "content": raw})

            if action in exits:
                self.last_reasoning = reasoning
                return action

            self.last_reasoning = f"LLM returned invalid action '{action}', falling back."
            return random.choice(list(exits.keys()))

        except json.JSONDecodeError as e:
            self.last_reasoning = f"JSON parse error: {e}"
            return random.choice(list(exits.keys()))

        except Exception as e:
            self.last_reasoning = f"API error: {e}"
            return random.choice(list(exits.keys()))

    def get_last_reasoning(self):
        return getattr(self, "last_reasoning", "")

    def call_api(self):
        if self.verbose and self.conversation:
            last_msg = self.conversation[-1]["content"]
            print()
            print("[LLM INPUT]")
            for line in last_msg.splitlines():
                print(f"  {line}")
            print()

        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable not set.")

        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "content-type":      "application/json",
                "anthropic-version": "2023-06-01",
                "x-api-key":         api_key,
            },
            json={
                "model":      self.model,
                "max_tokens": 256,
                "system":     self.SYSTEM_PROMPT,
                "messages":   self.conversation,
            },
            timeout=15,
        )
        response.raise_for_status()

        raw = response.json()["content"][0]["text"].strip()

        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        return raw