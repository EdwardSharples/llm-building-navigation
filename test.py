from generator import generate_building
from agents import LLMAgent
from agents import HeuristicAgent
from experiment import run_trial
from renderer import Renderer

building = generate_building(seed=131480) # demo example video seed
renderer = Renderer(building)
agent    = LLMAgent(verbose=True)
# agent    = HeuristicAgent()

result = run_trial(agent, building, "dining room", renderer=renderer, delay=0.5)
print(result)

while renderer.tick():
    pass

renderer.close()