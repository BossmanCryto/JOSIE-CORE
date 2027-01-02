import unittest, urllib.error, io, os, socket, ssl
from unittest.mock import Mock, patch
from muse_check import check

class Transport(unittest.TestCase):
    def run_error(self, error):
        op = Mock(side_effect=error)
        with patch.dict(os.environ,{'AI_GATEWAY_API_KEY':'local-example'},clear=True):
            result = check(True,op)
        op.assert_called_once()
        self.assertEqual(result['status'],'failed')
        self.assertNotIn('local-example',str(result))
        return result

    def test_causes(self):
        for err, prefix in [(socket.gaierror(),'DNS'),(ssl.SSLError(),'TLS'),(TimeoutError(),'Timeout'),(ConnectionError(),'Connection')]:
            self.assertTrue(self.run_error(urllib.error.URLError(err))['reason'].startswith(prefix))

    def test_retry_dates(self):
        for value, expected in [('Sun, 06 Nov 1994 08:49:37 GMT',0),('bad',None),('12',12)]:
            err=urllib.error.HTTPError('https://example.org',429,'',{'Retry-After':value},io.BytesIO())
            self.assertEqual(self.run_error(err).get('retry_after_seconds'),expected)

    def test_generic_forbidden(self):
        err=urllib.error.HTTPError('https://example.org',403,'',{},io.BytesIO(b'access denied'))
        self.assertNotIn('payment card',str(self.run_error(err)))

    def test_bad_configuration(self):
        op=Mock()
        with patch.dict(os.environ,{'AI_GATEWAY_API_KEY':'bad\nkey'},clear=True):
            self.assertEqual(check(True,op)['status'],'blocked')
        op.assert_not_called()
