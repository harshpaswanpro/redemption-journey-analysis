# Three broken planks

People pick a reward on a bank's page, and more than four in ten leave without it. What should one engineer repair first?

**Short answer: the one-time code on Android version 8.2. It takes one week and brings back 583 rewards every four weeks. The biggest hole, rewards people cannot afford, comes second because it takes three weeks.**

**[▶ Repair the bridge](https://harshpaswanpro.github.io/redemption-journey-analysis/)** · **[Read the backlog](BACKLOG.md)** · **[See all my projects](https://harshpaswanpro.github.io/)**

[![People with golden bags cross a rope bridge over a green gorge](assets/bridge.jpg)](https://harshpaswanpro.github.io/redemption-journey-analysis/)

Everyone on the bridge has chosen a reward. Three places are broken, and people turn back there. Choose the order of the repairs and see how many more rewards arrive in eight weeks.

> The 120,000 visits are **simulated**, with one fault planted in an app release for the analysis to find.

## What I found

42,304 visits reached the point of choosing, and 57.6% of them got the reward.

| Repair | Work | More rewards in four weeks | For each week of work |
|---|---|---|---|
| **Repair the one-time code** | 1 week | 583 | **583** |
| Show affordable rewards first | 3 weeks | **1,045** | 348 |
| Hide rewards that are sold out | 2 weeks | 201 | 100 |

- **70% of the losses have one reason:** not enough points, and the page says so only at the end.
- **The code fails 22% of the time on version 8.2, and 4% on all others.** So the release is at fault.
- **How sure is the order?** I varied my guesses 20,000 times. The code repair came first in 89% of them.

## How it is built

| Path | What it does |
|---|---|
| `run.py` | Makes the visits, measures each step, ranks the repairs, tests the order |
| `queries.sql` | The same funnel in SQL |
| `BACKLOG.md` | User stories and acceptance criteria for the three repairs |
| `results/` | The numbers, the Excel sheet and a sample of visits |
| `web/` | The 3D gorge, written with three.js |

```
pip install -r requirements.txt
python run.py
npm install && npm run build
```

## Be careful

- The weeks of work, and how many people would choose something else, are my guesses. I would ask the engineers first.
- Some people look at rewards they cannot afford just for fun. Not each of them is a real loss.

By Harsh Paswan.
