# Football Weekly Screener Agent

AI agent that summarizes the coming week's fixtures across 10 leagues, screens home teams
with better stats than the away team (last 6 league matches, goals for/against, table rank,
possession) and sends the result to Telegram.

Stats are computed in code; the LLM only writes the summary. Statistical screening does not
guarantee match results. This is not betting or financial advice.

## Setup
```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in keys
```

## Plan
See [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md).
