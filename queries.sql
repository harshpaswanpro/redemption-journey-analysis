-- One row per visit to the rewards page.

-- name: funnel
SELECT COUNT(*) AS opened, SUM(viewed) AS viewed, SUM(chose) AS chose, SUM(chose = 1 AND result NOT IN ('not_enough_points', 'out_of_stock')) AS reached_otp,
       SUM(result = 'redeemed') AS redeemed
FROM visits;

-- name: losses
WITH stopped AS (SELECT result, COUNT(*) AS visits FROM visits WHERE chose = 1 AND result <> 'redeemed' GROUP BY result)
SELECT result, visits, ROUND(100.0 * visits / SUM(visits) OVER (), 1) AS share_pct, RANK() OVER (ORDER BY visits DESC) AS position
FROM stopped ORDER BY position;

-- name: otp_by_version
SELECT week, version, COUNT(*) AS tries, SUM(result = 'otp_failed') AS failed
FROM visits
WHERE chose = 1 AND result NOT IN ('not_enough_points', 'out_of_stock')
GROUP BY week, version ORDER BY week, version;

-- name: by_reward
SELECT reward, COUNT(*) AS chose, ROUND(100.0 * AVG(result = 'not_enough_points'), 1) AS not_enough_pct,
       ROUND(100.0 * AVG(result = 'out_of_stock'), 1) AS out_of_stock_pct, ROUND(100.0 * AVG(result = 'redeemed'), 1) AS redeemed_pct
FROM visits WHERE chose = 1 GROUP BY reward ORDER BY chose DESC;

-- name: weekly
SELECT week, COUNT(*) AS visits, SUM(chose) AS chose, SUM(result = 'redeemed') AS redeemed, SUM(result = 'not_enough_points') AS not_enough_points,
       SUM(result = 'out_of_stock') AS out_of_stock, SUM(result = 'otp_failed') AS otp_failed
FROM visits GROUP BY week ORDER BY week;
