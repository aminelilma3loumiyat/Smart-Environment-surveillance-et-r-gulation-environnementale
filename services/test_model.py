import unittest, json
from model import parse_measurement, level, ventilation
class RulesTest(unittest.TestCase):
 def test_parse(self): self.assertEqual(parse_measurement(json.dumps({'room_id':'LAB','timestamp':'now','temperature':22,'humidity':50,'co2':700}))['room_id'],'LAB')
 def test_reject_bad_range(self):
  with self.assertRaises(ValueError): parse_measurement(json.dumps({'room_id':'LAB','timestamp':'now','temperature':222,'humidity':50,'co2':700}))
 def test_levels(self): self.assertEqual(level({'temperature':22,'humidity':50,'co2':700}),'normal'); self.assertEqual(level({'temperature':22,'humidity':50,'co2':1900}),'critique')
 def test_hysteresis(self): self.assertTrue(ventilation(False,1000)); self.assertTrue(ventilation(True,900)); self.assertFalse(ventilation(True,800))
if __name__=='__main__': unittest.main()
