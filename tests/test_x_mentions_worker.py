import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from scripts.interaction_memory import InteractionMemory
from scripts import x_mentions_worker as worker

class Fake:
    def __init__(self, token="test"):
        self.calls=[]
    def get(self,path,params=None):
        self.calls.append(path)
        if path.endswith("/mimboai"):
            return {"data":{"username":"MimboAI","id":"1"}}
        return {"data":[{"id":"123","author_id":"2","text":"@mimboai hi?","entities":{"mentions":[{"username":"mimboai"}]}}],"meta":{"result_count":1}}

class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.mem=InteractionMemory(Path(self.tmp.name)/"test.db")
    def tearDown(self):
        self.mem.close()
        self.tmp.cleanup()
    def test_identity_uses_public_lookup(self):
        f=Fake()
        self.assertEqual(worker.lookup_bot(f),"1")
        self.assertEqual(f.calls,["/users/by/username/mimboai"])
    def test_sample_no_queue(self):
        self.assertEqual(worker.sample(Fake(),self.mem,"1",20)["candidates"],1)
        self.assertEqual(self.mem.queue(),[])
    def test_check_only(self):
        with patch.object(worker,"XReadClient",Fake):
            worker.run("check","test",self.mem,20)
        self.assertEqual(self.mem.get("public_bot_id"),"1")
        self.assertEqual(self.mem.queue(),[])
    def test_watch_poll_then_sleep(self):
        with patch.object(worker,"XReadClient",Fake):
            with self.assertRaises(InterruptedError):
                worker.run("watch","test",self.mem,20,sleep=lambda _: (_ for _ in ()).throw(InterruptedError()))
        self.assertEqual(self.mem.queue(),[("123",)])
    def test_disabled_no_api(self):
        with patch.dict("os.environ",{"MIMBO_INTERACTIONS_MODE":"disabled"},clear=True), patch.object(worker,"XReadClient",side_effect=AssertionError):
            worker.main()
    def test_missing_volume(self):
        with patch.dict("os.environ",{"MIMBO_INTERACTIONS_MODE":"check"},clear=True):
            with self.assertRaisesRegex(ValueError,"volume"):
                worker.main()
    def test_missing_token(self):
        with self.assertRaises(ValueError):
            worker.run("watch","",self.mem,20)

if __name__ == "__main__":
    unittest.main()
