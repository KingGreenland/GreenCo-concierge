import hashlib,json,os,tempfile,threading,unittest
from http.client import HTTPConnection
from .server import App,Handler,Store,ThreadingHTTPServer

class Fake:
    key="test"
    def complete(self,messages):self.messages=messages;return "Test reply."
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.env={"CHAT_ENABLED":"true","CHAT_COOKIE_SECURE":"false"}
        self.app=App(self.env);self.app.store=Store(os.path.join(self.tmp.name,"chat.db"));self.app.provider=Fake()
        self.http=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.http.app=self.app
        self.thread=threading.Thread(target=self.http.serve_forever,daemon=True);self.thread.start()
        self.c=HTTPConnection("127.0.0.1",self.http.server_port);self.c.request("GET","/chat");r=self.c.getresponse();r.read();self.cookie=r.getheader("Set-Cookie").split(";",1)[0]
    def tearDown(self):
        self.c.close();self.http.shutdown();self.http.server_close();self.thread.join();self.tmp.cleanup()
    def post(self,path,data,origin="http://127.0.0.1"):
        self.c.request("POST",path,json.dumps(data),{"Cookie":self.cookie,"Origin":origin,"Host":"127.0.0.1","Content-Type":"application/json"})
        r=self.c.getresponse();return r.status,json.loads(r.read() or b"{}")
    def digest(self):return hashlib.sha256(self.cookie.split("=",1)[1].encode()).hexdigest()
    def test_session_token_is_not_stored(self):
        self.assertEqual(len(self.cookie.split("=",1)[1]),43);self.assertEqual(self.app.store.history(self.digest()),[])
    def test_message_round_trip_and_storage(self):
        status,data=self.post("/api/chat",{"message":"hello"});self.assertEqual(status,200);self.assertEqual(data["reply"],"Test reply.")
        self.assertEqual([x["role"] for x in self.app.store.history(self.digest())],["user","assistant"])
        self.assertEqual(self.app.provider.messages[0]["role"],"system")
    def test_cross_origin_rejected(self):self.assertEqual(self.post("/api/chat",{"message":"x"},"https://bad.example")[0],403)
    def test_disabled_fails_closed(self):
        self.env["CHAT_ENABLED"]="false";status,data=self.post("/api/chat",{"message":"x"});self.assertEqual(status,503);self.assertIn("disabled",data["error"])
    def test_clear_current_session(self):
        self.post("/api/chat",{"message":"x"});status,data=self.post("/api/chat/clear",{});self.assertEqual(status,200);self.assertTrue(data["cleared"]);self.assertEqual(self.app.store.history(self.digest()),[])
    def test_health_status(self):
        self.c.request("GET","/health");r=self.c.getresponse();self.assertTrue(json.loads(r.read())["ok"])
    def test_provider_requires_https(self):
        from .server import Provider,ChatError
        p=Provider({"CHAT_PROVIDER_URL":"http://bad","CHAT_PROVIDER_KEY":"x"})
        with self.assertRaises(ChatError):p.complete([])
if __name__=="__main__":unittest.main()
