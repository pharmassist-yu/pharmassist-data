"""Regression cases for drug-product mass and volume statements in KÜB section 2."""

import unittest

from kub_extract import parse_section2


class SectionTwoBasisTest(unittest.TestCase):
    def test_product_mass_is_not_an_active_ingredient(self):
        result = parse_section2(
            ["Etkin madde: 1 g ÖRNEK, 10 mg Alfa ve 1 mg Beta içerir."],
            "ÖRNEK krem",
        )
        self.assertEqual(result["per_basis"], "1 g")
        self.assertEqual(
            [(a["name_raw"], a["strength_value"]) for a in result["actives"]],
            [("Alfa", "10"), ("Beta", "1")],
        )

    def test_gel_preserves_the_source_equivalence_note(self):
        result = parse_section2(["Etkin madde: 1 g jelde;", "Alfa 23,2 mg (20 mg Beta eşdeğer)"])
        self.assertEqual(result["per_basis"], "1 g")
        self.assertEqual(len(result["actives"]), 1)
        self.assertEqual(result["actives"][0]["strength_value"], "23.2")
        self.assertEqual(result["actives"][0]["salt_or_equivalence_note"], "20 mg Beta eşdeğer")

    def test_solution_label_is_not_part_of_ingredient_name(self):
        result = parse_section2(["Etkin madde: Her 1 mL çözelti 1 mg Alfa içerir."])
        self.assertEqual(result["per_basis"], "1 ml")
        self.assertEqual([a["name_raw"] for a in result["actives"]], ["Alfa"])


if __name__ == "__main__":
    unittest.main()
