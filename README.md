# Nullius

A macOS automation agent that operates your computer through natural language. Tell it what you want done, it figures out how.

Nullius reads the screen using macOS Accessibility APIs and screenshots, feeds that context to an LLM, and executes the decided action (click, type, scroll, etc.) through Quartz CGEvent. It loops this perceive-decide-act cycle until the task is done or it runs out of steps.

## How it works

```
[Natural language task]
        |
        v
   Perceive (Accessibility tree + screenshot)
        |
        v
   Decide (LLM picks next action)
        |
        v
   Execute (mouse/keyboard/AppleScript)
        |
        v
   Done? --no--> loop back to Perceive
```

The Accessibility API gives structured info -- button labels, text field values, element positions. When that's not enough (some apps barely expose anything), it falls back to screenshot + vision. The LLM sees both and returns a JSON action.

## Architecture

```
nullius/
  agent.py          # Main loop: perceive -> decide -> execute
  cli.py            # Click CLI commands
  perception/
    accessibility.py  # macOS AX API, reads UI element trees
    screenshot.py     # Quartz screen capture, base64 for LLM
  ai/
    base.py           # Action dataclass, backend interface
    claude_backend.py # Anthropic Claude
    gemini_backend.py # Google Gemini
    openai_backend.py # OpenAI GPT-4o
  executor/
    mouse.py          # CGEvent mouse control
    keyboard.py       # CGEvent keyboard + Unicode input
    applescript.py    # osascript wrappers for app management
  safety/
    confirm.py        # Prompts user before destructive actions
```

## Setup

Requires macOS and Python 3.11+.

```bash
pip install -e .
```

You'll need to grant your terminal app two permissions in System Settings > Privacy & Security:
- **Accessibility** (for reading UI elements and sending input events)
- **Screen Recording** (for screenshots)

Set at least one API key:

```bash
export ANTHROPIC_API_KEY=sk-...    # for Claude backend
export GEMINI_API_KEY=AI...        # for Gemini backend
export OPENAI_API_KEY=sk-...       # for OpenAI backend
```

## Usage

```bash
# Run a task (defaults to Claude backend)
nullius run "open Calculator and compute 123 * 456"

# Use a different backend
nullius run "open Notes and create a new note" --backend gemini

# Inspect the accessibility tree of the frontmost app
nullius inspect

# Take a screenshot
nullius screenshot -o screen.png

# More options
nullius run "..." --max-steps 30 --verbose --no-screenshot
```

The `--verbose` flag shows the raw UI tree and screenshot sizes at each step, which is useful for debugging why the agent can't find a button or is clicking the wrong spot.

## Supported actions

The LLM can return these action types:

| Action | What it does |
|---|---|
| `click_element` | Click a UI element by its accessibility label (preferred) |
| `click` | Click at x,y coordinates (fallback for unlabeled elements) |
| `type` | Type text, supports Unicode |
| `key` | Press a single key (enter, escape, etc.) |
| `hotkey` | Keyboard shortcut like cmd+c |
| `scroll` | Scroll up/down at a position |
| `open_app` | Activate an application by name |
| `done` | Signal task completion |

## Safety

Before executing actions that look destructive (delete, send, pay, quit, etc.), the agent pauses and asks for confirmation. Calculator buttons and similar safe contexts are whitelisted.

## Current limitations

- Accessibility coverage varies wildly across apps. Calculator works great, WeChat barely exposes any elements. When AX fails, screenshot-based coordinate clicking is less reliable.
- Screenshot coordinates can drift on Retina displays due to scaling.
- The agent has no memory across tasks -- each run starts fresh.
- No drag support in the LLM action schema yet (the mouse module supports it though).

## License

MIT
