from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import time
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from backend.ai_engine import InvalidPaperInput, ModelUnavailable, ProviderResponseError, analyze
from backend.ai_engine.provider import ChatProvider
from backend.ai_engine.providers.gemini_provider import GeminiProvider
from backend.ai_engine.retrieval import Passage, chunk_page, retrieve

FIXTURE = json.loads(
    (Path(__file__).resolve().parents[2] / "contracts" / "fixtures.json").read_text(encoding="utf-8")
)


def extract_responses():
    expected = FIXTURE["analysis"]
    for record, summary in zip(FIXTURE["paper_records"], expected["summaries"]):
        first_page, second_page = record["pages"]

        def claim(text, page):
            return {
                "text": text,
                "evidence": {
                    "paper_id": record["paper_id"],
                    "page": page["page_number"],
                    "quote": page["text"],
                },
            }

        yield {
            "summary": claim(summary["summary"], first_page),
            "methodology": [claim(text, first_page) for text in summary["methodology"]],
            "datasets": [
                claim(text, first_page if record["paper_id"] == "P001" else second_page)
                for text in summary["datasets"]
            ],
            "findings": [],
            "limitations": [claim(text, second_page) for text in summary["limitations"]],
        }


class ResponseRouter:
    """Run test responses through the same stage validators as the real router."""

    def __init__(self):
        self.provider = Mock()
        self.used = []
        self.started_at = time.monotonic()

    def generate(self, stage, instructions, data, validator):
        result = validator(self.provider.generate(instructions, data))
        if "openai" not in self.used:
            self.used.append("openai")
        return result


class RetrievalTests(unittest.TestCase):
    def test_chunks_overlap_and_preserve_page(self):
        text = " ".join(f"word{number}" for number in range(650))
        passages = chunk_page("P001", 4, text)
        self.assertEqual([(p.paper_id, p.page) for p in passages], [("P001", 4)] * 3)
        first, second, third = [p.text.split() for p in passages]
        self.assertEqual(first[-60:], second[:60])
        self.assertEqual(second[-60:], third[:60])
        self.assertEqual(third[-1], "word649")
        self.assertEqual(chunk_page("P001", 5, " \n "), [])

    def test_ranking_uses_cosine_not_vector_magnitude(self):
        passages = [Passage("P001", 1, "weak"), Passage("P001", 2, "strong")]
        query_vectors = [[1, 0]] * 4
        result = retrieve(
            passages, "topic", limit=1, embed=lambda _: query_vectors + [[10, 20], [1, 0]],
        )
        self.assertEqual(result, [passages[1]])

    def test_invalid_embedding_output_has_clear_error(self):
        with self.assertRaises(ModelUnavailable):
            retrieve([Passage("P001", 1, "text")], "topic", embed=lambda _: [[float("nan")]] * 5)

    def test_hybrid_retrieval_recovers_exact_dataset_identifier(self):
        passages = [
            Passage("P001", 1, "We trained a plant disease classifier on greenhouse photos."),
            Passage("P001", 7, "The PlantVillage-38 release was used for external evaluation."),
            Passage("P001", 8, "The authors compared feature extraction strategies."),
        ]
        vectors = [[1, 0]] * 4 + [[1, 0], [0, 1], [-1, 0]]
        ranked = retrieve(passages, "PlantVillage-38", limit=1, embed=lambda _: vectors)
        self.assertEqual(ranked, [passages[1]])

    def test_hybrid_retrieval_prioritizes_two_topic_passages_at_short_limits(self):
        passages = [
            Passage("P001", 1, "Powdery mildew infection."),
            Passage("P001", 2, "Powdery mildew symptoms."),
            Passage("P001", 3, "Research study methods, datasets and evaluation protocol."),
        ]
        ranked = retrieve(
            passages, "powdery mildew", limit=2,
            embed=lambda texts: [[1, 0]] * len(texts),
        )
        self.assertEqual(ranked, passages[:2])

    def test_hybrid_retrieval_keeps_distinct_query_intents(self):
        passages = [
            Passage("P001", 1, "Neural network classification."),
            Passage("P001", 2, "Neural network classification."),
            Passage("P001", 3, "The datasets and experimental setup included evaluation."),
            Passage("P001", 4, "Study findings and measured performance varied."),
            Passage("P001", 5, "Study limitations and future work."),
        ]
        ranked = retrieve(
            passages, "neural classification", embed=lambda texts: [[1, 0]] * len(texts),
        )
        self.assertEqual([passage.page for passage in ranked], [1, 3, 4, 5])

    @unittest.skipUnless(os.environ.get("RESEARCHMIND_REAL_RETRIEVAL") == "1", "requires MiniLM")
    def test_real_minilm_finds_relevant_page(self):
        passages = [
            Passage("P001", 1, "Musicians played the violin in a classical orchestra."),
            Passage("P001", 2, (
                "We report an experimental study. " * 55
                + "A convolutional model detected diseases in tomato leaves. " * 8
            )),
        ]
        self.assertEqual(retrieve(passages, "crop leaf disease detection", limit=1), [passages[1]])

    @unittest.skipUnless(os.environ.get("RESEARCHMIND_REAL_RETRIEVAL") == "1", "requires MiniLM")
    @patch("backend.ai_engine.analysis.ProviderRouter")
    def test_fixture_with_real_retrieval_and_mock_llm(self, provider_router):
        router = ResponseRouter()
        provider_router.return_value = router
        router.provider.generate.side_effect = [
            *extract_responses(),
            {"gaps": FIXTURE["analysis"]["gaps"]},
            {"reviews": [{"id": 1, "supported": True}]},
        ]
        result = analyze(FIXTURE["paper_records"], FIXTURE["analysis_request"]["topic"])
        self.assertEqual(result, FIXTURE["analysis"])


class DeterministicAnalysisTests(unittest.TestCase):
    def test_offline_analysis_extracts_structured_sections_with_evidence(self):
        papers = [{
            "paper_id": "P001",
            "title": "Burnout study",
            "authors": [],
            "year": None,
            "abstract": None,
            "source_url": None,
            "content_status": "full_text",
            "pages": [{
                "page_number": 2,
                "text": (
                    "We developed a random forest model and trained it on 500 participant surveys. "
                    "The accuracy was 91 percent. We found that workload predicted burnout. "
                    "The study did not evaluate remote workers."
                ),
            }],
        }]

        from backend.ai_engine.analysis import analyze_excerpts
        result = analyze_excerpts(papers, "burnout")
        summary = result["summaries"][0]
        self.assertIn("random forest", summary["methodology"][0].lower())
        self.assertTrue(summary["datasets"])
        self.assertTrue(summary["findings"])
        self.assertTrue(summary["limitations"])
        self.assertTrue(summary["summary"])
        self.assertTrue(all(
            item["quote"] in papers[0]["pages"][0]["text"]
            for item in result["evidence_excerpts"]
        ))

    @patch.dict(os.environ, {
        "RESEARCHMIND_ANALYSIS_MODE": "auto",
        "RESEARCHMIND_ALLOW_EXTERNAL_LLM": "true",
        "RESEARCHMIND_ENABLE_LOCAL_MODELS": "false",
        "RESEARCHMIND_ENABLE_DETERMINISTIC": "true",
        "RESEARCHMIND_LLM_API_KEY": "configured-openai-key",
        "RESEARCHMIND_LLM_MODEL": "test-model",
        "GEMINI_API_KEY": "configured-gemini-key",
    }, clear=True)
    @patch("backend.ai_engine.analysis.retrieve", side_effect=ModelUnavailable("no embeddings"))
    def test_offline_analysis_compares_explicit_limitations_with_page_citations(self, _retrieve):
        from backend.ai_engine.analysis import analyze_excerpts

        papers = [{
            "paper_id": "P001",
            "content_status": "full_text",
            "pages": [{
                "page_number": 2,
                "text": "The study did not evaluate images from outdoor farms.",
            }],
        }, {
            "paper_id": "P002",
            "content_status": "full_text",
            "pages": [{
                "page_number": 5,
                "text": "All field images came from one farm during one growing season.",
            }],
        }]

        with patch(
            "backend.ai_engine.provider_router.OpenAIProvider",
            side_effect=AssertionError("offline analysis attempted OpenAI"),
        ) as openai, patch(
            "backend.ai_engine.provider_router.GeminiProvider",
            side_effect=AssertionError("offline analysis attempted Gemini"),
        ) as gemini:
            result = analyze_excerpts(papers, "crop disease")

        self.assertEqual(result["mode"], "offline")
        self.assertEqual(result["providers_used"], ["deterministic"])
        self.assertEqual(len(result["summaries"]), 2)
        self.assertEqual(len(result["gaps"]), 1)
        self.assertEqual(result["gaps"][0]["basis"], "inferred")
        self.assertEqual(
            {item["paper_id"] for item in result["gaps"][0]["evidence"]},
            {"P001", "P002"},
        )
        self.assertEqual(
            {item["page"] for item in result["gaps"][0]["evidence"]},
            {2, 5},
        )
        openai.assert_not_called()
        gemini.assert_not_called()

    @patch.dict(os.environ, {
        "RESEARCHMIND_ANALYSIS_MODE": "auto",
        "RESEARCHMIND_ALLOW_EXTERNAL_LLM": "true",
        "RESEARCHMIND_ENABLE_LOCAL_MODELS": "false",
        "RESEARCHMIND_ENABLE_DETERMINISTIC": "true",
        "RESEARCHMIND_PROVIDER_RETRIES": "0",
    }, clear=True)
    @patch("backend.ai_engine.analysis.retrieve", side_effect=ModelUnavailable("no embeddings"))
    def test_auto_mode_uses_deterministic_engine_when_external_keys_are_missing(self, _retrieve):
        from backend.ai_engine.analysis import analyze

        papers = [{
            "paper_id": "P001",
            "content_status": "full_text",
            "pages": [{
                "page_number": 3,
                "text": "We developed a random forest model for crop disease classification.",
            }],
        }]

        result = analyze(papers, "crop disease")

        self.assertEqual(result["providers_used"], ["deterministic"])
        self.assertNotIn("mode", result)
        self.assertTrue(result["summaries"][0]["summary"])
        self.assertTrue(result["summaries"][0]["methodology"])


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.papers = deepcopy(FIXTURE["paper_records"])
        self.topic = FIXTURE["analysis_request"]["topic"]
        retrieve_patch = patch(
            "backend.ai_engine.analysis.retrieve", side_effect=lambda passages, _: passages,
        )
        provider_patch = patch("backend.ai_engine.analysis.ProviderRouter")
        self.addCleanup(retrieve_patch.stop)
        self.addCleanup(provider_patch.stop)
        retrieve_patch.start()
        self.router = ResponseRouter()
        provider_patch.start().return_value = self.router
        self.provider = self.router.provider

    def test_fixture_matches_analysis_contract(self):
        gap = deepcopy(FIXTURE["analysis"]["gaps"][0])
        gap["evidence"][0]["quote"] = gap["evidence"][0]["quote"].replace(" images ", "  images\n")
        self.provider.generate.side_effect = [
            *extract_responses(), {"gaps": [gap]}, {"reviews": [{"id": 1, "supported": True}]},
        ]
        result = analyze(self.papers, self.topic)
        expected = FIXTURE["analysis"]
        self.assertEqual(result["paper_ids"], expected["paper_ids"])
        self.assertEqual(result["gaps"], [dict(expected["gaps"][0], basis="inferred")])
        self.assertEqual(result["providers_used"], ["openai"])
        for actual, expected_summary in zip(result["summaries"], expected["summaries"]):
            for field in ("paper_id", "summary", "methodology", "datasets", "findings", "limitations"):
                self.assertEqual(actual[field], expected_summary[field])
            self.assertTrue(actual["evidence"])
        audit = self.provider.generate.call_args.args[1]["candidates"][0]
        self.assertIn(audit["evidence"][0]["quote"], audit["evidence"][0]["context"])

    def test_gaps_with_wrong_page_altered_quote_or_no_evidence_are_removed(self):
        valid = FIXTURE["analysis"]["gaps"][0]
        wrong_page, altered, empty, unknown_paper = (deepcopy(valid) for _ in range(4))
        wrong_page["evidence"][0]["page"] = 1
        altered["evidence"][0]["quote"] += " An invented sentence."
        empty["evidence"] = []
        unknown_paper["evidence"][0]["paper_id"] = "P999"
        self.provider.generate.side_effect = [
            *extract_responses(), {"gaps": [wrong_page, altered, empty, unknown_paper]},
        ]
        result = analyze(self.papers, self.topic)
        self.assertEqual(result["gaps"], [])
        self.assertIn("Research-gap generation was unavailable; verified summaries are still available.", result["warnings"])
        self.assertEqual(self.provider.generate.call_count, 3)

    def test_reviews_reject_valid_quotes_with_an_unsupported_claim(self):
        valid = FIXTURE["analysis"]["gaps"][0]
        contradicted = dict(valid, description="Both papers evaluated images from many farms.")
        self.provider.generate.side_effect = [
            *extract_responses(),
            {"gaps": [valid, contradicted]},
            {"reviews": [{"id": 2, "supported": False}, {"id": 1, "supported": True}]},
        ]
        result = analyze(self.papers, self.topic)
        self.assertEqual(result["gaps"], [dict(valid, basis="inferred")])
        self.assertIn("Removed a candidate gap whose citations did not support its claim.", result["warnings"])

    def test_missing_invalid_or_unavailable_review_withholds_gaps(self):
        for verdict in (
            {"reviews": []},
            {"reviews": [{"id": 1, "supported": "true"}]},
            {"reviews": [{"id": 1, "supported": True}, {"id": 1, "supported": True}]},
            ModelUnavailable("Provider timed out."),
        ):
            with self.subTest(verdict=verdict):
                self.provider.generate.side_effect = [
                    *extract_responses(), {"gaps": FIXTURE["analysis"]["gaps"]}, verdict,
                ]
                result = analyze(self.papers, self.topic)
                self.assertEqual(result["gaps"], [])
                for actual, expected in zip(result["summaries"], FIXTURE["analysis"]["summaries"]):
                    for field in ("paper_id", "summary", "methodology", "datasets", "findings", "limitations"):
                        self.assertEqual(actual[field], expected[field])
                self.assertTrue(any("withheld" in warning for warning in result["warnings"]))

    def test_missing_summary_evidence_and_one_paper_return_warnings(self):
        response = next(extract_responses())
        response["summary"]["evidence"]["page"] = 20
        self.provider.generate.return_value = response
        with self.assertRaises(ProviderResponseError):
            analyze(self.papers[:1], self.topic)
        self.assertEqual(self.provider.generate.call_count, 1)

    def test_rejects_empty_input_and_metadata_only_records(self):
        for records in ([], FIXTURE["search"]["papers"]):
            with self.subTest(records=records), self.assertRaises(InvalidPaperInput):
                analyze(records, self.topic)
        self.provider.generate.assert_not_called()

    def test_malformed_llm_response_fails_explicitly(self):
        self.provider.generate.return_value = {"summary": "unexpected plain text"}
        with self.assertRaises(ProviderResponseError):
            analyze(self.papers, self.topic)

    def test_unavailable_provider_fails_explicitly(self):
        self.provider.generate.side_effect = ModelUnavailable("Provider timed out.")
        with self.assertRaises(ModelUnavailable):
            analyze(self.papers, self.topic)


class ProviderTests(unittest.TestCase):
    @patch.dict(os.environ, {
        "RESEARCHMIND_LLM_API_KEY": "openai-key",
        "RESEARCHMIND_LLM_MODEL": "openai-model",
        "GEMINI_API_KEY": "gemini-key",
        "GEMINI_MODEL": "gemini-4-hydrogen",
    }, clear=True)
    @patch("backend.ai_engine.provider.build_opener")
    def test_gemini_uses_its_own_model_endpoint_and_credentials(self, build_opener):
        provider = GeminiProvider()
        build_opener.return_value.open.return_value = BytesIO(json.dumps({
            "choices": [{
                "finish_reason": "stop",
                "message": {"content": '{"gaps":[]}'},
            }],
        }).encode())

        self.assertEqual(provider.generate("Return JSON.", {}), {"gaps": []})

        request = build_opener.return_value.open.call_args.args[0]
        self.assertEqual(
            request.full_url,
            "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        )
        self.assertEqual(request.get_header("Authorization"), "Bearer gemini-key")
        self.assertEqual(json.loads(request.data)["model"], "gemini-4-hydrogen")
        self.assertEqual(os.environ["RESEARCHMIND_LLM_API_KEY"], "openai-key")

    @patch.dict(os.environ, {
        "RESEARCHMIND_LLM_API_KEY": "test-key",
        "RESEARCHMIND_LLM_MODEL": "test-model",
    }, clear=True)
    @patch("backend.ai_engine.provider.build_opener")
    def test_distinguishes_quota_from_temporary_rate_limits(self, build_opener):
        provider = ChatProvider()
        cases = (
            (b'{"error":{"code":"credit_balance_exhausted","type":"insufficient_quota"}}', "no API credits"),
            (b'{"error":{"code":"project_spend_limit_exceeded"}}', "project reached"),
            (b'{"error":{"type":"insufficient_quota"}}', "insufficient API quota"),
            (b'{"error":{"code":"rate_limit_exceeded"}}', "temporarily rate-limited"),
            (b'{"error":{"code":null,"message":"private upstream details"}}', "HTTP 429"),
            (b'not JSON', "HTTP 429"),
        )
        for body, message in cases:
            with self.subTest(message=message):
                stream = BytesIO(body)
                build_opener.return_value.open.side_effect = HTTPError(provider.endpoint, 429, "Too Many Requests", {}, stream)
                with self.assertRaisesRegex(ModelUnavailable, message) as ctx:
                    provider.generate("Return JSON.", {})
                self.assertNotIn("private upstream details", str(ctx.exception))
                self.assertTrue(stream.closed)

    @patch.dict(os.environ, {
        "RESEARCHMIND_LLM_API_KEY": "test-key",
        "RESEARCHMIND_LLM_MODEL": "test-model",
        "RESEARCHMIND_LLM_BASE_URL": "https://provider.example/v1",
    }, clear=True)
    @patch("backend.ai_engine.provider.build_opener")
    def test_parse_provider_json_and_reject_invalid_generation(self, build_opener):
        provider = ChatProvider()
        open_request = build_opener.return_value.open
        for content in ('{"gaps":[]}', "not JSON"):
            with self.subTest(content=content):
                payload = {"choices": [{"finish_reason": "stop", "message": {"content": content}}]}
                open_request.return_value = BytesIO(json.dumps(payload).encode())
                if content.startswith("{"):
                    self.assertEqual(provider.generate("Return JSON.", {}), {"gaps": []})
                    request = open_request.call_args.args[0]
                    self.assertEqual(request.full_url, "https://provider.example/v1/chat/completions")
                    self.assertEqual(json.loads(request.data)["response_format"], {"type": "json_object"})
                else:
                    with self.assertRaises(ProviderResponseError):
                        provider.generate("Return JSON.", {})


if __name__ == "__main__":
    unittest.main()
