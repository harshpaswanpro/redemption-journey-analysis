# Redemption Journey Analysis

`SQL (CTE, window functions) · Python · Excel · Matplotlib`

Members open a bank's rewards page, choose something, and still leave without it. **Where does the journey break, and what should be fixed first?**

![Demo](assets/demo.gif)

*OTP failures by week. The new app version breaks away as soon as it is released.*

> The data is simulated so that anyone can run the project and check the answer.

## What I found

- Only **57.6% of members who choose a reward actually get it**.
- **Most losses happen because the reward was never affordable.** "Not enough points" explains 70% of them, and members only learn this at the end.
- **One app version is broken.** OTP fails 22% of the time on Android 8.2, against 4% everywhere else.
- **The biggest problem is not the first one to fix.** Showing affordable rewards first could add more redemptions (1,045 against 583 in four weeks), but the OTP repair gives more for each week of work (583 against 348).
- That order holds in **89% of cases** when my guesses about effort and recovery are varied.

## Results

### Why do members leave empty-handed?

![Why do members leave empty-handed?](assets/1_losses.png)

Every visit where a reward was chosen but not received. Each visit has one reason.

### When did OTP start failing?

![When did OTP start failing?](assets/2_otp.png)

Other versions stayed flat, so the cause is in the 8.2 release and not in the OTP service.

### What should be fixed first?

![What should be fixed first?](assets/3_priority.png)

The left chart shows size, the right chart shows value for effort. They give different answers.

## How it works

1. **Create visits.** 120,000 visits over 12 weeks, with one fault planted in an app release.
2. **Find the losses in SQL.** `queries.sql` builds the funnel, ranks the reasons and compares app versions by week.
3. **Size each fix.** The OTP gain comes from the data. The other two need a guess about how many members would choose something else.
4. **Test the guesses.** The ranking is repeated 20,000 times with effort and recovery drawn from a low-to-high range.
5. **Hand it over.** [BACKLOG.md](BACKLOG.md) has the user stories. `results/redemption_kpis.xlsx` is a dashboard with live formulas: change a yellow cell and the ranking updates.

## Run it

Needs Python 3.11 or newer. It takes about a minute.

```bash
pip install -r requirements.txt
python run.py            # rebuilds every chart and result
python test_project.py   # runs the checks
```

## Checks

- SQL results match pandas
- Every chosen reward has exactly one outcome
- Nobody redeems what they cannot afford
- The planted OTP fault is found, and nothing is found when it is removed
- The OTP estimate is right on a case worked out by hand
- The Excel file has formulas and the right inputs

## Limits and assumptions

- The data is simulated and says nothing about any real bank or programme.
- Effort in weeks and the share of members recovered are my guesses. Engineers and a real test should replace them.
- Some members look at rewards they cannot afford just to browse, so not all of those visits are true losses.

## Files

| File | What it holds |
|---|---|
| `run.py` | Data, analysis and charts |
| `queries.sql` | The five SQL queries |
| `workbook.py` | Builds the Excel dashboard |
| `BACKLOG.md` | User stories and acceptance criteria |
| `style.py` | Chart style |
| `test_project.py` | Automated checks |
| `assets/` | Charts and demo |
| `results/` | Tables and `metrics.json`, the source of every number above |
