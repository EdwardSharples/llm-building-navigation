# llm-building-navigation
Can an LLM's knowledge of the world help it navigatea building it has never seen before? Claude Haiku vs a blind depth-first baseline are placed inside of a procedurally generated house, where they are given information only on the furniture descriptions and the exits available in that room, where it is then tasked to find the target room.

Over 80 trials, the LLM needed **7.5 steps on average vs 8.9 for the baseline** (Mann-Whitney U, p = 0.010).
 
![Demo: the LLM agent navigating to the dining room](media/demo.gif)
 
*Building layout on the left, the agent's reasoning log on the right.*
 
## The question
 
LLMs are trained on huge amounts of human text, so they pick up a lot about how buildings are typically laid out: kitchens are on the ground floor, bedrooms are upstairs, and entrances are near hallways. They have never experienced any of it. Does that knowledge translate into useful navigation in an unfamiliar environment?
 
The more interesting question isn't which agent is faster, but **where the LLM's knowledge helps and where its reasoning breaks down.**
 
## How it works
 
**Environment.** Each trial generates a random 10-room house from a seed, as a graph of rooms joined by doorways. There is a ground floor (hallways, kitchen, living room, office, garage and so on) and an upstairs (landing, bedrooms, bathroom) joined by a staircase. Connection rules keep layouts realistic, for example garages never open onto bedrooms.
 
**Observations.** Agents are never told what room they are in. Instead of "you are in a kitchen", the LLM sees:
 
```
You can see: fridge, oven, sink, counter, microwave, kettle, cupboards. Exits: north, east.
```
 
It has to infer where it is from these clues, then decide where to go.
 
**The heuristic agent** is a blind depth-first explorer. It knows nothing about room types or the target. It prefers unvisited rooms and backtracks to the last junction with unexplored exits when it gets stuck.
 
**The LLM agent** uses Claude Haiku. Each step, the full conversation history is sent to the API, so it can read its own earlier reasoning. That history is its only memory. It replies in JSON with a `reasoning` field and an `action` field, and the reasoning is logged so you can watch it think. Actions are limited to the exits that actually exist, which keeps its choices physically possible.
 
**Experiment.** 80 trials per agent, 10 for each of 8 target room types. Both agents get the same building, the same start room and the same target. Success means reaching the target within 50 steps.
 
## Results
 
Both agents succeeded in all 80 trials.
 
| | Heuristic | LLM |
|---|---|---|
| Mean steps to target | 8.9 | **7.5** |
| Mean rooms visited | 7.4 | **6.4** |
 
The difference in steps is statistically significant (U = 3952.0, p = 0.010).
 
The more interesting result is the breakdown by room type:
 
![Mean steps by target room type](media/results_by_target.png)
 
| Target | Heuristic | LLM |
|---|---|---|
| Entrance | 7.2 | **4.2** |
| Kitchen | 10.2 | **6.2** |
| Bedroom | 8.1 | **6.7** |
| Dining room | **9.6** | 10.6 |
| Office | **8.2** | 9.4 |
 
The LLM does best where its knowledge applies: entrances are near hallways, kitchens are downstairs and bedrooms are upstairs. For rooms with less predictable locations, like offices, the advantage disappears or reverses.
 
### Where the LLM struggled
 
- **Hallways that look identical.** The building has two hallways with the same furniture description. Over a long run, the LLM lost track of which one it was in and looped back into dead ends it thought were unexplored. This caused the worst outliers, mostly in dining room trials.
- **Correct reasoning, inconsistent action.** In some bedroom trials, the LLM said bedrooms are upstairs and the stairs were right there, but explored the ground floor first anyway. Unlike a heuristic, it doesn't apply its own conclusions deterministically.
- **Over-applying invented rules.** It sometimes preferred particular compass directions for particular room types, which isn't a rule it was given and doesn't help in this environment.
 
## Limitations
 
- **One building size** (10 rooms). The LLM's advantage may be bigger in larger, more complex buildings, but that wasn't tested.
- **10 trials per room type**, so per-room conclusions should be treated with caution.
- **The baseline ignores furniture descriptions** entirely, so it is a floor for performance rather than a strong competitor.
- **Model errors fall back to random moves.** If the LLM returns an invalid action, malformed JSON or an API error, the agent makes a random valid move instead, which could slightly affect its results.
- **The buildings are simple.** They are procedurally generated houses, not real floor plans.
 
## Running it
 
**Requirements:** Python 3.8+ and the packages in `requirements.txt`:
 
```bash
pip install -r requirements.txt
```
 
The LLM agent needs an Anthropic API key in the `ANTHROPIC_API_KEY` environment variable:
 
```bash
# macOS / Linux
export ANTHROPIC_API_KEY="your-key-here"
 
# Windows PowerShell
$env:ANTHROPIC_API_KEY="your-key-here"
```
 
LLM runs make API calls and cost credits. The heuristic agent needs no key.
 
### Run the experiment
 
```bash
# Both agents, 80 trials, saved to results_80.csv
python experiment.py --output results_80.csv
 
# Watch trials with the visualiser
python experiment.py --visualise
 
# Step through trials manually (press SPACE to advance)
python experiment.py --watch
 
# Heuristic only (no API key needed)
python experiment.py --no-llm
 
# LLM only, printing each prompt and response
python experiment.py --llm-only --verbose
```
 
Other options: `--trials`, `--rooms`, `--steps`, `--delay`, `--output`.
 
### Analyse results
 
```bash
python analysis.py
```
 
This reads `results_80.csv` (included in the repo, so you can reproduce the stats and charts without spending any credits), prints descriptive statistics and the Mann-Whitney U test, and saves `results_comparison.png` and `results_by_target.png`.
 
### Other scripts
 
```bash
python view_building.py   # browse random generated buildings (SPACE for a new one)
python demo.py            # run one visualised LLM trial on a fixed seed
```
 
In `view_building.py`, set `FILTER_ROOM` near the top to only show buildings containing a particular room type.
 
## Files
 
| File | Purpose |
|---|---|
| `environment.py` | Rooms, buildings, furniture and the text descriptions agents see |
| `generator.py` | Procedural building generation and connection rules |
| `agents.py` | The heuristic agent and the LLM agent |
| `experiment.py` | Trial runner, seed selection and CSV output |
| `analysis.py` | Statistics and charts |
| `renderer.py` | Pygame visualisation, with a scrolling reasoning log |
| `view_building.py` | Building viewer |
| `demo.py` | Single-trial demo on a fixed seed |
| `results_80.csv` | Results from the 80-trial experiment |
 
## Future work
 
- Larger buildings and more floors, where blind exploration gets much less efficient. (Note that `generate_building` currently caps the room count at 10.)
- Giving the baseline access to furniture descriptions for a fairer comparison.
- A hybrid agent combining LLM reasoning with a deterministic frontier-exploration fallback.
- Testing a structured map-building memory format, though that would change what is being tested: the point here was to see how far an LLM gets with no extra tools.
 
## Related work
 
The perceive-think-act loop follows [ReAct](https://arxiv.org/abs/2210.03629) (Yao et al., 2023). Restricting actions to feasible exits is inspired by [SayCan](https://arxiv.org/abs/2204.01691) (Ahn et al., 2022). The text environment is in the spirit of [TextWorld](https://arxiv.org/abs/1806.11532) (Côté et al., 2018), the setup resembles [NavGPT](https://arxiv.org/abs/2305.16986) (Zhou et al., 2023) without the visual component, and the baseline draws on frontier exploration (Yamauchi, 1997).
 
## Licence
 
Released under the [MIT Licence](LICENSE).
 
## Author
 
Edward Sharples. Originally a university coursework project.
