import unittest
from unittest.mock import Mock, patch
from scripts.x_mentions_check import check_recent, main

def post(i, text, author="2", target=True):
    return {"id":str(i),"author_id":author,"text":text,
            "entities":{"mentions":[{"username":"mimboai"}] if target else []}}


class TestMentionsCheck(unittest.TestCase):
    def test_only_one_read_and_counts(self):
        client=Mock()
        client.get.return_value={"meta":{"result_count":4},"data":[
            post(100,"@mimboai what is humor?"),
            post(101,"@mimboai stop"),
            post(102,"@mimboai private-fixture",author="1"),
            post(103,"unrelated?",target=False)]}
        self.assertEqual(check_recent(client,"1"),{
            "posts_read":4,"review_candidates":1,"opt_outs":1,"ignored":2})
        client.get.assert_called_once()
        self.assertEqual(client.get.call_args.args[0],"/users/1/mentions")
        self.assertEqual(client.get.call_args.args[1]["max_results"],5)

    def test_empty_success(self):
        client=Mock()
        client.get.return_value={"meta":{"result_count":0}}
        self.assertEqual(check_recent(client,"1")["posts_read"],0)

    def test_reject_errors_or_bad_count(self):
        client=Mock()
        for payload in ({"errors":[{}],"meta":{}},
                        {"meta":{"result_count":1},"data":[]},
                        {"meta":{"result_count":6},"data":[post(i+100,"?") for i in range(6)]}):
            client.get.return_value=payload
            with self.assertRaises(ValueError):check_recent(client,"1")

    def test_disabled_fails_before_auth(self):
        with patch.dict("os.environ",{},clear=True), patch("scripts.x_mentions_check.rotate_and_verify") as auth:
            with self.assertRaises(Exception):main()
            auth.assert_not_called()


if __name__=="__main__":unittest.main()
