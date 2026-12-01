"""
Go-Back-N Sliding Window Protocol Simulator
"""

import argparse
import os
import random
import sys
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, Optional

if sys.stdout.isatty() and not os.environ.get("NO_COLOR"):
    CYAN, GREEN, RED, YELLOW = "\033[96m", "\033[92m", "\033[91m", "\033[93m"
    BOLD, DIM, RESET = "\033[1m", "\033[2m", "\033[0m"
else:
    CYAN = GREEN = RED = YELLOW = BOLD = DIM = RESET = ""

MAX_TRANSMISSIONS = 10_000  # safety cap vs. infinite loops when p_loss is huge


#result type 
@dataclass
class SimulationResult:
    """Return value of `simulate()`. Contains all metrics required by spec."""
    total_transmissions: int = 0
    total_lost: int = 0
    total_retransmissions: int = 0
    aborted: bool = False
    rounds: int = 0
    times_sent: Dict[int, int] = field(default_factory=dict)


#simulation core
def simulate(
    window_size: int,
    n: int,
    p_loss: float,
    rng: Optional[random.Random] = None,
    on_event: Optional[Callable[..., None]] = None,
) -> SimulationResult:
    """
    Run a Go-Back-N simulation. Just logic — no I/O and no sleeps.
    """
    if window_size < 1:
        raise ValueError("window_size must be >= 1")
    if n < 1:
        raise ValueError("n must be >= 1")
    if not (0.0 <= p_loss <= 1.0):
        raise ValueError("p_loss must be in [0.0, 1.0]")

    r = rng if rng is not None else random
    emit = on_event if on_event is not None else (lambda *a, **kw: None)

    result = SimulationResult(times_sent={i: 0 for i in range(1, n + 1)})

    base = 1        # oldest unacknowledged packet
    next_seq = 1    # next packet to send
    round_num = 0

    while base <= n:
        round_num += 1
        window_end = min(base + window_size - 1, n)
        emit("round_start", round=round_num, base=base, window_end=window_end)

        # 1) Sender transmits every unsent frame in its window
        transmissions_this_round = []  # list of (seq, was_lost)
        while next_seq < base + window_size and next_seq <= n:
            is_lost = r.random() < p_loss
            result.total_transmissions += 1
            result.times_sent[next_seq] += 1
            if result.times_sent[next_seq] > 1:
                result.total_retransmissions += 1

            emit(
                "transmit",
                packet=next_seq,
                retransmit_count=result.times_sent[next_seq] - 1,
            )

            if is_lost:
                result.total_lost += 1
                transmissions_this_round.append((next_seq, True))
                emit("lost", packet=next_seq)
            else:
                transmissions_this_round.append((next_seq, False))

            if result.total_transmissions > MAX_TRANSMISSIONS:
                result.aborted = True
                break
            next_seq += 1

        if result.aborted:
            break

        # 2) Receiver accepts in-order frames until the first loss
        first_lost_seq = None
        last_in_order = base - 1
        for seq, was_lost in transmissions_this_round:
            if was_lost:
                first_lost_seq = seq
                break
            last_in_order = seq

        # 3) ACKs — one message per newly acknowledged packet (cumulative)
        for ack_seq in range(base, last_in_order + 1):
            emit("ack", packet=ack_seq)

        # 4) Slide the window forward or timeout & go back
        if first_lost_seq is None:
            base = last_in_order + 1
        else:
            emit("timeout", packet=first_lost_seq)
            base = first_lost_seq
            next_seq = first_lost_seq

    result.rounds = round_num
    emit("done", result=result)
    return result


#CLI display layer
def make_cli_printer(delay: float) -> Callable[..., None]:
    """Build an `on_event` callback that prints formatted events and sleeps."""
    def printer(event: str, **kw) -> None:
        if event == "round_start":
            print(f"{DIM}--- Round {kw['round']} | sender window: "
                  f"[{kw['base']} .. {kw['window_end']}] ---{RESET}")
        elif event == "transmit":
            retag = ""
            if kw["retransmit_count"] > 0:
                retag = f" {DIM}(re-transmission #{kw['retransmit_count']}){RESET}"
            print(f"{CYAN}→ Transmitting packet {kw['packet']}{retag}{RESET}")
            time.sleep(delay)
        elif event == "lost":
            print(f"  {RED}✗ Packet {kw['packet']} has been LOST{RESET}")
            time.sleep(delay)
        elif event == "ack":
            print(f"{GREEN}← ACK for packet {kw['packet']} received by sender{RESET}")
            time.sleep(delay * 0.5)
        elif event == "timeout":
            print(f"{YELLOW}⏱  Timeout on packet {kw['packet']} — "
                  f"going back to {kw['packet']}{RESET}")
            time.sleep(delay)
        elif event == "done":
            pass  # summary printed by caller
    return printer


def print_header(window_size: int, n: int, p_loss: float, delay: float) -> None:
    print(f"\n{BOLD}=== Starting Go-Back-N simulation ==={RESET}")
    print(f"  Window size:           {window_size}")
    print(f"  Number of packets:     {n}")
    print(f"  Probability of loss:   {p_loss}")
    print(f"  Delay between events:  {delay}s")
    print()


def print_summary(result: SimulationResult) -> None:
    print()
    print(f"{BOLD}=== Simulation complete ==={RESET}")
    if result.aborted:
        print(f"{RED}Safety cap reached ({MAX_TRANSMISSIONS} transmissions). "
              f"Loss probability may be too high to ever terminate.{RESET}")
    print(f"  Rounds executed:         {result.rounds}")
    print(f"  Total transmissions:     {result.total_transmissions}")
    print(f"  Total packets lost:      {result.total_lost}")
    print(f"  Total re-transmissions:  {result.total_retransmissions}")


#input helpers
def prompt_int(prompt: str, min_val: int = 1) -> int:
    while True:
        try:
            val = int(input(prompt).strip())
            if val < min_val:
                print(f"  Value must be at least {min_val}. Try again.")
                continue
            return val
        except ValueError:
            print("  Please enter a valid integer.")


def prompt_float(prompt: str, min_val: float = 0.0, max_val: float = 1.0) -> float:
    while True:
        try:
            val = float(input(prompt).strip())
            if not (min_val <= val <= max_val):
                print(f"  Value must be between {min_val} and {max_val}. Try again.")
                continue
            return val
        except ValueError:
            print("  Please enter a valid number.")


#entry point
def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Go-Back-N Sliding Window Protocol Simulator")
    p.add_argument("-w", "--window-size", type=int, help="Sender window size")
    p.add_argument("-n", "--num-packets", type=int, help="Total number of packets to send")
    p.add_argument("-p", "--loss-prob", type=float, help="Probability of frame loss (0.0 - 1.0)")
    p.add_argument("-d", "--delay", type=float, default=0.45,
                   help="Delay between events in seconds (default: 0.45)")
    p.add_argument("-s", "--seed", type=int, help="Random seed for reproducible runs")
    p.add_argument("-q", "--quiet", action="store_true",
                   help="Suppress per-event output; print only the summary")
    return p.parse_args()


def main() -> None:
    args = parse_args()

    print(f"{BOLD}Go-Back-N Sliding Window Simulator{RESET}\n")

    window_size = args.window_size if args.window_size is not None else prompt_int("  Window size: ")
    n           = args.num_packets if args.num_packets is not None else prompt_int("  Number of packets (n): ")
    p_loss      = args.loss_prob   if args.loss_prob   is not None else prompt_float("  Probability of frame loss (0.0 - 1.0): ")

    if window_size > n:
        print(f"  {YELLOW}Note: window size ({window_size}) > n ({n}); "
              f"everything fits in one window.{RESET}")

    rng = random.Random(args.seed) if args.seed is not None else random.Random()
    printer = None if args.quiet else make_cli_printer(args.delay)

    if not args.quiet:
        print_header(window_size, n, p_loss, args.delay)

    result = simulate(window_size, n, p_loss, rng=rng, on_event=printer)
    print_summary(result)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nSimulation interrupted.")
        sys.exit(0)
