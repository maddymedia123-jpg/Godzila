import math
import time
import threading
from collections import deque
from typing import Deque, Dict, Iterable, Sequence, Tuple


class MicroImbalanceEngine:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._history: Dict[str, Deque[Tuple[float, float, float, float]]] = {}
        self._retention_seconds = 310.0

    @staticmethod
    def _top_levels(
        raw_levels: Iterable[Sequence[object]],
    ) -> list[Tuple[float, float]]:
        levels: list[Tuple[float, float]] = []
        for level in raw_levels:
            if len(level) < 2:
                continue
            try:
                price = float(level[0])
                volume = float(level[1])
            except (TypeError, ValueError):
                continue
            if price > 0.0 and volume > 0.0:
                levels.append((price, volume))
            if len(levels) == 5:
                break
        return levels

    @staticmethod
    def _tick_imbalance(
        raw_bids: Iterable[Sequence[object]],
        raw_asks: Iterable[Sequence[object]],
        decay_lambda: float,
    ) -> float:
        bids = MicroImbalanceEngine._top_levels(raw_bids[:5])
        asks = MicroImbalanceEngine._top_levels(raw_asks[:5])
        bid_levels = bids[:5]
        ask_levels = asks[:5]

        bid_volume = sum(
            math.exp(-decay_lambda * k) * volume
            for k, (_, volume) in enumerate(bid_levels)
        )
        ask_volume = sum(
            math.exp(-decay_lambda * k) * volume
            for k, (_, volume) in enumerate(ask_levels)
        )
        denominator = bid_volume + ask_volume
        if denominator <= 0.0:
            return 0.0
        return (bid_volume - ask_volume) / denominator

    def on_depth_update(
        self,
        symbol: str,
        raw_bids: Sequence[Sequence[object]],
        raw_asks: Sequence[Sequence[object]],
        mid_price: float,
        timestamp: float,
    ) -> None:
        symbol = symbol.upper()
        try:
            now = float(timestamp)
            mid = float(mid_price)
        except (TypeError, ValueError):
            return

        i_1m = self._tick_imbalance(raw_bids, raw_asks, 0.45)
        i_5m = self._tick_imbalance(raw_bids, raw_asks, 0.15)

        with self._lock:
            history = self._history.setdefault(symbol, deque())
            history.append((now, i_1m, i_5m, mid))
            cutoff = now - self._retention_seconds
            retained = sorted(
                (record for record in history if record[0] >= cutoff),
                key=lambda record: record[0],
            )
            history.clear()
            history.extend(retained)

    @staticmethod
    def _duration_weighted_mean(
        records: Sequence[Tuple[float, float]],
        now: float,
    ) -> Tuple[float, float, float]:
        if not records:
            return 0.0, 0.0, 0.0

        weighted_sum = 0.0
        total_duration = 0.0

        for index, (timestamp, imbalance) in enumerate(records):
            if index + 1 < len(records):
                duration = min(records[index + 1][0] - timestamp, 2.0)
            else:
                duration = min(now - timestamp, 2.0)
            duration = max(duration, 0.0)
            weighted_sum += imbalance * duration
            total_duration += duration

        mean = weighted_sum / total_duration if total_duration > 0.0 else 0.0
        return mean, total_duration, 0.0

    def _profile_snapshot(
        self,
        history: Sequence[Tuple[float, float, float, float]],
        window_seconds: float,
        theta: float,
        imbalance_index: int,
        now: float,
    ) -> dict:
        window_records = [
            (
                timestamp,
                (i_1m, i_5m, mid_price)[imbalance_index - 1],
            )
            for timestamp, i_1m, i_5m, mid_price in history
            if now - window_seconds <= timestamp <= now
        ]
        if not window_records:
            window_records = []

        duration_records = window_records
        weighted_mean, total_duration, signed_duration = self._duration_weighted_mean(
            duration_records,
            now,
        )

        positive_duration = 0.0
        negative_duration = 0.0
        for index, (timestamp, imbalance) in enumerate(window_records):
            if index + 1 < len(window_records):
                duration = min(
                    window_records[index + 1][0] - timestamp,
                    2.0,
                )
            else:
                duration = min(now - timestamp, 2.0)
            duration = max(duration, 0.0)
            if imbalance > theta:
                positive_duration += duration
            if imbalance < -theta:
                negative_duration += duration

        persistence = (
            (positive_duration - negative_duration) / total_duration
            if total_duration > 0.0
            else 0.0
        )

        midpoint = now - (window_seconds / 2.0)
        first_half = [
            (timestamp, imbalance)
            for timestamp, imbalance in window_records
            if timestamp < midpoint
        ]
        second_half = [
            (timestamp, imbalance)
            for timestamp, imbalance in window_records
            if timestamp >= midpoint
        ]
        first_mean, _, _ = self._duration_weighted_mean(first_half, midpoint)
        second_mean, _, _ = self._duration_weighted_mean(
            second_half,
            now,
        )
        shift = second_mean - first_mean

        clipped_shift = max(-1.0, min(1.0, shift))
        score = (
            0.45 * weighted_mean
            + 0.35 * persistence
            + 0.20 * clipped_shift
        )

        if score >= 0.30 and persistence >= 0.50:
            regime = "BULLISH PRESSURE"
        elif score <= -0.30 and persistence <= -0.50:
            regime = "BEARISH PRESSURE"
        elif abs(weighted_mean) < 0.15 and abs(shift) >= 0.45:
            regime = "INTRA-BAR REVERSAL"
        else:
            regime = "NEUTRAL / CHOP"

        if window_records:
            earliest_timestamp = window_records[0][0]
            coverage = min(
                100.0,
                max(0.0, (now - earliest_timestamp) / window_seconds * 100.0),
            )
        else:
            coverage = 0.0

        return {
            "S_T": score,
            "I_bar": weighted_mean,
            "Pi_T": persistence,
            "dI_T": shift,
            "regime": regime,
            "sample_count": len(window_records),
            "window_coverage_pct": coverage,
        }

    def get_micro_snapshot(self, symbol: str) -> dict:
        symbol = symbol.upper()
        now = time.time()

        with self._lock:
            history = self._history.setdefault(symbol, deque())
            cutoff = now - self._retention_seconds
            retained = sorted(
                (record for record in history if record[0] >= cutoff),
                key=lambda record: record[0],
            )
            history.clear()
            history.extend(retained)
            history_copy = list(history)

        rolling_history = [
            {
                "timestamp": timestamp,
                "I_1m": i_1m,
                "I_5m": i_5m,
                "mid_price": mid_price,
            }
            for timestamp, i_1m, i_5m, mid_price in history_copy[-60:]
        ]

        snapshot = {
            "1m": self._profile_snapshot(
                history_copy,
                60.0,
                0.20,
                1,
                now,
            ),
            "5m": self._profile_snapshot(
                history_copy,
                300.0,
                0.15,
                2,
                now,
            ),
            "history": rolling_history,
        }
        return snapshot
