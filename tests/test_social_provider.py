import unittest
from unittest.mock import patch
from scripts.social_provider import OPENROUTER, GROQ, gateway, publisher_backend, reply_configuration
from memesis.model import ModelBackend
from scripts.x_interaction import InteractionBackend


class SocialProviderTest(unittest.TestCase):
    def test_publisher_configuration(self):
        with patch.dict("os.environ", {"MEMESIS_ENDPOINT": GROQ, "MEMESIS_MODEL": "openai/gpt-oss-20b",
                                     "MEMESIS_API_KEY": "groq-key"}, clear=True):
            old = publisher_backend(ModelBackend)
            self.assertEqual((old.endpoint, old.api_key), (GROQ, "groq-key"))
            with patch.dict("os.environ", {"OPENROUTER_API_KEY":"or-key"}):
                new = publisher_backend(ModelBackend)
                self.assertEqual((new.endpoint, new.api_key, new.model),
                                 (OPENROUTER, "or-key", "openai/gpt-oss-20b"))
                self.assertEqual(gateway(new.endpoint), "openrouter")

    def test_reply_configuration(self):
        with patch.dict("os.environ", {"MIMBO_REPLY_MODEL_KEY":"groq-key"}, clear=True):
            self.assertEqual(reply_configuration(), (GROQ, "groq-key"))
            with patch.dict("os.environ", {"MIMBO_REPLY_OPENROUTER_KEY":"or-key"}):
                self.assertEqual(reply_configuration(), (OPENROUTER, "or-key"))

    def test_openrouter_standalone_and_critic_schemas(self):
        for model, data, field, kind in (
            ("openai/gpt-oss-20b", {"kind":"observation","editorial":{}}, "text", "string"),
            ("openai/gpt-oss-120b", {"candidate":"test","editorial":{}}, "approved", "boolean")):
            backend = ModelBackend(OPENROUTER, model, "private-key")
            body = backend.request_body("Generate JSON", data, 0.2)
            self.assertEqual(body["provider"], {"require_parameters":True})
            self.assertEqual(body["reasoning"], {"effort":"low","exclude":True})
            self.assertTrue(body["response_format"]["json_schema"]["strict"])
            schema = body["response_format"]["json_schema"]["schema"]
            self.assertEqual(schema["required"], [field])
            self.assertEqual(schema["properties"][field], {"type":kind})
            self.assertNotIn("private-key", str(body))
            self.assertNotIn("include_reasoning", body)

    def test_openrouter_reply_schema(self):
        backend = InteractionBackend(OPENROUTER, "openai/gpt-oss-20b", "secret")
        for data, field in (({"interaction":"local label"},"candidates"),
                            ({"proposed_replies":["a","b","c"]},"evaluations")):
            body = backend.request_body("Return JSON",data,0.2)
            self.assertTrue(body["provider"]["require_parameters"])
            schema = body["response_format"]["json_schema"]["schema"]
            self.assertEqual(schema["properties"][field]["required"],["0","1","2"])
        with patch.object(ModelBackend,"_call",return_value={"candidates":{"0":"a","1":"b","2":"c"}}):
            self.assertEqual(backend._call("",{},0),{"candidates":["a","b","c"]})

    def test_groq_still_works_before_key_installed(self):
        body = ModelBackend(GROQ, "openai/gpt-oss-20b").request_body("JSON",{},0)
        self.assertEqual(body["response_format"], {"type":"json_object"})
        self.assertEqual(body["reasoning_effort"],"low")
        self.assertNotIn("provider",body)


if __name__ == "__main__":
    unittest.main()
