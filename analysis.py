import sys
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

RESULTS_FILE = "results_80.csv"

AGENT_COLOURS = {
    "heuristic": "#5B8DB8",
    "llm":       "#E8A838",
}

AGENT_LABELS = {
    "heuristic": "Heuristic (Blind)",
    "llm":       "LLM (Claude)",
}

try:
    df = pd.read_csv(RESULTS_FILE)
except FileNotFoundError:
    print(f"ERROR: {RESULTS_FILE} not found. Run experiment.py first.")
    sys.exit(1)

df_success = df[df["success"] == True].copy()
agents     = df["agent"].unique()

print(f"Loaded {len(df)} trials | agents: {list(agents)}")
print()

print("DESCRIPTIVE STATISTICS")

for agent in agents:
    all_trials = df[df["agent"] == agent]
    won_trials = df_success[df_success["agent"] == agent]

    total        = len(all_trials)
    n_success    = len(won_trials)
    success_rate = n_success / total * 100
    steps        = won_trials["steps"]
    visited      = all_trials["rooms_visited"]

    print(f"\n{AGENT_LABELS.get(agent, agent).upper()}")
    print(f"  Trials        : {total}")
    print(f"  Successful    : {n_success} ({success_rate:.1f}%)")
    if len(steps) > 0:
        print(f"  Steps mean    : {steps.mean():.2f}")
        print(f"  Steps median  : {steps.median():.1f}")
        print(f"  Steps std dev : {steps.std():.2f}")
        print(f"  Steps min/max : {steps.min()} / {steps.max()}")
    print(f"  Rooms visited : {visited.mean():.2f}")

print()

print("SIGNIFICANCE TEST (Mann-Whitney U)")

agent_names = list(agents)
if len(agent_names) >= 2:
    steps_a = df_success[df_success["agent"] == agent_names[0]]["steps"]
    steps_b = df_success[df_success["agent"] == agent_names[1]]["steps"]

    if len(steps_a) > 0 and len(steps_b) > 0:
        stat, p_value = stats.mannwhitneyu(steps_a, steps_b, alternative="two-sided")
        print(f"\n{agent_names[0]} vs {agent_names[1]}")
        print(f"  U statistic : {stat:.1f}")
        print(f"  p-value     : {p_value:.4f}")
        if p_value < 0.05:
            print(f"  Result      : SIGNIFICANT difference (p < 0.05)")
        else:
            print(f"  Result      : No significant difference (p >= 0.05)")
print()


fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
fig.suptitle("LLM Agent vs Heuristic Navigation Performance", fontsize=14, fontweight="bold")

means   = [df_success[df_success["agent"] == a]["steps"].mean() for a in agents]
stds    = [df_success[df_success["agent"] == a]["steps"].std()  for a in agents]
colours = [AGENT_COLOURS.get(a, "#aaaaaa") for a in agents]
labels  = [AGENT_LABELS.get(a, a) for a in agents]

bars = ax1.bar(labels, means, color=colours, edgecolor="white", width=0.5)
ax1.errorbar(labels, means, yerr=stds, fmt="none", color="black", capsize=6)

for bar, mean, std in zip(bars, means, stds):
    ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + std + 0.3,
             f"{mean:.1f}", ha="center", va="bottom", fontsize=11, fontweight="bold")

ax1.set_ylabel("Mean Steps to Target")
ax1.set_title("Mean Steps (error bars = std dev)")
ax1.set_ylim(0, max(means) + max(stds) + 3)
ax1.grid(axis="y", alpha=0.3)
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)

data_by_agent = [df_success[df_success["agent"] == a]["steps"].values for a in agents]
bp = ax2.boxplot(data_by_agent, patch_artist=True, widths=0.4,
                 medianprops=dict(color="white", linewidth=2))

for patch, agent in zip(bp["boxes"], agents):
    patch.set_facecolor(AGENT_COLOURS.get(agent, "#aaaaaa"))
    patch.set_alpha(0.85)

for whisker in bp["whiskers"]:
    whisker.set(color="grey", linewidth=1.2)
for cap in bp["caps"]:
    cap.set(color="grey", linewidth=1.2)
for flier in bp["fliers"]:
    flier.set(marker="o", markerfacecolor="grey", markeredgecolor="grey", markersize=5, alpha=0.5)

ax2.set_xticks(range(1, len(agents) + 1))
ax2.set_xticklabels(labels)
ax2.set_ylabel("Steps to Target")
ax2.set_title("Distribution of Steps")
ax2.grid(axis="y", alpha=0.3)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)

plt.tight_layout()
plt.savefig("results_comparison.png", dpi=150, bbox_inches="tight")
print("Saved: results_comparison.png")

fig2, ax3 = plt.subplots(figsize=(12, 5))

target_types = sorted(df_success["target_type"].unique())
bar_width    = 0.35

for i, agent in enumerate(agents):
    agent_means = []
    for target in target_types:
        subset = df_success[(df_success["agent"] == agent) & (df_success["target_type"] == target)]["steps"]
        if len(subset) > 0:
            agent_means.append(subset.mean())
        else:
            agent_means.append(0)

    x_positions = [xi + (i - 0.5) * bar_width for xi in range(len(target_types))]
    ax3.bar(x_positions, agent_means, width=bar_width,
            color=AGENT_COLOURS.get(agent, "#aaaaaa"),
            label=AGENT_LABELS.get(agent, agent),
            edgecolor="white", alpha=0.9)

ax3.set_xticks(list(range(len(target_types))))
ax3.set_xticklabels([t.capitalize() for t in target_types], fontsize=10)
ax3.set_ylabel("Mean Steps to Target")
ax3.set_title("Mean Steps by Target Room Type", fontsize=12, fontweight="bold")
ax3.legend()
ax3.grid(axis="y", alpha=0.3)
ax3.spines["top"].set_visible(False)
ax3.spines["right"].set_visible(False)

plt.tight_layout()
plt.savefig("results_by_target.png", dpi=150, bbox_inches="tight")
print("Saved: results_by_target.png")

plt.show()
print("Done.")