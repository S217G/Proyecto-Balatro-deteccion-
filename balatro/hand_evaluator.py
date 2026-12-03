from dataclasses import dataclass
from itertools import combinations
from typing import Dict, List, Optional, Sequence, Tuple


HAND_SCORES = {
    "Escalera corrida": (100, 8),
    "Póker": (60, 7),
    "Full house": (40, 4),
    "Color": (35, 4),
    "Escalera": (30, 4),
    "Tercia": (30, 3),
    "Doble par": (20, 2),
    "Par": (10, 2),
    "Carta más alta": (5, 1),
}

HAND_RANKS = {name: rank for rank, name in enumerate(HAND_SCORES, start=1)}
RANK_VALUES = {
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
    "6": 6,
    "7": 7,
    "8": 8,
    "9": 9,
    "10": 10,
    "J": 11,
    "Q": 12,
    "K": 13,
    "As": 14,
}
RANK_CHIPS = {
    **{str(rank): rank for rank in range(2, 11)},
    "J": 10,
    "Q": 10,
    "K": 10,
    "As": 11,
}
SUITS = {"Corazon", "Diamante", "Pica", "Trebol", "Versatil"}


@dataclass(frozen=True)
class Card:
    label: str
    rank: str
    suit: str

    @property
    def rank_value(self) -> int:
        return RANK_VALUES[self.rank]

    @property
    def chips(self) -> int:
        return RANK_CHIPS[self.rank]


@dataclass(frozen=True)
class HandResult:
    name: str
    chips: int
    mult: int
    score: int
    cards: Tuple[str, ...]


def parse_card_label(label: str) -> Optional[Card]:
    """Parse model labels such as 'As_Corazon' into rank and suit."""
    parts = label.strip().split("_", 1)
    if len(parts) != 2:
        return None

    rank, suit = parts
    if rank not in RANK_VALUES or suit not in SUITS:
        return None
    return Card(label=label.strip(), rank=rank, suit=suit)


def cards_in_hand_area(
    detections: Sequence[Tuple[str, float, float]],
    frame_width: int,
    frame_height: int,
) -> List[str]:
    lower_cards = [item for item in detections if item[2] >= frame_height * 0.55]
    raised_cards = [item for item in detections if item[2] >= frame_height * 0.40]
    if not lower_cards:
        return [label for label, _, _ in raised_cards]

    left_edge = min(item[1] for item in lower_cards) - frame_width * 0.05
    right_edge = max(item[1] for item in lower_cards) + frame_width * 0.05
    return [
        label
        for label, center_x, center_y in detections
        if center_y >= frame_height * 0.55
        or (
            center_y >= frame_height * 0.40
            and left_edge <= center_x <= right_edge
        )
    ]


def _is_straight(cards: Sequence[Card]) -> bool:
    values = sorted({card.rank_value for card in cards})
    if len(values) != 5:
        return False
    return values[-1] - values[0] == 4 or values == [2, 3, 4, 5, 14]


def _classify(cards: Sequence[Card]) -> Optional[Tuple[str, Sequence[Card]]]:
    rank_counts: Dict[str, int] = {}
    for card in cards:
        rank_counts[card.rank] = rank_counts.get(card.rank, 0) + 1
    counts = sorted(rank_counts.values(), reverse=True)

    if len(cards) == 5:
        non_wild_suits = {card.suit for card in cards if card.suit != "Versatil"}
        is_flush = len(non_wild_suits) <= 1
        is_straight = _is_straight(cards)
        if is_flush and is_straight:
            return "Escalera corrida", cards
        if counts == [3, 2]:
            return "Full house", cards
        if is_flush:
            return "Color", cards
        if is_straight:
            return "Escalera", cards

    if len(cards) == 4 and counts == [4]:
        scoring_cards = [card for card in cards if rank_counts[card.rank] == 4]
        return "Póker", scoring_cards
    if len(cards) == 3 and counts == [3]:
        return "Tercia", cards
    if len(cards) == 4 and counts == [2, 2]:
        return "Doble par", cards
    if len(cards) == 2 and counts == [2]:
        return "Par", cards
    if len(cards) == 1:
        return "Carta más alta", cards
    return None


def best_hand(labels: Sequence[str]) -> Optional[HandResult]:
    cards = [card for label in labels if (card := parse_card_label(label)) is not None]
    best: Optional[HandResult] = None
    best_key = None

    for size in range(1, min(5, len(cards)) + 1):
        for selected in combinations(cards, size):
            classified = _classify(selected)
            if classified is None:
                continue

            name, scoring_cards = classified
            base_chips, mult = HAND_SCORES[name]
            chips = base_chips + sum(card.chips for card in scoring_cards)
            result = HandResult(
                name=name,
                chips=chips,
                mult=mult,
                score=chips * mult,
                cards=tuple(card.label for card in selected),
            )
            key = (result.score, HAND_RANKS[name], chips, result.cards)
            if best_key is None or key > best_key:
                best = result
                best_key = key

    return best
