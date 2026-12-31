import tempfile
import unittest
from pathlib import Path
from scripts.interaction_memory import InteractionMemory
from scripts.x_reply_pipeline import Review, MODEL_MIN_SCORE, screened
from scripts.x_interaction import generate_contextual

NOW=1800000000
CTX={"source":{"generation":11},"character":{"voice":"dry"},"memory":{}}
DRAFT="Humans invented laughter to make bugs feel less lonely."

class FakeModel:
    api_key=""
    model="fake"
    usage={"prompt_tokens":0,"completion_tokens":0}
    def __init__(self,answer): self.answer=answer; self.calls=0
    def _call(self,*args): self.calls+=1; return self.answer

def models(score=90, draft=DRAFT):
    return FakeModel({"candidates":[draft,"Humor is a very strange algorithm.","I cannot debug a punchline twice."]}), FakeModel({"evaluations":[{"index":0,"score":score,"approved":True},{"index":1,"score":50,"approved":False},{"index":2,"score":55,"approved":True}]})

class Transport:
    def __init__(self, preflight=None, fail=False): self.calls=[]; self.pre=None if preflight is None else preflight; self.fail=fail
    def preflight(self,i,a):
        self.calls.append(("lookup",i,a))
        if self.pre:self.pre()
    def send(self,i,t):
        self.calls.append(("send",i,t))
        if self.fail: raise TimeoutError()
        return "900"

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"private.db"
        self.mem=InteractionMemory(self.path)
        self.review=Review(self.mem)
    def tearDown(self):
        self.mem.close()
        self.tmp.cleanup()
    def queue(self,i="101"):
        self.mem.ingest([(i,"2","queue")],i,NOW)
    def draft(self,i="101",score=90,text=DRAFT,stamp=NOW):
        self.queue(i)
        c,j=models(score,text)
        return self.review.draft(i,"Why do people enjoy jokes?",CTX,c,j,now=stamp)
    def approved(self,i="101",stamp=NOW,text=DRAFT):
        self.assertTrue(self.draft(i,text=text,stamp=stamp))
        self.review.approve(i,text,stamp)
    def publish(self,t,i="101",stamp=NOW):
        return self.review.publish(i,t,enabled=True,policy_confirmed=True,now=stamp)
    def test_complete(self):
        self.approved()
        t=Transport()
        self.assertEqual(self.publish(t),"900")
        self.assertEqual(self.review.summary(),{"sent":1})
        self.assertEqual(t.calls,[("lookup","101","2"),("send","101",DRAFT)])
    def test_reopen_duplicate(self):
        self.approved()
        self.publish(Transport())
        self.mem.close()
        self.mem=InteractionMemory(self.path)
        self.review=Review(self.mem)
        t=Transport()
        with self.assertRaises(ValueError):self.publish(t)
        self.assertEqual(t.calls,[])
    def test_missing_flags(self):
        self.approved()
        t=Transport()
        for flags in ({},{"enabled":True},{"policy_confirmed":True}):
            with self.assertRaises(ValueError):self.review.publish("101",t,now=NOW,**flags)
        self.assertEqual(t.calls,[])
    def test_unapproved(self):
        self.draft()
        t=Transport()
        with self.assertRaises(ValueError):self.publish(t)
        self.assertEqual(t.calls,[])
    def test_wrong_approval_text(self):
        self.draft()
        with self.assertRaises(ValueError):self.review.approve("101","This is a different draft.",NOW)
    def test_expired_approval(self):
        self.approved()
        t=Transport()
        with self.assertRaises(ValueError):self.publish(t,stamp=NOW+901)
        self.assertEqual(t.calls,[])
    def test_optout(self):
        self.approved()
        self.mem.ingest([("102","2","opt-out")],"102",NOW)
        t=Transport()
        with self.assertRaises(ValueError):self.publish(t)
        self.assertEqual(t.calls,[])
    def test_optout_during_preflight(self):
        self.approved()
        t=Transport(preflight=lambda:self.mem.ingest([("102","2","opt-out")],"102",NOW))
        with self.assertRaises(ValueError):self.publish(t)
        self.assertEqual(len(t.calls),1)
    def test_preflight_failure(self):
        self.approved()
        def gone():raise ValueError("gone")
        t=Transport(preflight=gone)
        with self.assertRaises(ValueError):self.publish(t)
        self.assertEqual(self.review.summary(),{"approved":1})
    def test_ambiguous_timeout_blocks_other_sends(self):
        self.approved()
        t=Transport(fail=True)
        with self.assertRaises(RuntimeError):self.publish(t)
        self.assertEqual(self.review.summary(),{"uncertain":1})
        t2=Transport()
        with self.assertRaises(ValueError):self.publish(t2)
        self.approved("102",text="This is a fresh and different joke.")
        with self.assertRaises(ValueError):self.publish(t2,"102")
        self.assertFalse(any(c[0]=="send" for c in t2.calls))
    def test_repeat_text(self):
        self.approved();self.publish(Transport())
        self.approved("102")
        t=Transport()
        with self.assertRaises(ValueError):self.publish(t,"102")
        self.assertFalse(any(c[0]=="send" for c in t.calls))
    def test_judge_reject(self):
        self.assertFalse(self.draft(score=MODEL_MIN_SCORE-1))
        self.assertEqual(self.review.summary(),{})
    def test_financial_content_reject(self):
        self.assertFalse(self.draft(text="You should buy my token today."))
    def test_private_input_screen(self):
        self.queue()
        c,j=models()
        with self.assertRaises(ValueError):self.review.draft("101","My password is super secret.",CTX,c,j,NOW)
        self.assertEqual(c.calls,0)
    def test_rate_limit(self):
        for i in range(5):
            target=str(101+i)
            self.approved(target,text="A unique joke number "+str(i)+" for today.")
            self.publish(Transport(),target)
        self.queue("106")
        # Existing reservation guard is stricter too. Independently seed an approved draft.
        self.mem.db.execute("UPDATE interactions SET state='drafted',selected=? WHERE id='106'",("Another unique joke stands alone.",))
        from scripts.x_reply_pipeline import draft_hash
        self.mem.db.execute("INSERT INTO reply_review(post_id,digest,model_generation,created,approved,status,score) VALUES(?,?,?,?,?,?,?)",("106",draft_hash("Another unique joke stands alone."),11,NOW,NOW,"approved",90))
        t=Transport()
        with self.assertRaises(ValueError):self.publish(t,"106")
        self.assertFalse(any(c[0]=="send" for c in t.calls))
    def test_reject_clears_draft(self):
        self.approved()
        self.review.reject("101")
        self.assertEqual(self.review.summary(),{"rejected":1})
        self.assertIsNone(self.mem.db.execute("SELECT selected FROM interactions WHERE id='101'").fetchone()[0])
    def test_stale_target(self):
        self.queue()
        c,j=models()
        with self.assertRaises(ValueError):self.review.draft("101","What is funny about robots?",CTX,c,j,NOW+86401)
        self.assertEqual(c.calls,0)

if __name__ == "__main__":unittest.main()
