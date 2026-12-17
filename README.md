# Waste Segregation System

A small Flask web app that sorts your garbage for you. Type an item into the browser — "banana peel", "battery", "plastic bottle" — and it tells you which bin it belongs to, how to dispose of it, and how risky it is.

It tries a **local Ollama LLM** first and falls back to a **keyword-based classifier** when Ollama isn't running, so it never just breaks.


## Screenshots

![Smart Waste Segregation System - web dashboard](docs/screenshots/waste_segregator.png)

## How it works

```
User input
   │
   ▼
Ollama LLM (qwen2.5:14b, local)
   │  fails / not installed
   ▼
Rule-based fallback classifier
   │
   ▼
{ category, disposal, risk, reason, source }
```

## Categories

| Category | Examples |
|---|---|
| Wet Waste | banana peel, leftovers, leaves |
| Dry Waste | cardboard, packaging, dust |
| Recyclable | plastic bottle, glass jar, aluminum can |
| Hazardous | battery, paint, medicine, bleach |

## Features

- Hybrid pipeline: LLM first, keyword fallback — works fully offline
- Disposal advice and risk level for every prediction
- Flask REST API (`POST /classify`) plus a simple browser UI
- Input validation (empty or oversized prompts are rejected)
- Single-file backend — easy to read and hack on

## Tech Stack

Python, Flask, [Ollama](https://ollama.com) (optional), rule-based keyword scoring

## Getting Started

```bash
pip install flask requests
```

Optional — for the LLM path:

```bash
ollama pull qwen2.5:14b
```

Run it:

```bash
python backend_wasteAI.py
```

Then open <http://127.0.0.1:5000>.

No Ollama? No problem — the app automatically uses the rule-based classifier.

## API Example

```bash
curl -X POST http://127.0.0.1:5000/classify \
  -H "Content-Type: application/json" \
  -d '{"item": "plastic bottle"}'
```

```json
{
  "category": "Recyclable Waste",
  "disposal": "Rinse and place in the recycling bin...",
  "risk": "Low",
  "reason": "Plastic bottles can be recycled...",
  "source": "ollama"
}
```

## Project Structure

```
wasteAI_sourcecode/
├── backend_wasteAI.py              # Flask app, Ollama client, fallback classifier
├── templates/
│   └── frontend_wasteAI.html       # Browser UI
└── .gitignore
```

The model name lives in `OLLAMA_MODEL` near the top of `backend_wasteAI.py` — swap it for whatever you have installed.

## Status

One of my earlier experiments, kept simple on purpose. The keyword fallback is only as good as its word list, so the LLM path is much more accurate on unusual inputs.

---

**About the author:** I'm Aarav, a 15-year-old developer, and this is one of my self-taught experiments. Found a bug or have an idea? Open an issue — I'd love to hear it.
