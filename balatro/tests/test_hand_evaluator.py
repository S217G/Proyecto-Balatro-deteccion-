import unittest

from balatro.hand_evaluator import best_hand, cards_in_hand_area, parse_card_label


class HandEvaluatorTests(unittest.TestCase):
    def test_parses_combined_rank_and_suit_label(self):
        card = parse_card_label("As_Corazon")

        self.assertIsNotNone(card)
        self.assertEqual((card.rank, card.suit, card.chips), ("As", "Corazon", 11))
        self.assertIsNone(parse_card_label("Carta_Volteada"))

    def test_scores_straight_flush_using_level_one_values(self):
        hand = best_hand([
            "10_Corazon",
            "J_Corazon",
            "Q_Corazon",
            "K_Corazon",
            "As_Corazon",
        ])

        self.assertEqual(hand.name, "Escalera corrida")
        self.assertEqual((hand.chips, hand.mult, hand.score), (151, 8, 1208))

    def test_selects_highest_scoring_combination_from_extra_cards(self):
        hand = best_hand([
            "2_Corazon",
            "2_Diamante",
            "2_Pica",
            "2_Trebol",
            "As_Corazon",
        ])

        self.assertEqual(hand.name, "Póker")
        self.assertEqual((hand.chips, hand.mult, hand.score), (68, 7, 476))
        self.assertEqual(len(hand.cards), 4)

    def test_scores_full_house_and_ace_low_straight(self):
        full_house = best_hand([
            "2_Corazon",
            "2_Diamante",
            "2_Trebol",
            "3_Corazon",
            "3_Pica",
        ])
        wheel = best_hand([
            "As_Corazon",
            "2_Diamante",
            "3_Pica",
            "4_Trebol",
            "5_Corazon",
        ])

        self.assertEqual((full_house.name, full_house.score), ("Full house", 208))
        self.assertEqual((wheel.name, wheel.score), ("Escalera", 220))

    def test_ignores_non_playing_card_classes(self):
        self.assertIsNone(best_hand(["Carta_Volteada", "Carta_Piedra"]))

    def test_includes_a_raised_card_aligned_with_the_hand(self):
        labels = cards_in_hand_area(
            [
                ("Q_Trebol", 500, 600),
                ("10_Diamante", 600, 600),
                ("7_Pica", 700, 600),
                ("6_Trebol", 870, 600),
                ("5_Trebol", 970, 600),
                ("3_Trebol", 1070, 600),
                ("3_Diamante", 1170, 600),
                ("J_Trebol", 900, 350),
                ("K_Corazon", 900, 150),
            ],
            frame_width=1536,
            frame_height=768,
        )

        self.assertIn("J_Trebol", labels)
        self.assertNotIn("K_Corazon", labels)
        self.assertEqual(best_hand(labels).name, "Color")


if __name__ == "__main__":
    unittest.main()
