import unittest
from rank import rank

class Tests(unittest.TestCase):
    def test_gate(self):
        self.assertEqual(rank([{"fingerprint":"a","rights_status":"unknown"}]),[])
    def test_rank(self):
        a=dict(fingerprint="a",rights_status="verified",rights_reference="owner-record",editorial_qa="pass",velocity_pct=.8,acceleration_pct=.5,audience_fit=1,hook_quality=1,originality=1)
        b=dict(a,fingerprint="b",velocity_pct=.1)
        self.assertEqual([x["fingerprint"] for x in rank([b,a,a])],["a","b"])
    def test_missing(self):
        self.assertEqual(rank([dict(fingerprint="a",rights_status="verified",rights_reference="x",editorial_qa="pass",audience_fit=1)]),[])

if __name__ == "__main__":
    unittest.main()
