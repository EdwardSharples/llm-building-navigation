import argparse
import csv
import time
import random

from generator import generate_building
from agents import HeuristicAgent, LLMAgent


def find_seeds_by_target(num_rooms, trials_per_target):
    target_types = ["bedroom", "bathroom", "kitchen", "living room",
                    "entrance", "office", "garage", "dining room"]

    seeds_by_target = {t: [] for t in target_types}
    used_seeds      = set()
    attempt         = 0

    while True:
        all_done = True
        for t in target_types:
            if len(seeds_by_target[t]) < trials_per_target:
                all_done = False
                break
        if all_done:
            break

        seed = random.randint(1, 999999)
        if seed in used_seeds:
            continue

        building = generate_building(num_rooms=num_rooms, seed=seed)
        attempt += 1

        exclude    = {"hallway", "stairs", "landing"}
        start_type = building.rooms[building.start_room_id].room_type

        valid_targets = []
        for room in building.rooms.values():
            if room.room_type not in exclude and room.room_type != start_type:
                valid_targets.append(room.room_type)
        valid_targets = list(set(valid_targets))

        random.shuffle(valid_targets)
        for target in valid_targets:
            if target in seeds_by_target and len(seeds_by_target[target]) < trials_per_target:
                seeds_by_target[target].append(seed)
                used_seeds.add(seed)
                break

    print(f"Found all seeds after {attempt} attempts")
    return seeds_by_target


def run_trial(agent, building, target_room_type, max_steps=50, renderer=None, delay=0.0):
    agent.reset()
    building.reset_visited()

    current_id = building.start_room_id
    building.rooms[current_id].visited = True

    if renderer:
        renderer.agent_room_id = current_id
        renderer.target        = target_room_type
        renderer.steps         = 0
        renderer.log_lines     = []
        renderer.log(f"Target: {target_room_type}")
        for _ in range(20):
            renderer.tick()
            time.sleep(1/30)

    for step in range(max_steps):
        current_room = building.rooms[current_id]

        if current_room.room_type == target_room_type and step > 0:
            if renderer:
                renderer.log(f"Found {target_room_type} in {step} steps!")
                renderer.tick()
            return {
                "success":       True,
                "steps":         step,
                "rooms_visited": sum(1 for r in building.rooms.values() if r.visited),
                "target_type":   target_room_type,
            }

        exits = building.available_exits(current_id)
        if not exits:
            break

        action = agent.choose_action(building, current_id, target_room_type)
        reasoning = agent.get_last_reasoning() if hasattr(agent, "get_last_reasoning") else ""

        if action not in exits:
            action = random.choice(list(exits.keys()))

        current_id = exits[action]
        building.rooms[current_id].visited = True

        if renderer:
            renderer.agent_room_id = current_id
            renderer.steps += 1
            if reasoning:
                reasoning_number = renderer.steps
                renderer.log(f"{reasoning_number}. {reasoning}")
            renderer.log(f"-> {action} to {building.rooms[current_id].room_type}")
            if not renderer.tick():
                break
            if delay:
                time.sleep(delay)

    return {
        "success":       False,
        "steps":         max_steps,
        "rooms_visited": sum(1 for r in building.rooms.values() if r.visited),
        "target_type":   target_room_type,
    }


def wait_for_space(renderer, message):
    import pygame

    font       = pygame.font.SysFont("monospace", 16, bold=True)
    font_small = pygame.font.SysFont("monospace", 13)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_SPACE:
                    return True
            if event.type == pygame.MOUSEWHEEL:
                renderer.log_scroll -= event.y
                renderer.log_scroll = max(0, renderer.log_scroll)

        renderer.screen.fill((22, 24, 28))
        renderer.draw()

        bar_h = 32
        bar_y = renderer.screen_h - bar_h
        bar_w = renderer.screen_w - 300
        pygame.draw.rect(renderer.screen, (28, 36, 30), (0, bar_y, bar_w, bar_h))
        pygame.draw.line(renderer.screen, (60, 100, 70), (0, bar_y), (bar_w, bar_y), 1)

        msg_surf  = font.render(message, True, (160, 220, 160))
        hint_surf = font_small.render("SPACE to continue  |  ESC to quit", True, (80, 110, 80))
        renderer.screen.blit(msg_surf,  (14, bar_y + 4))
        renderer.screen.blit(hint_surf, (14 + msg_surf.get_width() + 20, bar_y + 8))

        pygame.display.flip()
        renderer.clock.tick(30)


def run_experiment(
    n_trials    = 80,
    num_rooms   = 10,
    max_steps   = 50,
    visualise   = False,
    watch       = False,
    llm_delay   = 0.5,
    output_file = "results.csv",
    run_llm     = True,
    llm_only    = False,
    verbose     = False,
):
    if llm_only:
        agents = {"llm": LLMAgent(verbose=verbose)}
    elif not run_llm:
        agents = {"heuristic": HeuristicAgent()}
    else:
        agents = {"heuristic": HeuristicAgent(), "llm": LLMAgent(verbose=verbose)}

    trials_per_target = n_trials // 8
    seeds_by_target   = find_seeds_by_target(num_rooms, trials_per_target)

    trial_list = []
    for target_type, seeds in seeds_by_target.items():
        for seed in seeds:
            trial_list.append((seed, target_type))
    random.shuffle(trial_list)

    renderer = None
    if visualise or watch:
        from renderer import Renderer
        sample   = generate_building(num_rooms=num_rooms, seed=42)
        title    = "Watch Mode. SPACE to advance" if watch else "Navigation Experiment"
        renderer = Renderer(sample, title=title)

    results = []

    for agent_name, agent in agents.items():
        print(f"\nRunning {agent_name} agent ({len(trial_list)} trials)")

        for trial_idx, (seed, target_type) in enumerate(trial_list):
            building = generate_building(num_rooms=num_rooms, seed=seed)

            if renderer:
                renderer.load_building(building)

            if watch:
                print(f"\n  Trial {trial_idx+1} | Agent: {agent_name} | Target: {target_type} | Seed: {seed}")
                for room in building.rooms.values():
                    conns = ", ".join(f"{d} -> {building.rooms[rid].room_type}" for d, rid in room.connections.items())
                    start_marker = " <-- START" if room.id == building.start_room_id else ""
                    print(f"    [{room.room_type}]{start_marker}  exits: {conns}")
                print()

            if watch:
                delay = llm_delay if agent_name == "llm" else 0.8
            else:
                delay = llm_delay if agent_name == "llm" else 0.0

            result = run_trial(
                agent            = agent,
                building         = building,
                target_room_type = target_type,
                max_steps        = max_steps,
                renderer         = renderer if (visualise or watch) else None,
                delay            = delay,
            )

            result["agent"]     = agent_name
            result["trial"]     = trial_idx + 1
            result["seed"]      = seed
            result["num_rooms"] = num_rooms
            results.append(result)

            status = "Success" if result["success"] else "Fail"
            print(
                f"  Trial {trial_idx+1:>3}: {status}  "
                f"target={target_type:<12}  "
                f"steps={result['steps']:>3}  "
                f"visited={result['rooms_visited']}/{num_rooms}"
            )

            if watch and renderer:
                status_str = "Found!" if result["success"] else "Failed"
                msg = f"Trial {trial_idx+1}: {status_str} in {result['steps']} steps"
                if not wait_for_space(renderer, msg):
                    print("Window closed, stopping.")
                    break
            elif renderer and not renderer.tick():
                print("Window closed, stopping.")
                break

    if renderer:
        renderer.close()

    if results:
        keys = ["agent", "trial", "seed", "num_rooms", "target_type", "success", "steps", "rooms_visited"]
        with open(output_file, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(results)
        print(f"\nResults saved to {output_file}")

    return results


def print_summary(results):
    by_agent = {}
    for r in results:
        agent = r["agent"]
        if agent not in by_agent:
            by_agent[agent] = []
        by_agent[agent].append(r)

    print("\nSUMMARY")
    for agent_name, trials in by_agent.items():
        successes    = [t for t in trials if t["success"]]
        success_rate = len(successes) / len(trials) * 100
        avg_steps    = sum(t["steps"] for t in successes) / len(successes) if successes else 0
        avg_visited  = sum(t["rooms_visited"] for t in trials) / len(trials)

        print(f"\n{agent_name.upper()} AGENT")
        print(f"  Trials           : {len(trials)}")
        print(f"  Success rate     : {success_rate:.1f}%")
        print(f"  Avg steps        : {avg_steps:.1f}  (successful trials only)")
        print(f"  Avg rooms visited: {avg_visited:.1f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run navigation experiment")
    parser.add_argument("--trials",    type=int,   default=80)
    parser.add_argument("--rooms",     type=int,   default=10)
    parser.add_argument("--steps",     type=int,   default=50)
    parser.add_argument("--visualise", action="store_true")
    parser.add_argument("--watch",     action="store_true")
    parser.add_argument("--no-llm",    action="store_true")
    parser.add_argument("--llm-only",  action="store_true")
    parser.add_argument("--verbose",   action="store_true")
    parser.add_argument("--output",    type=str,   default="results.csv")
    parser.add_argument("--delay",     type=float, default=0.5)
    args = parser.parse_args()

    results = run_experiment(
        n_trials    = args.trials,
        num_rooms   = args.rooms,
        max_steps   = args.steps,
        visualise   = args.visualise,
        watch       = args.watch,
        llm_delay   = args.delay,
        output_file = args.output,
        run_llm     = not args.no_llm,
        llm_only    = args.llm_only,
        verbose     = args.verbose,
    )

    print_summary(results)