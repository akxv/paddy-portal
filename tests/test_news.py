import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paddy.news import score

CASES = [
    ("India lifts ban on non-basmati white rice exports", "export_curb", 1), ("India imposes 20% duty on parboiled rice exports", "export_curb", -1),
    ("Government rules out ban on rice exports", "export_curb", 1), ("India bans exports of non-basmati white rice", "export_curb", -1),
    ("India eases rice export curbs, removes floor price", "export_curb", 1), ("Rice millers demand removal of export duty", "export_curb", 1),
    ("Cabinet approves hike in paddy MSP to Rs 2,441 per quintal", "support", 1), ("Paddy procurement stalled in Gondia as mills refuse lifting", "procurement", -1),
    ("India's rice exports hit record high in 2025-26", "export_demand", 1), ("Basmati exporters seek relief as Iran shipments halt", "export_demand", -1),
    ("IMD forecasts above-normal monsoon in 2027", "monsoon_good", -1), ("El Nino likely to persist through winter, says NOAA", "enso", 1),
    ("La Nina conditions to develop, says IMD", "enso", -1), ("Kharif rice output seen falling 7% on weak monsoon", "crop_down", 1),
    ("Paddy prices fall below MSP in Chhattisgarh mandis", "support", -1), ("Unseasonal rain damages paddy crop in Vidarbha", "crop_down", 1),
    ("FCI to sell rice in open market", "stocks", -1), ("Rice stocks at FCI hit record high", "stocks", -1),
    ("Record rice harvest expected as sowing rises", "crop_up", -1), ("Thai rice prices drop to 3-year low", "world_price", -1),
    ("Rice export prices ease as rupee weakens", "world_price", -1), ("Vietnam rice prices climb on Philippine demand", "world_price", 1),
    ("Paddy prices rise in Telangana markets", "price", 1), ("Monsoon deficit widens to 14%, kharif sowing hit", "monsoon_bad", 1),
    ("धान खरेदी केंद्रे बंद, शेतकरी अडचणीत", "procurement", -1), ("धानाला बोनस जाहीर", "support", 1),
    ("Rupee closes at 95 against dollar; rice trade quiet", "other", 0), ("Urea shortage hits farmers ahead of rabi", "input_cost", 1),
]


class News(unittest.TestCase):
    def test_cases(self):
        bad = []
        for t, topic, d in CASES:
            r = score(t)
            if not r or r["topic"] != topic or r["dir"] != d:
                bad.append((t, topic, d, r and (r["topic"], r["dir"], r["why"])))
        self.assertEqual(bad, [])

    def test_noise(self):
        for t in ("How to cook fried rice", "Anne Rice novel returns", "Stocks to buy today: Reliance"):
            self.assertIsNone(score(t))


if __name__ == "__main__":
    unittest.main()
