# TrekAndRides MCP Server

A Model Context Protocol (MCP) server for planning treks and outdoor adventures in India. Built with Python and FastMCP, it gives AI assistants like Claude the ability to plan treks, manage itineraries, track budgets, maintain packing lists, check weather forecasts, and suggest treks from a curated database.

---

## Features

**Trek Planning**
- Create and manage treks with destination, dates, difficulty level, altitude, and budget
- Build day-by-day itineraries with waypoints, elevations, and notes
- View a consolidated summary of any trek at a glance

**Budget Tracking**
- Log expenses across seven categories: transport, gear, food, permits, guide, accommodation, and other
- View a full budget summary with per-category subtotals, grand total, and remaining balance

**Packing Lists**
- Add gear items and track packed/unpacked status
- Prevent duplicates automatically

**Weather Forecasts**
- 7-day weather forecasts for any trek destination or standalone location
- Powered by Open-Meteo (free, no API key required)

**Trek Suggestions**
- Query a curated database of Indian treks filtered by region, difficulty, duration, or best month
- Get detailed information on any trek including altitude, estimated cost, and highlights

**Prompt Templates**
- `plan_my_trek` -- a single prompt that orchestrates trek creation, itinerary building, budget allocation, and packing list generation end-to-end

---

## Tools

| Tool | Description | Key Parameters |
|------|-------------|----------------|
| `create_trek` | Create a new trek | `name`, `destination`, `start_date`, `end_date`, `difficulty`, `altitude`, `budget` |
| `list_treks` | List all saved treks | -- |
| `view_trek` | View full details of a trek | `trek_id` |
| `add_activity` | Add a waypoint to the itinerary | `trek_id`, `day`, `time`, `title`, `location`, `elevation`, `notes` |
| `view_itinerary` | View itinerary, optionally filtered by day | `trek_id`, `day` |
| `add_expense` | Log an expense under a category | `trek_id`, `category`, `description`, `amount` |
| `view_budget` | View budget summary with category breakdowns | `trek_id` |
| `add_packing_item` | Add a gear item to the packing list | `trek_id`, `item` |
| `toggle_packed` | Toggle an item's packed status | `trek_id`, `item` |
| `view_packing_list` | View the packing list with status indicators | `trek_id` |
| `suggest_treks` | Search the trek database by filters | `near`, `difficulty`, `max_days`, `month` |
| `trek_details` | Get detailed info on a trek from the database | `trek_name` |
| `check_weather` | 7-day forecast for a trek's destination | `trek_id` |
| `check_weather_for_location` | 7-day forecast for any location | `location` |

---

## Quick Start

### Prerequisites

- Python 3.11+
- [Claude Code CLI](https://docs.anthropic.com/en/docs/claude-code) or [Claude Desktop](https://claude.ai/download)

### Installation

```bash
# Clone the repository
git clone https://github.com/<your-username>/trekNride-mcp.git
cd trekNride-mcp

# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install mcp requests
```

### Register with Claude Code

```bash
claude mcp add trek-server /path/to/trekNride-mcp/venv/bin/python /path/to/trekNride-mcp/server.py
```

Or add it manually to your Claude Desktop config (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "trek-server": {
      "command": "/path/to/trekNride-mcp/venv/bin/python",
      "args": ["/path/to/trekNride-mcp/server.py"]
    }
  }
}
```

### Usage

Once the server is registered, ask Claude naturally:

```
"Plan a 5-day trek to Kedarkantha starting December 15 with a budget of INR 12000"
```

```
"Suggest easy treks near Manali that I can do in October"
```

```
"Check the weather for Hampta Pass"
```

```
"Add trekking poles and a headlamp to my packing list"
```

---

## Architecture

MCP (Model Context Protocol) is an open standard that lets AI assistants call external tools in a structured way. This project implements an MCP **server** that exposes trek-planning tools over the **stdio transport** -- the AI client (Claude) launches the server as a subprocess and communicates via JSON-RPC over stdin/stdout.

```
User <--> Claude (MCP Client) <--> stdio <--> TrekAndRides Server (FastMCP)
                                                   |
                                          +--------+--------+
                                          |                 |
                                     treks.json      Open-Meteo API
                                   (local storage)   (weather data)
```

- **FastMCP** handles protocol negotiation, tool registration, and request routing. Each Python function decorated with `@mcp.tool()` becomes a callable tool.
- **Trek data** is persisted to a local `treks.json` file -- no database setup required.
- **Trek suggestions** are served from a curated `trek_database.json` containing popular Indian treks with metadata like region, altitude, best months, and estimated cost.
- **Weather forecasts** are fetched live from the [Open-Meteo API](https://open-meteo.com/), which is free and requires no API key. Location names are resolved to coordinates via Open-Meteo's geocoding endpoint.

---

## Project Structure

```
trekNride-mcp/
├── server.py             # MCP server -- all tools, prompts, and helpers
├── trek_database.json    # Curated database of Indian treks
├── treks.json            # Runtime storage for user-created treks (git-ignored)
├── venv/                 # Python virtual environment
└── .gitignore
```

---

## Tech Stack

- **Python 3.11+** -- core language
- **FastMCP** -- Model Context Protocol SDK for tool registration and transport
- **Open-Meteo API** -- free weather and geocoding (no API key needed)
- **JSON file storage** -- lightweight persistence with no external database

---

## License

This project is source-available for viewing and educational purposes only. All rights reserved.
See [LICENSE](LICENSE) for details.
