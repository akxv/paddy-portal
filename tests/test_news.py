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
    # real headlines, November and December 2026
    ("India considers rice export duties as domestic prices rise, sources say", "export_curb", -1), ("India mulls non-basmati rice export duty and MEP to cool prices", "export_curb", -1),
    ("India weighs rice export duty to curb prices", "export_curb", -1), ("Rice prices surge despite record government stocks as southern varieties nearly double", "price", 1),
    ("Rice Prices Rise 12.5% Despite India's Record Foodgrain Stocks", "price", 1), ("Global rice prices hit two-year high amid production concerns", "world_price", 1),
    ("US rice futures hit 18-year high as analysts warn of greater weather risks to South-east Asia's rice supply", "world_price", 1), ("Rice Prices Ease on CBOT, India and Vietnam FOB Steady, 29 Dec 2026", "world_price", -1),
    ("Soybean, paddy prices jump over 20% above MSP as kharif output falls", "crop_down", 1), ("Delays at Paddy Procurement Centres Causes Distress Selling", "support", -1),
    ("TN: 603 mills suspend paddy procurement, seek govt help over mounting losses", "procurement", -1), ("Assam Paddy Procurement Delays Leave Farmers Struggling Despite Higher MSP", "procurement", -1),
    ("Agristack glitches stall paddy procurement; farmers seek extension beyond December 31", "procurement", -1), ("Punjab procures 194 lakh tonnes of paddy, exceeds Centre's target by 7.7 per cent", "procurement", 1),
    ("CAG audit exposes flaws in Supplyco's paddy procurement monitoring; flags shortage of paddy in mills", "other", 0), ("Rice Price India FOB, 25 Nov 2026: EUR 0.77/kg", "other", 0),
    ("Paddy Farmers Bonus: धान उत्पादक शेतकऱ्यांना बोनस देण्याची घोषणा, पण मार्चपर्यंत प्रतीक्षा करावी लागणार", "support", 1), ("Paddy Procurement Issue: तुमसरमध्ये अनेक केंद्रांवर मर्यादेअभावी धान खरेदी ठप्प", "procurement", -1),
    ("Dhaan Bonus : बोनस कागदावरच, धान उत्पादक वाऱ्यावर; जाड्या धानाला एमएसपीपेक्षा कमी दर", "support", -1), ("Foodgrain Production Decline: अन्नधान्य उत्पादनात ४६ टक्के घट", "crop_down", 1),
    ("Indias rice stocks remain threefold higher than buffer norm,but weaker crop raises replenishment concerns", "crop_down", 1), ("India-US trade deal: Dairy, rice, wheat, sugar protected; Indian farm exports get zero-duty access", "other", 0),
    ("Explainer: How shrinking rabi acreage can impact food prices & farm yields of rice", "crop_down", 1), ("Kharif foodgrain production projected to fall 6% in 2026-27; 23 Tamil Nadu districts face rainfall deficit", "crop_down", 1),
    ("Rising Domestic Rice Prices May Trigger Export Duties Or Restrictions: IREF", "export_curb", -1), ("With procurement being slow, farmers sell paddy at lower prices", "procurement", -1),
    ("El Nino may weaken by mid-2027, La Nina raises hopes for India's monsoon", "monsoon_good", -1), ("El Niño conditions to persist till May 2027, India likely to get normal or above-normal monsoon: IMD", "monsoon_good", -1),
    ("Limited kharif procurement raises concerns over food price buffer", "other", 0), ("Urea prices rise as Gulf supplies tighten", "input_cost", 1),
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
        for t in ("How to cook fried rice", "Anne Rice novel returns", "Stocks to buy today: Reliance", "Shriram Foods FY24 revenue halved after rice export curbs"):
            self.assertIsNone(score(t))

    def test_weak_or_foreign(self):
        for t in ("Aman paddy procurement begins in Jhalakathi", "Rain may return to Chennai after prolonged dry spell; IMD forecasts showers on Tuesday"):
            self.assertLess(abs(score(t)["s"]), .35)
        self.assertGreaterEqual(score("El Niño 2026 Year-Ender: How it impacted the weather in India this year and what lies ahead in 2027")["dir"], 0)


if __name__ == "__main__":
    unittest.main()
