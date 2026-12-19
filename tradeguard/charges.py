"""Round-trip charges at 2026 rates: brokerage, STT, exchange fee, SEBI fee, stamp duty, GST, DP charge."""

from __future__ import annotations

from dataclasses import dataclass

# per side unless noted. stt is (buy side, sell side) as a fraction of value.
RATES = {
    ("EQ", "CNC"): {"stt": (0.001, 0.001), "stamp": 0.00015, "brk": 0.0},
    ("EQ", "MIS"): {"stt": (0.0, 0.00025), "stamp": 0.00003, "brk": "min"},
    "FUT": {"stt": (0.0, 0.0005), "stamp": 0.00002, "brk": "min", "tx": {"NSE": 0.0000183, "BSE": 0.0}},
    "OPT": {"stt": (0.0, 0.0015), "stamp": 0.00003, "brk": 20.0, "tx": {"NSE": 0.0003553, "BSE": 0.000325}},
}
EQ_TX = {"NSE": 0.0000307, "BSE": 0.0000375}
DP_CHARGE = 15.34


@dataclass(frozen=True)
class Charges:
    brokerage: float
    stt: float
    exchange: float
    sebi: float
    stamp: float
    gst: float
    dp: float
    total: float
    breakeven_move: float  # per unit


def round_trip(segment: str, product: str, exchange: str, price: float, qty: int, lot: int) -> Charges:
    """qty is shares for EQ and lots for FUT/OPT. The estimate uses the entry price both ways."""
    units = qty * lot
    value = price * units
    both = value * 2
    if segment == "EQ":
        rate, tx = RATES[("EQ", "CNC" if product == "CNC" else "MIS")], EQ_TX[exchange]
    else:
        rate = RATES[segment]
        tx = rate["tx"][exchange]
    brk = 2 * min(20.0, value * 0.0003) if rate["brk"] == "min" else (40.0 if rate["brk"] == 20.0 else 0.0)
    stt = value * (rate["stt"][0] + rate["stt"][1])
    exch = both * tx
    sebi = both * 1e-6
    stamp = value * rate["stamp"]
    gst = 0.18 * (brk + exch + sebi)
    dp = DP_CHARGE if segment == "EQ" and product == "CNC" else 0.0
    total = brk + stt + exch + sebi + stamp + gst + dp
    return Charges(brk, stt, exch, sebi, stamp, gst, dp, total, total / units)
