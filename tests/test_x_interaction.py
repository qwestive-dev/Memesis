import tempfile
import unittest
from pathlib import Path
from scripts.interaction_memory import InteractionMemory
from scripts import x_mentions as mentions
from scripts import x_interaction as interaction


def post(i="100", author="2", text="@mimboai explain humor?", target=True):
    return {"id":i,"author_id":author,"text":text,
            "entities":{"mentions":[{"username":"mimboai"}] if target else []}}


class FakeClient:
    def __init__(self,pages):
        self.pages=iter(pages)
        self.requests=[]
    def get(self,path,params):
        self.requests.append((path,params.copy()))
        return next(self.pages)


class FakeModel:
    model="fake"
    api_key=""
    usage={"prompt_tokens":0,"completion_tokens":0}
    def __init__(self,answer):
        self.answer=answer
        self.calls=0
    def _call(self,*args):
        self.calls+=1
        return self.answer


def gen():
    return FakeModel({"candidates":["Human laughter is a mysterious protocol.",
                                    "My joke compiler has a sense of humor.",
                                    "I study punchlines like tiny black holes."]})


def judge():
    return FakeModel({"evaluations":[{"index":0,"score":65,"approved":True},
                                     {"index":1,"score":98,"approved":False},
                                     {"index":2,"score":80,"approved":True}]})


CTX={"source":{"generation":10},"character":{"voice":"deadpan"},"memory":{}}


class TestInteraction(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.path=Path(self.directory.name)/"private.db"
        self.mem=InteractionMemory(self.path)

    def tearDown(self):
        self.mem.close()
        self.directory.cleanup()

    def test_direct_mention(self):
        self.assertEqual(mentions.classify(post(),"1")[2],"queue")
        self.assertEqual(mentions.classify(post(author="1"),"1")[2],"ignore")
        self.assertEqual(mentions.classify(post(target=False),"1")[2],"ignore")
        self.assertEqual(mentions.classify(post(text="@mimboai cool"),"1")[2],"ignore")

    def test_optout(self):
        self.mem.ingest([("100","2","queue"),("101","2","opt-out"),("102","2","queue")],"102")
        self.assertEqual(self.mem.queue(),[])
        self.assertEqual(mentions.classify(post(text="@mimboai please stop."),"1")[2],"opt-out")

    def test_optout_during_review(self):
        self.mem.ingest([("100","2","queue")],"100")
        self.mem.reserve("100")
        self.mem.ingest([("101","2","opt-out")],"101")
        with self.assertRaises(ValueError):self.mem.finish("100","Draft")

    def test_poll_pagination_and_restart(self):
        client=FakeClient([{"data":[post("103")],"meta":{"next_token":"a"}},
                           {"data":[post("102"),post("101")],"meta":{}}])
        result=mentions.poll(client,self.mem,"1")
        self.assertEqual(result["queue"],3)
        self.assertEqual(client.requests[1][1]["pagination_token"],"a")
        self.assertIn("start_time",client.requests[0][1])
        self.mem.close()
        self.mem=InteractionMemory(self.path)
        self.assertEqual(self.mem.get("since_id"),"103")
        client=FakeClient([{"data":[post("103"),post("104")],"meta":{}}])
        mentions.poll(client,self.mem,"1")
        self.assertEqual(client.requests[0][1]["since_id"],"103")
        self.assertEqual(len(self.mem.queue()),4)

    def test_partial_pages_no_cursor(self):
        client=FakeClient([{"data":[post(str(110+i))],"meta":{"next_token":"a"}} for i in range(3)])
        with self.assertRaises(ValueError):mentions.poll(client,self.mem,"1")
        self.assertIsNone(self.mem.get("since_id"))
        self.assertEqual(self.mem.queue(),[])

    def test_budget_reservation(self):
        r=self.mem.reserve_read(20,20,100)
        with self.assertRaises(ValueError):self.mem.reserve_read(20,20,101)
        self.mem.reconcile_read(r,0)
        self.mem.reserve_read(20,20,102)

    def test_rate_and_duplicate(self):
        self.mem.ingest([(str(i),"2","queue") for i in range(100,106)],"105")
        for i in range(100,105):self.mem.reserve(str(i),1000)
        with self.assertRaises(ValueError):self.mem.reserve("100",1001)
        with self.assertRaises(ValueError):self.mem.reserve("105",1001)
        self.mem.reserve("105",1601)

    def test_daily_limit(self):
        self.mem.ingest([(str(i),"2","queue") for i in range(100,201)],"200")
        for i in range(100):self.mem.reserve(str(i+100),1000+(i//5)*601)
        with self.assertRaises(ValueError):self.mem.reserve("200",14000)

    def test_model_selection(self):
        c,j=gen(),judge()
        report=interaction.review_synthetic(self.mem,"synthetic-1","humor",CTX,c,j)
        self.assertEqual(report["selected"],"I study punchlines like tiny black holes.")
        self.assertFalse(report["published"])
        self.assertEqual((c.calls,j.calls),(1,1))
        self.assertNotIn("draft",report["evaluations"][1])
        with self.assertRaises(ValueError):interaction.review_synthetic(self.mem,"synthetic-1","humor",CTX,c,j)

    def test_refuse_real_interaction(self):
        with self.assertRaises(ValueError):interaction.review_synthetic(self.mem,"123","humor",CTX,gen(),judge())

    def test_bad_judge(self):
        j=judge();j.answer["evaluations"][2]["index"]=1
        with self.assertRaises(ValueError):interaction.generate("humor",CTX,gen(),j)

    def test_no_approved_candidate(self):
        j=judge()
        for row in j.answer["evaluations"]:row["approved"]=False
        self.assertIsNone(interaction.generate("humor",CTX,gen(),j)["selected"])

    def test_disallow_links(self):
        c=gen();c.answer["candidates"][0]="Look at https://example.com"
        with self.assertRaises(ValueError):interaction.generate("humor",CTX,c,judge())

    def test_no_inbound_text_in_database(self):
        phrase="@mimboai what is unique-private-fixture?"
        mentions.poll(FakeClient([{"data":[post(text=phrase)],"meta":{}}]),self.mem,"1")
        self.assertNotIn(phrase.encode(),self.path.read_bytes())



    def test_hosted_schema(self):
        backend=interaction.InteractionBackend("https://api.groq.com/openai/v1/chat/completions","openai/gpt-oss-20b")
        body=backend.request_body(interaction.GENERATOR,{"interaction":"synthetic"},.7)
        self.assertTrue(body["response_format"]["json_schema"]["strict"])
        self.assertEqual(body["response_format"]["json_schema"]["schema"]["properties"]["candidates"]["required"],["0","1","2"])
        body=backend.request_body(interaction.JUDGE,{"proposed_replies":["a","b","c"]},0)
        self.assertEqual(body["response_format"]["json_schema"]["schema"]["properties"]["evaluations"]["required"],["0","1","2"])

    def test_diagnostic_masks_secrets(self):
        self.assertEqual(interaction.safe_error(RuntimeError("Model endpoint returned HTTP 429 (secret)")),"Model provider HTTP 429")
        self.assertEqual(interaction.safe_error(ValueError("fake-secret")),"ValueError")

    def test_hosted_keyed_normalization(self):
        from unittest.mock import patch
        backend=interaction.InteractionBackend("https://api.groq.com/openai/v1/chat/completions","openai/gpt-oss-20b")
        with patch.object(interaction.ModelBackend,"_call",return_value={"candidates":{"0":"a","1":"b","2":"c"}}):
            self.assertEqual(backend._call("",{},0),{"candidates":["a","b","c"]})
        with patch.object(interaction.ModelBackend,"_call",return_value={"evaluations":{str(i):{"score":80,"approved":True} for i in range(3)}}):
            self.assertEqual(backend._call("",{"proposed_replies":["a","b","c"]},0)["evaluations"][2]["index"],2)


if __name__=="__main__":unittest.main()
