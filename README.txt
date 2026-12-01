# Go-Back-N Sliding Window Simulator

A command-line simulator for the Go-Back-N ARQ protocol, written in Python.

The sender transmits frames within a window; the receiver accepts only in-order frames and sends cumulative ACKs. Lost frames trigger a retransmission from the lost frame onward. You set the frame-loss probability and watch how the protocol recovers.

---

## Table of Contents

- [Features](#features)
- [Requirements](#requirements)
- [Project Structure](#project-structure)
- [Setup](#setup)
- [Usage](#usage)
- [Sample Output](#sample-output)
- [Demo Scenarios](#demo-scenarios)
- [Running the Tests](#running-the-tests)
- [How It Works](#how-it-works)
- [Specification Compliance](#specification-compliance)

---

## Features

- Step-by-step event output with configurable delay
- Cumulative ACK handling
- Safety cap for extreme loss rates
- Simulation core separated from display layer
- No runtime dependencies; `pytest` for tests only

## Requirements

- Python 3.8 or newer
- `pytest` (for the test suite only)

Check Python:

```bash
python3 --version
```

## Project Structure

```
gbn-simulator/
├── gbn_sim.py              # Simulator and CLI
├── README.txt
```

## Setup

```bash
git clone <your-repo-url> gbn-simulator
cd gbn-simulator
```

Optional virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .\.venv\Scripts\activate         # Windows PowerShell

pip install pytest                 # that's for tests only
```

## Usage

### Interactive

```bash
python3 gbn_sim.py
```

Prompts for window size, packet count, and loss probability.

### Command-line arguments

```bash
python3 gbn_sim.py -w <window> -n <packets> -p <loss_prob> [options]
```

| Flag | Description | Default |
|------|-------------|---------|
| `-w, --window-size` | Sender window size (>= 1) | prompted |
| `-n, --num-packets` | Total packets to send (>= 1) | prompted |
| `-p, --loss-prob` | Frame-loss probability [0.0, 1.0] | prompted |
| `-d, --delay` | Seconds between events | `0.45` |
| `-q, --quiet` | Summary only | off |

Examples:

```bash
python3 gbn_sim.py -w 4 -n 10 -p 0.2
python3 gbn_sim.py -w 4 -n 10 -p 0.2
python3 gbn_sim.py -w 4 -n 10 -p 0.2 -d 0 --quiet
```

## Sample Output

```
=== Starting Go-Back-N simulation ===
  Window size:           3
  Number of packets:     6
  Probability of loss:   0.3
  Delay between events:  0s

--- Round 1 | sender window: [1 .. 3] ---
→ Transmitting packet 1
→ Transmitting packet 2
  ✗ Packet 2 has been LOST
→ Transmitting packet 3
← ACK for packet 1 received by sender
⏱  Timeout on packet 2 — going back to 2

--- Round 2 | sender window: [2 .. 4] ---
→ Transmitting packet 2 (re-transmission #1)
→ Transmitting packet 3 (re-transmission #1)
→ Transmitting packet 4
← ACK for packet 2 received by sender
← ACK for packet 3 received by sender
← ACK for packet 4 received by sender

...

=== Simulation complete ===
  Rounds executed:         7
  Total transmissions:     19
  Total packets lost:      8
  Total re-transmissions:  13
```

## Demo Scenarios

### 1. Perfect channel

```bash
python3 gbn_sim.py -w 4 -n 10 -p 0.0 -d 0
```

Every packet delivered on first try. No losses, no re-transmissions, one round.

| Metric | Value |
-------
| Total transmissions | 10 |
| Total packets lost | 0 |
| Total re-transmissions | 0 |


### 2. Heavy loss (still succeeds)

```bash
python3 gbn_sim.py -w 4 -n 5 -p 0.7
```

Completes, but retransmission-to-transmission ratio is high.

## Running the Tests

From the project root:

```bash
pytest -v
```

Run one group:

```bash
pytest -v tests/test_gbn_sim.py::TestSuccessfulScenarios
pytest -v tests/test_gbn_sim.py -k "extreme_loss"
```


## Specification Compliance

### Input
| # | Requirement | Where |
|---|---|---|
| a.i | Window size | `-w` / prompt |
| a.ii | n packets, seq 1..n | `-n` / prompt |
| a.iii | Frame-loss probability | `-p` / prompt |

### Output
| # | Requirement | Where |
|---|---|---|
| b.i | Per-transmission message | `→ Transmitting packet i` |
| b.ii | Per-ACK message | `← ACK for packet i received by sender` |
| b.iii | Per-loss message | `✗ Packet i has been LOST` |
| b.iv | Total transmissions | Summary |
| b.v | Total packets lost | Summary |
| b.vi | Total re-transmissions | Summary |
