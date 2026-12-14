"""Provider ordering, correction, stage failover, and offline isolation."""

import unittest
from unittest.mock import patch

from backend.ai_engine.errors import ModelUnavailable, ProviderResponseError
from backend.ai_engine.provider_config import ProviderConfig
from backend.ai_engine.provider_router import ProviderRouter


def config(order=("openai", "gemini", "local", "deterministic"), *, offline=False):
    return ProviderConfig(
        analysis_mode="offline" if offline else "auto",
        allow_external_llm=True,
        provider_order=order,
        enable_local_models=True,
        enable_deterministic=True,
        allow_model_download=False,
        retries=0,
        backoff_seconds=0,
        cooldown_seconds=60,
        analysis_timeout_seconds=60,
    )


class FakeProvider:
    def __init__(self, name, *responses):
        self.name = name
        self.responses = list(responses)
        self.calls = []

    def generate(self, instructions, data):
        self.calls.append((instructions, data))
        value = self.responses.pop(0)
        if isinstance(value, Exception):
            raise value
        return value


class ProviderRouterTests(unittest.TestCase):
    def setUp(self):
        import backend.ai_engine.provider_router as module

        with module._COOLDOWN_LOCK:
            module._COOLDOWNS.clear()

    @staticmethod
    def identity(value):
        if not isinstance(value, dict) or value.get("valid") is not True:
            raise ProviderResponseError("invalid test response")
        return value

    def test_openai_completes_when_it_is_available(self):
        openai = FakeProvider("openai", {"valid": True})
        gemini = FakeProvider("gemini", {"valid": True})
        router = ProviderRouter(
            config=config(),
            provider_instances={"openai": openai, "gemini": gemini},
        )

        result = router.generate("extract", "prompt", {}, self.identity)

        self.assertEqual(result, {"valid": True})
        self.assertEqual(router.used, ["openai"])
        self.assertEqual(len(gemini.calls), 0)

    def test_quota_failure_falls_back_to_gemini_without_retrying_quota(self):
        openai = FakeProvider(
            "openai",
            ModelUnavailable("quota", category="quota", retryable=False),
        )
        gemini = FakeProvider("gemini", {"valid": True})
        router = ProviderRouter(
            config=config(),
            provider_instances={"openai": openai, "gemini": gemini},
        )

        result = router.generate("extract", "prompt", {}, self.identity)

        self.assertEqual(result, {"valid": True})
        self.assertEqual(len(openai.calls), 1)
        self.assertEqual(router.used, ["gemini"])

    @patch.dict("os.environ", {
        "RESEARCHMIND_LLM_API_KEY": "",
        "RESEARCHMIND_LLM_MODEL": "",
        "GEMINI_API_KEY": "test-gemini-key",
        "GEMINI_MODEL": "gemini-4-hydrogen",
    }, clear=True)
    @patch("backend.ai_engine.provider_router.GeminiProvider")
    def test_missing_openai_credentials_select_configured_gemini(self, gemini_factory):
        gemini = FakeProvider("gemini", {"valid": True})
        gemini_factory.return_value = gemini
        router = ProviderRouter(config=config())

        result = router.generate("extract", "prompt", {}, self.identity)

        self.assertEqual(result, {"valid": True})
        gemini_factory.assert_called_once()
        self.assertEqual(router.used, ["gemini"])

    def test_gemini_can_complete_extraction_gaps_and_evidence_review_stages(self):
        gemini = FakeProvider(
            "gemini",
            {"summary": "validated"},
            {"gaps": []},
            {"reviews": []},
        )
        router = ProviderRouter(
            config=config(("gemini", "deterministic")),
            provider_instances={"gemini": gemini},
        )

        extraction = router.generate("extract", "extract", {}, lambda value: value)
        gaps = router.generate("gaps", "gaps", {}, lambda value: value)
        review = router.generate("review", "review", {}, lambda value: value)

        self.assertEqual(extraction, {"summary": "validated"})
        self.assertEqual(gaps, {"gaps": []})
        self.assertEqual(review, {"reviews": []})
        self.assertEqual([call[0] for call in gemini.calls], ["extract", "gaps", "review"])
        self.assertEqual(router.used, ["gemini"])

    def test_invalid_structured_output_gets_one_correction_then_fails_over(self):
        openai = FakeProvider("openai", {"valid": False}, {"valid": False})
        gemini = FakeProvider("gemini", {"valid": True})
        router = ProviderRouter(
            config=config(),
            provider_instances={"openai": openai, "gemini": gemini},
        )

        result = router.generate("extract", "prompt", {"paper": 1}, self.identity)

        self.assertEqual(result, {"valid": True})
        self.assertEqual(len(openai.calls), 2)
        self.assertIn("Correct it", openai.calls[1][0])
        self.assertEqual(router.used, ["gemini"])

    def test_later_stage_uses_gemini_after_openai_failure_without_repeating_extraction(self):
        openai = FakeProvider("openai", {"summary": "done"}, ModelUnavailable("quota", category="quota", retryable=False))
        gemini = FakeProvider("gemini", {"gaps": []}, {"reviews": []})
        router = ProviderRouter(
            config=config(),
            provider_instances={"openai": openai, "gemini": gemini},
        )

        summary = router.generate("extract", "extract", {}, lambda value: value)
        gaps = router.generate("gaps", "gaps", {}, lambda value: value)
        reviews = router.generate("review", "review", {}, lambda value: value)

        self.assertEqual(summary, {"summary": "done"})
        self.assertEqual(gaps, {"gaps": []})
        self.assertEqual(reviews, {"reviews": []})
        self.assertEqual(len(openai.calls), 2)
        self.assertEqual(len(gemini.calls), 2)
        self.assertEqual(router.used, ["openai", "gemini"])

    def test_offline_mode_never_invokes_external_providers(self):
        openai = FakeProvider("openai", {"valid": True})
        gemini = FakeProvider("gemini", {"valid": True})
        local = FakeProvider("deterministic", {"valid": True})
        router = ProviderRouter(
            offline_only=True,
            config=config(offline=True),
            provider_instances={
                "openai": openai,
                "gemini": gemini,
                "deterministic": local,
            },
        )

        self.assertEqual(router.generate("extract", "prompt", {}, self.identity), {"valid": True})
        self.assertEqual(openai.calls, [])
        self.assertEqual(gemini.calls, [])
        self.assertEqual(router.used, ["deterministic"])


if __name__ == "__main__":
    unittest.main()
