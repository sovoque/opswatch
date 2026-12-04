import unittest
from opswatch import analyze,timestamp

NOW=timestamp('2026-01-10T00:00:00Z')
def ev(i,t,at='2026-01-01T00:00:00Z'):
    return {'id':str(i),'order':'A','type':t,'at':at}
def codes(events,**kwargs):
    return [i['code'] for i in analyze(events,NOW,**kwargs)['issues']]

class Tests(unittest.TestCase):
    def test_shipping_overdue(self):
        self.assertEqual(codes([ev(1,'paid')]),['shipping_overdue'])
    def test_delivery_overdue(self):
        self.assertEqual(codes([ev(1,'paid'),ev(2,'shipped')]),['delivery_overdue'])
    def test_refund_closes_order(self):
        self.assertEqual(codes([ev(1,'paid'),ev(2,'refunded')]),[])
    def test_duplicate_delivery(self):
        e=ev(1,'paid')
        self.assertEqual(analyze([e,e],NOW),analyze([e],NOW))
    def test_conflicting_id(self):
        with self.assertRaises(ValueError): codes([ev(1,'paid'),ev(1,'shipped')])
    def test_out_of_order_replay(self):
        a=[ev(1,'paid'),ev(2,'shipped'),ev(3,'delivered')]
        self.assertEqual(codes(a),codes(list(reversed(a))))
        self.assertEqual(codes(a),[])
    def test_delivery_without_shipment(self):
        self.assertIn('delivery_without_shipment',codes([ev(1,'paid'),ev(2,'delivered')]))
    def test_future_event_not_visible(self):
        self.assertEqual(codes([ev(1,'paid'),ev(2,'refunded','2026-01-11T00:00:00Z')]),['shipping_overdue'])
    def test_timezone_and_boundary(self):
        self.assertEqual(codes([ev(1,'paid','2026-01-07T01:00:00+01:00')]),[])
        with self.assertRaises(ValueError): codes([ev(1,'paid','2026-01-01T00:00:00')])
    def test_after_refund(self):
        self.assertIn('fulfilment_after_refund',codes([ev(1,'paid'),ev(2,'refunded'),ev(3,'shipped','2026-01-02T00:00:00Z')]))
