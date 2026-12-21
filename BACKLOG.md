# Backlog from the analysis

Ordered by extra redemptions for each week of work. The size of each gain is an estimate from simulated data.

## 1. Repair OTP on Android 8.2

**As a member** using the latest Android app, I want my OTP to work so that I can finish redeeming.

- OTP failures on 8.2 fall to the level of the other versions, about 4%.
- A failed OTP shows a clear message and a resend button.
- An alert is raised when any version fails more than twice as often as the rest for a day.
- **Ask engineering first:** what changed in the OTP step in 8.2?

## 2. Show affordable rewards first

**As a member**, I want to see rewards my points can buy so that I am not refused at the end.

- The first screen lists only rewards within my balance.
- Rewards out of reach stay visible lower down, marked with the points still needed.
- **Test before full launch:** I guessed that 25% of refused members would choose something else. A random test should replace that guess.
- **Guardrail:** average reward cost per member.

## 3. Hide rewards that are out of stock

**As a member**, I do not want to choose something that is not available.

- Stock is checked before the reward is shown, not after it is chosen.
- If stock runs out during checkout, similar rewards are offered.
- **Ask partners first:** how often can they send stock updates?