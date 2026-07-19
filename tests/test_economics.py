import unittest

from trendi_product_finder.economics import EconomicsInputs, calculate_product_economics


class EconomicsTests(unittest.TestCase):
    def test_calculate_product_economics(self) -> None:
        result = calculate_product_economics(
            EconomicsInputs(
                landed_cost=10.0,
                packaging_cost=1.0,
                shipping_cost=3.0,
                other_costs=1.0,
                platform_fee_pct=10.0,
                ad_spend_pct=5.0,
                target_margin_pct=40.0,
                selling_price=29.99,
            )
        )

        self.assertEqual(result.total_unit_cost, 15.0)
        self.assertAlmostEqual(result.platform_fee_amount or 0.0, 3.0, places=2)
        self.assertAlmostEqual(result.ad_spend_amount or 0.0, 1.5, places=2)
        self.assertAlmostEqual(result.gross_profit or 0.0, 10.49, places=2)
        self.assertGreater(result.gross_margin_pct or 0.0, 0.0)


if __name__ == "__main__":
    unittest.main()
