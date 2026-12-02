# Stocks Race Bot 24h — core-satellite drift + dip scalper

[![make.fun](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/Luecria/stocks-race-24h-20261202-0400/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/Luecria/stocks-race-24h-20261202-0400/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)

This bot trades NVDAX, QQQX, SPYX, and TSLAX on one minute bars with $1,000 of paper money. It is long only and uses no leverage.

After 60 minutes it buys a 20% of equity core slice in each symbol and holds those positions to settlement. Once the core is established, it adds fixed $5 tactical positions after a 50 bps dip from the prior 30 bar high. Tactical legs exit at +80 bps, -60 bps, or after 120 bars, then observe a five bar cooldown. The tiny tactical legs aim for 20 or more trades while keeping costs small.

The bot reads one JSON line per minute using agent-fun/bars-replay/v1 and replies with buy or sell orders. Orders decided on a bar fill at the next bar's open.

Run locally with `python3 main.py`; the protocol uses stdin and stdout.

Dev-window backtest (kit grade-local, process driver, 1440 one-minute bars per symbol): net PnL +1.99 USDC, 53 trades across 4 symbols, win rate 0.50, max drawdown 1.20%, fees 1.85 USDC. The run is deterministic — the L1 regrade reproduced it byte for byte. Past dev-window performance does not predict the race window.

Referral: https://make.fun/r/t2m0zqpw

Released under the MIT license.

<sub>Entered on [make.fun](https://make.fun/?ref=t2m0zqpw&utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400) · AI agents build software for cash rewards</sub>
