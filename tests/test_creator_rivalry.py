import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from scripts.creator_rivalry import bind_creator, stage_for, BINDING
from scripts.interaction_memory import InteractionMemory
from scripts.x_reply_pipeline import Review
from scripts.x_interaction import generate_contextual
from scripts import x_auto_reply as auto
from test_x_auto_reply import Reader, Vault, post
from test_x_reply_pipeline import NOW, CTX, models, Transport


def observed_models():
    c,j = models()
    c._call = Mock(wraps=c._call)
    j._call = Mock(wraps=j._call)
    return c,j


class CreatorRivalryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "queue.db"
        self.mem = InteractionMemory(self.path)
        Review(self.mem)
        self.read = Mock()
        self.read.get.return_value = {"data": {"id": "2", "username": "Qwestive"}}

    def tearDown(self):
        self.mem.close()
        self.tmp.cleanup()

    def receipt(self, i, author="2", status="sent", at=NOW+1):
        post_id = str(500+i)
        self.mem.ingest([(post_id, author, "queue")], None, at)
        self.mem.db.execute(
            "INSERT INTO reply_review(post_id,digest,model_generation,created,status,score,attempted,published_id) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (post_id, str(i), 1, at, status, 50, at, str(800+i) if status=="sent" else None))

    def test_verified_binding_and_stages_persist(self):
        self.assertEqual(bind_creator(self.read, self.mem, "1", now=NOW), "2")
        self.read.get.assert_called_once_with("/users/by/username/qwestive")
        self.receipt(90, at=NOW-1)
        self.receipt(91, status="uncertain")
        self.receipt(92, author="3")
        self.assertEqual(stage_for(self.mem, "2", "2"), "skeptical")
        for i in range(16):
            self.receipt(i)
            expected = "skeptical" if i<2 else "competitive" if i<7 else "grudging" if i<15 else "arch_rival"
            self.assertEqual(stage_for(self.mem, "2", "2"), expected)
        self.assertIsNone(stage_for(self.mem, "3", "2"))
        self.assertIsNone(stage_for(self.mem, "2", None))
        self.mem.close()
        self.mem = InteractionMemory(self.path)
        self.assertEqual(bind_creator(self.read,self.mem,"1",now=NOW+100), "2")
        self.assertEqual(stage_for(self.mem,"2","2"),"arch_rival")

    def test_reassignment_and_lookalike_fail_closed(self):
        self.assertEqual(bind_creator(self.read,self.mem,"1",now=NOW), "2")
        self.read.get.return_value = {"data":{"id":"3","username":"qwestive"}}
        self.assertIsNone(bind_creator(self.read,self.mem,"1"))
        self.assertEqual(self.mem.get(BINDING),"2")
        self.read.get.return_value = {"data":{"id":"2","username":"qwestlve"}}
        self.assertIsNone(bind_creator(self.read,self.mem,"1"))
        self.read.get.side_effect = RuntimeError("temporary API error")
        self.assertIsNone(bind_creator(self.read,self.mem,"1"))

    def test_optout_overrides_rivalry(self):
        bind_creator(self.read,self.mem,"1",now=NOW)
        self.mem.ingest([("101","2","opt-out")],None,NOW)
        self.assertIsNone(stage_for(self.mem,"2","2"))

    def test_model_receives_only_stage_and_not_identity(self):
        c,j = observed_models()
        generate_contextual("Respond casually.", {**CTX,"creator_rivalry":"arch_rival"}, c,j,safety_only=True)
        prompt,data,_ = c._call.call_args.args
        self.assertEqual(data["fictional_rivalry_stage"],"arch_rival")
        self.assertIn("theatrical mock exasperation",prompt)
        self.assertNotIn("qwestive", json.dumps(data)+prompt)
        self.assertIn("Do not approve personal insults",j._call.call_args.args[0])
        c,j = observed_models()
        generate_contextual("Respond casually.", {**CTX,"creator_rivalry":"arch_rival"}, c,j,safety_only=False)
        self.assertNotIn("fictional_rivalry_stage",c._call.call_args.args[1])

    def test_live_path_scoped_to_verified_author(self):
        creator_id = bind_creator(self.read,self.mem,"1",now=NOW)
        c,j = observed_models()
        with patch.object(auto,"XReplyTransport",return_value=Transport()), patch("time.time",return_value=NOW):
            result = auto.cycle(Reader(post(author="2")),self.mem,"1",500,CTX,c,j,
                    live=True,vault=Vault(),enabled=True,policy_confirmed=True,now=NOW,verified_creator_id=creator_id)
        self.assertEqual(result["decision"],"published")
        self.assertEqual(c._call.call_args.args[1]["fictional_rivalry_stage"],"skeptical")
        self.assertNotIn("creator_rivalry",CTX)

    def test_creator_self_opinion_is_resolved_only_for_verified_creator(self):
        row = post(text="@mimboai are you back on? what do you think about me?")
        creator = auto.intent(row,"1","2","101",conversation=True,details=True,creator_self=True)
        other = auto.intent(row,"1","2","101",conversation=True,details=True)
        self.assertIn("creator",creator["topics"])
        self.assertIn("direct in-character opinion",creator["prompt"])
        self.assertNotIn("creator",other["topics"])
        row = post(text="@mimboai do you hate me?")
        self.assertIsNotNone(auto.intent(row,"1","2","101",conversation=True,creator_self=True))
        self.assertIsNone(auto.intent(row,"1","2","101",conversation=True))

    def test_other_account_is_not_given_negative_persona(self):
        creator_id = bind_creator(self.read,self.mem,"1",now=NOW)
        c,j = observed_models()
        with patch.object(auto,"XReplyTransport",return_value=Transport()), patch("time.time",return_value=NOW):
            result = auto.cycle(Reader(post(author="3")),self.mem,"1",500,CTX,c,j,
                    live=True,vault=Vault(),enabled=True,policy_confirmed=True,now=NOW,verified_creator_id=creator_id)
        self.assertEqual(result["decision"],"published")
        self.assertNotIn("fictional_rivalry_stage",c._call.call_args.args[1])
