import http.client, http.server, json, os, pathlib, tempfile, threading, unittest
from unittest.mock import patch
from core import defaults
import task_queue
from local_studio import Handler, Studio

class TaskStudioHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=tempfile.TemporaryDirectory()
        cls.root=pathlib.Path(cls.t.name)
        cls.work=cls.root/"work";cls.work.mkdir()
        cls.env=patch.dict(os.environ,{"FRD_TASK_DB":str(cls.root/"tasks.sqlite3")})
        cls.env.start()
        cls.cfg={**defaults(),"roots":[str(cls.work)],"allow_jobs":True,"allow_local_agent":True}
        cls.conf=patch("task_queue.load",return_value=cls.cfg)
        cls.conf.start()
        cls.s=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
        Handler.port=cls.s.server_address[1]
        Handler.token="unit-session"
        Handler.studio=Studio()
        cls.thread=threading.Thread(target=cls.s.serve_forever,daemon=True)
        cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown();cls.s.server_close()
        cls.conf.stop();cls.env.stop();cls.t.cleanup()

    def request(self, method, path, body=None, *, token=True, origin=True):
        headers={"Host":f"127.0.0.1:{Handler.port}"}
        if token:headers["X-FRD-Session"]=Handler.token
        if method=="POST":
            headers["Content-Type"]="application/json"
            if origin:headers["Origin"]=f"http://127.0.0.1:{Handler.port}"
        conn=http.client.HTTPConnection("127.0.0.1",Handler.port,timeout=3)
        conn.request(method,path,json.dumps(body).encode() if body is not None else None,headers)
        rsp=conn.getresponse()
        status=rsp.status;value=json.loads(rsp.read());conn.close()
        return status,value

    def test_get_requires_session(self):
        code,_=self.request("GET","/api/tasks",token=False)
        self.assertEqual(code,403)

    def test_post_requires_origin(self):
        code,_=self.request("POST","/api/tasks/submit",
            {"kind":"recipe","recipe":"python_compile","workspace":str(self.work)},origin=False)
        self.assertEqual(code,403)

    def test_submit_and_fetch(self):
        code,payload=self.request("POST","/api/tasks/submit",
              {"kind":"recipe","recipe":"python_compile","workspace":str(self.work)})
        self.assertEqual(code,200,payload)
        task_id=payload["id"]
        code,listing=self.request("GET","/api/tasks")
        self.assertEqual(code,200)
        self.assertTrue(any(x["id"]==task_id for x in listing["tasks"]))
        self.assertEqual(task_queue.run_one()["state"],"succeeded")

    def test_cancel(self):
        code,payload=self.request("POST","/api/tasks/submit",
              {"kind":"recipe","recipe":"python_compile","workspace":str(self.work)})
        self.assertEqual(code,200,payload)
        code,res=self.request("POST","/api/tasks/cancel",{"id":payload["id"]})
        self.assertEqual(code,200,res)
        self.assertEqual(res["state"],"cancelled")

    def test_approve_reject_invalid_decision(self):
        code,res=self.request("POST","/api/tasks/approve",{"id":"none","grant":"yes"})
        self.assertEqual(code,400,res)

    def test_queue_interface_present(self):
        base=pathlib.Path(__file__).parent
        html=(base/"studio.html").read_text(encoding="utf-8")
        js=(base/"studio.js").read_text(encoding="utf-8")
        for marker in ("taskPrompt","queueAgent","taskList","refreshTasks"):
            self.assertIn(marker,html)
        self.assertIn("/api/tasks/approve",js)
        self.assertIn("document.createElement",js)

if __name__=="__main__":unittest.main(verbosity=2)
