"""Where do members give up when redeeming points, and which problem should be fixed first?"""
import re
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from style import BLUE, CRITICAL, INK, MUTED, ORANGE, RESULTS, SECONDARY, plt, save, save_gif, save_metrics
from workbook import build_workbook

WEEKS, RELEASE = 12, 7
OTHER, NEW = "Everything else", "Android 8.2"
REWARDS = {"Voucher": (.50, 1500, .03), "Product": (.22, 5000, .15), "Cash": (.16, 500, 0), "Travel": (.12, 8000, .02)}   # share, usual cost, out of stock
NAMES = {"not_enough_points": "Not enough points", "otp_failed": "OTP failed", "out_of_stock": "Out of stock", "changed_mind": "Left at the last step"}
# My planning assumptions: share of stopped visits that would go on to redeem (low, middle, high) and weeks of work (low, middle, high)
FIXES = {"otp_failed": ("Repair OTP on Android 8.2", None, (.5, 1, 2)),
         "not_enough_points": ("Show affordable rewards first", (.10, .25, .40), (2, 3, 5)),
         "out_of_stock": ("Hide rewards that are out of stock", (.25, .50, .75), (1, 2, 3))}


def make_visits(n=120_000, seed=11, fault=True):
    rng = np.random.default_rng(seed)
    week = rng.integers(1, WEEKS + 1, n)
    android = rng.random(n) < .55
    new = android & (rng.random(n) < np.clip((week - RELEASE + 1) * .16, 0, .8))
    names = list(REWARDS)
    share, cost, stockout = (np.array(v) for v in zip(*REWARDS.values()))
    kind = rng.choice(len(names), n, p=share)
    balance = rng.lognormal(np.log(4200), .95, n)
    price = cost[kind] * rng.lognormal(0, .45, n)
    viewed = rng.random(n) < .68
    chose = viewed & (rng.random(n) < .52)
    otp_fail = np.where(new & fault, .21, .04)
    result = np.select([~chose, balance < price, rng.random(n) < stockout[kind], rng.random(n) < otp_fail, rng.random(n) < .09],
                       ["left_early", "not_enough_points", "out_of_stock", "otp_failed", "changed_mind"], "redeemed")
    return pd.DataFrame({"visit_id": np.arange(n), "week": week, "version": np.where(new, NEW, OTHER), "reward": np.array(names)[kind],
                         "balance": balance.round().astype(int), "price": price.round().astype(int), "viewed": viewed.astype(int), "chose": chose.astype(int), "result": result})


def query(visits):
    text = (Path(__file__).parent / "queries.sql").read_text(encoding="utf-8")
    parts = re.split(r"-- name: (\w+)\n", text)[1:]
    with sqlite3.connect(":memory:") as con:
        visits.to_sql("visits", con, index=False)
        return {name: pd.read_sql(sql, con) for name, sql in zip(parts[::2], parts[1::2])}


def otp_rescue(otp, recent=4):
    """Extra redemptions if the new version failed only as often as the others, in the latest weeks. Uses only what the data shows."""
    t = otp[otp.week > WEEKS - recent].groupby("version")[["tries", "failed"]].sum()
    normal = t.loc[OTHER, "failed"] / t.loc[OTHER, "tries"]
    return max(0.0, t.loc[NEW, "failed"] - normal * t.loc[NEW, "tries"])


def size_fixes(visits, q, recent=4):
    """Extra redemptions in the latest four weeks for each fix, with the middle assumptions."""
    late = visits[(visits.week > WEEKS - recent) & (visits.chose == 1)]
    finishes = (late.result == "redeemed").sum() / late.result.isin(["redeemed", "changed_mind"]).sum()
    rows = []
    for key, (name, rate, effort) in FIXES.items():
        lost = (late.result == key).sum()
        gain = otp_rescue(q["otp_by_version"], recent) * finishes if rate is None else lost * rate[1]
        rows.append({"key": key, "fix": name, "lost": int(lost), "recover": gain / lost, "gain": gain, "weeks": effort[1], "gain_per_week": gain / effort[1]})
    return pd.DataFrame(rows).sort_values("gain_per_week", ascending=False, ignore_index=True)


def how_sure(fixes, draws=20_000, seed=5):
    """How often each fix ranks first when every guess is drawn from its low-to-high range."""
    rng = np.random.default_rng(seed)
    score = []
    for r in fixes.itertuples():
        _, rate, effort = FIXES[r.key]
        gain = r.gain if rate is None else r.lost * rng.triangular(*rate, draws)
        score.append(gain / rng.triangular(*effort, draws))
    first = np.argmax(score, axis=0)
    return {r.key: 100 * np.mean(first == i) for i, r in enumerate(fixes.itertuples())}


def main():
    v = make_visits()
    q = query(v)
    f = q["funnel"].iloc[0]
    losses, otp = q["losses"].set_index("result"), q["otp_by_version"]
    fixes = size_fixes(v, q)
    sure = how_sure(fixes)

    fig, ax = plt.subplots(figsize=(8, 3.6))
    order = losses.sort_values("visits")
    bars = ax.barh([NAMES[k] for k in order.index], order.visits, .6, color=[BLUE if k == losses.index[0] else MUTED for k in order.index])
    ax.bar_label(bars, [f"{a:,} ({b:.0f}%)" for a, b in zip(order.visits, order.share_pct)], padding=5, color=INK)
    ax.set(xlim=(0, order.visits.max() * 1.22), xlabel="Visits that chose a reward but did not get it")
    ax.grid(axis="y", visible=False)
    ax.set_title("Most failed redemptions were never affordable")
    save(fig, "1_losses.png")

    otp = otp.assign(rate=100 * otp.failed / otp.tries)
    lines = {ver: g.set_index("week").rate for ver, g in otp.groupby("version")}

    def draw(ax, upto):
        ax.axvline(RELEASE, color=MUTED, ls="--", lw=1.3)
        ax.text(RELEASE - .12, 29, "8.2 released", ha="right", color=SECONDARY, fontsize=9)
        for ver, color in ((OTHER, BLUE), (NEW, ORANGE)):
            s = lines[ver].loc[:upto]
            if len(s):
                ax.plot(s.index, s, color=color, marker="o", ms=5)
                ax.text(s.index[-1] + .2, s.iloc[-1], f"{ver}\n{s.iloc[-1]:.0f}%", va="center", color=INK, fontsize=9)
        ax.set(xlim=(.7, WEEKS + 1.9), ylim=(0, 31), xticks=range(1, WEEKS + 1), xlabel="Week", ylabel="OTP attempts that fail (%)")

    fig, ax = plt.subplots(figsize=(8, 4))
    draw(ax, WEEKS)
    ax.set_title("OTP failures jumped with one app version")
    save(fig, "2_otp.png")

    fig, ax = plt.subplots(figsize=(8, 4))
    fig.subplots_adjust(left=.09, right=.97, top=.88, bottom=.14)

    def update(k):
        ax.clear()
        draw(ax, k)
        ax.set_title(f"OTP failures up to week {k}")

    save_gif(fig, update, list(range(1, WEEKS + 1)) + [WEEKS] * 5, fps=2)

    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.5), sharey=True)
    show = fixes.iloc[::-1]
    for ax, col, title in ((axes[0], "gain", "Extra redemptions in four weeks"), (axes[1], "gain_per_week", "Per week of work")):
        bars = ax.barh(show.fix, show[col], .55, color=[BLUE if x == show[col].max() else MUTED for x in show[col]])
        ax.bar_label(bars, fmt="{:,.0f}", padding=4, color=INK)
        ax.set_xlim(0, show[col].max() * 1.2)
        ax.grid(axis="y", visible=False)
        ax.set_title(title, fontsize=11)
    save(fig, "3_priority.png")

    build_workbook(RESULTS / "redemption_kpis.xlsx", q["weekly"], fixes, NAMES)
    v.head(400).to_csv(RESULTS / "visits_sample.csv", index=False)
    q["by_reward"].to_csv(RESULTS / "by_reward.csv", index=False)
    fixes.drop(columns="key").round(3).to_csv(RESULTS / "priorities.csv", index=False)
    late = otp[otp.week >= WEEKS - 3].groupby("version")[["tries", "failed"]].sum()
    rate = 100 * late.failed / late.tries
    pick = fixes.set_index("key")
    metrics = {
        "visits": len(v), "redeemed_pct": round(100 * f.redeemed / f.opened, 1), "chose": int(f.chose), "completion_pct": round(100 * f.redeemed / f.chose, 1),
        "not_enough_share": round(losses.share_pct["not_enough_points"]), "otp_new_pct": round(rate[NEW]), "otp_other_pct": round(rate[OTHER]),
        "product_stock_pct": round(q["by_reward"].set_index("reward").out_of_stock_pct["Product"]),
        "first_fix": fixes.fix[0], "first_sure_pct": round(sure[fixes.key[0]]), "biggest_fix": fixes.fix[fixes.gain.idxmax()],
    }
    for key, short in (("otp_failed", "otp"), ("not_enough_points", "points"), ("out_of_stock", "stock")):
        metrics[f"{short}_gain"] = round(pick.gain[key])
        metrics[f"{short}_per_week"] = round(pick.gain_per_week[key])
        metrics[f"{short}_first_pct"] = round(sure[key])
    save_metrics(metrics)


if __name__ == "__main__":
    main()
