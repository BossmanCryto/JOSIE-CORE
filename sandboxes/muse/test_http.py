import os, threading, unittest, urllib.request
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, HTTPServer
from http_diagnosis import diagnose, names
from muse_check import check, NoRedirect

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_POST(self):
        self.server.count+=1
        self.rfile.read(int(self.headers['Content-Length']))
        self.send_response(self.server.code)
        self.send_header('Location','/redirect')
        self.send_header('Retry-After','30')
        self.end_headers()
        if self.server.code==403:
            self.wfile.write(b'To use free AI Gateway credit, add a credit card. PRIVATE')
    def do_GET(self):
        self.server.count+=1
        self.send_error(404)

class Tests(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(len(names),67)
        for code in range(100,600):
            self.assertEqual(diagnose(code)['category'],['Informational','Success','Redirection','Client error','Server error'][code//100-1])
        for code in [99,600,'403',None]:
            with self.assertRaises(ValueError): diagnose(code)
    def test_local_http(self):
        with HTTPServer(('127.0.0.1',0),Handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
                with patch('muse_check.URL','http://127.0.0.1:%d/'%server.server_port),patch.dict(os.environ,{'AI_GATEWAY_API_KEY':'local-test'},clear=True):
                    for code in [202,204,301,302,307,308,400,401,403,404,405,408,413,415,422,429,500,502,503,504]:
                        with self.subTest(code=code):
                            server.code,server.count=code,0
                            r=check(True,opener.open)
                            self.assertEqual(r['http_status'],code)
                            self.assertEqual(server.count,1)
                            self.assertNotEqual(r['status'],'passed')
                            self.assertNotIn('PRIVATE',str(r))
                            if code==403: self.assertIn('payment card',r['next_step'])
                            if code==429: self.assertEqual(r['retry_after_seconds'],30)
            finally:
                server.shutdown()
                thread.join()
