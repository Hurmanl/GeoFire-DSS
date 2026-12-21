"""python -m unittest test_strateji • Kayıt oluşturmadan arşiv ve karar kurallarını sınar."""
import unittest

import pandas as pd

from arsiv import ROOT, read_tables
from strateji import ARAZOZ_2026, PERSONEL_2026, ornek_dagilim, aylik, bolgeler, eslestir, gecmis, karsilastir


class StratejiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        iller, _, cls.aylar, _ = read_tables()
        cls.hist = gecmis(iller)

    def test_arsiv(self):
        self.assertEqual(self.hist.ortalama.count(), 77)
        self.assertEqual(self.hist.ortalama.idxmax(), "Muğla")
        self.assertEqual(self.hist[self.hist.surekli].artis.idxmax(), "Kahramanmaraş")
        self.assertEqual(self.hist.loc["Kahramanmaraş","artis"], 112)
        self.assertEqual(self.hist.alan_artis.idxmax(), "Manisa")
        self.assertEqual(len(aylik(self.aylar, "İzmir")), 12)
        self.assertIsNone(aylik(self.aylar.iloc[0:0], "İzmir"))

    def test_ornek_plan(self):
        h = pd.read_csv(ROOT/"veri"/"ornek_an.csv")
        d = ornek_dagilim(h)
        self.assertEqual(set(d.index),set(self.hist.index))
        self.assertFalse(any(c.startswith("hazir_") for c in d))
        for tur, kapasite in [("arac",ARAZOZ_2026),("personel",PERSONEL_2026)]:
            self.assertEqual(d["ilk_"+tur].sum(), kapasite)
            self.assertEqual(d["onerilen_"+tur].sum(), kapasite)
            self.assertTrue((d["ilk_"+tur] != d["onerilen_"+tur]).any())
            grup, _, _ = bolgeler(self.hist.join(d),tur,ornek=True)
            self.assertEqual(len(grup),77)
            self.assertEqual(set(grup.grup),{0,1,2,3})
        with self.assertRaises(ValueError):
            ornek_dagilim(h.iloc[1:])

    def test_envanter(self):
        rows = [dict(il=il, merkez=il, plan_id=1, hazir_arac=None, hazir_personel=0,
                     ilk_arac=1, ilk_personel=1, onerilen_arac=3, onerilen_personel=4)
                for il in self.hist.index]
        d = eslestir(self.hist, rows)
        self.assertTrue(karsilastir(d, "arac").acik.isna().all())
        p = karsilastir(d, "personel")
        self.assertTrue((p.acik == 4).all() and (p.yeni_acik == 3).all())
        rows[0]["plan_id"] = 2
        with self.assertRaises(ValueError):
            eslestir(self.hist, rows)
        rows[0].update(plan_id=1, merkez="İlçe")
        with self.assertRaises(ValueError):
            eslestir(self.hist, rows)

    def test_medyana_gore_dort_bolge(self):
        data = pd.DataFrame(dict(ortalama=[100,90,5,2,None,5],hazir_arac=[0,8,1,7,3,None]))
        d,x,y = bolgeler(data, "arac")
        self.assertEqual(d.grup.tolist(), [0,1,2,3])
        self.assertEqual((x,y),(4,47.5))
        self.assertNotIn("grup",bolgeler(data.assign(hazir_arac=0),"arac")[0])


if __name__ == "__main__":
    unittest.main()
