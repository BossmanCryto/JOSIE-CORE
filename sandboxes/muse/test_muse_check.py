import unittest, os, json, io
from unittest.mock import patch, Mock
from muse_check import check, MODEL, NoRedirect
class Tests(unittest.TestCase):
    def test_no_approval(self):
        o=Mock(); self.assertEqual(check(False,o)['status'],'blocked'); o.assert_not_called()
    def test_no_key(self):
        with patch.dict(os.environ,{},clear=True):
            o=Mock(); self.assertEqual(check(True,o)['status'],'blocked'); o.assert_not_called()
    def result(self, model, answer, identifier='test'):
        payload={'model':model,'id':identifier,'choices':[{'message':{'content':answer}}]}
        o=Mock(return_value=io.BytesIO(json.dumps(payload).encode()))
        with patch.dict(os.environ,{'AI_GATEWAY_API_KEY':'test-only'},clear=True): r=check(True,o)
        self.assertEqual(o.call_count,1); return r
    def test_match(self): self.assertEqual(self.result(MODEL,'56')['status'],'passed')
    def test_mock_not_live(self):
        r=self.result(MODEL,'56'); self.assertEqual(r['execution_mode'],'simulated'); self.assertFalse(r['live_request_attempted'])
    def test_wrong_model(self): self.assertEqual(self.result('other','56')['status'],'unverified')
    def test_wrong_answer(self): self.assertEqual(self.result(MODEL,'57')['status'],'unverified')
    def test_missing_receipt(self): self.assertEqual(self.result(MODEL,'56',None)['status'],'unverified')

    def test_malformed_payloads(self):
        for payload in [None, [], 42, {'choices':[{'message':[]}]}]:
            with self.subTest(payload=payload), patch.dict(os.environ, {'AI_GATEWAY_API_KEY':'test-only'}, clear=True):
                o=Mock(return_value=io.BytesIO(json.dumps(payload).encode()))
                self.assertEqual(check(True,o)['status'],'failed')
                o.assert_called_once()
    def test_oversized_response(self):
        with patch.dict(os.environ, {'AI_GATEWAY_API_KEY':'test-only'}, clear=True):
            o=Mock(return_value=io.BytesIO(b' '*1000001))
            self.assertEqual(check(True,o)['status'],'failed')
    def test_invalid_id(self):
        self.assertEqual(self.result(MODEL,'56',123)['status'],'unverified')
    def test_redirect_blocked(self):
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,'',{},'https://example.com'))
    def test_no_retry_on_timeout(self):
        with patch.dict(os.environ, {'AI_GATEWAY_API_KEY':'test-only'}, clear=True):
            o=Mock(side_effect=TimeoutError())
            self.assertEqual(check(True,o)['status'],'failed')
            o.assert_called_once()
