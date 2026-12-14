"""Extractive research analysis and conservative gap checks without network access."""

import re

from .base import AnalysisProvider


_PATTERNS = {
    "methodology": re.compile(
        r"\b(?:we (?:used|proposed|developed|trained|tested|evaluated|compared|implemented|conducted)|"
        r"method(?:ology)?|experimental (?:setup|procedure)|baseline|cross[- ]validation)\b",
        re.I,
    ),
    "datasets": re.compile(
        r"\b(?:data[- ]?set|dataset|corpus|participants?|subjects?|patients?|samples?|images?|"
        r"records?|training set|test set|n\s*=)\b",
        re.I,
    ),
    "findings": re.compile(
        r"\b(?:we (?:found|observed|report)|our (?:results|findings)|results? (?:show|showed|indicate|suggest)|"
        r"outperformed|improved|associated with|increased|decreased)\b",
        re.I,
    ),
    "limitations": re.compile(
        r"\b(?:limitations?|future (?:work|research)|did not|does not|could not|was not evaluated|"
        r"not (?:evaluated|assessed|tested)|small (?:sample|dataset)|single[- ]site|"
        r"one (?:farm|site|growing season)|single farm|"
        r"generalizability|generalisation|generalization|reproducibility|scalability|bias)\b",
        re.I,
    ),
    "objectives": re.compile(
        r"\b(?:aim(?:s|ed)? to|objective(?:s)?|research question|we seek to|this study (?:investigates|examines|"
        r"evaluates|explores|proposes)|we propose)\b",
        re.I,
    ),
    "algorithms": re.compile(
        r"\b(?:random forest|support vector machine|svm|convolutional neural network|cnn|"
        r"transformer|neural network|gradient boosting|xgboost|logistic regression|"
        r"decision tree|k-means|algorithm|classifier|model)\b",
        re.I,
    ),
    "performance_metrics": re.compile(
        r"\b(?:accuracy|precision|recall|f1[- ]?score|auc|roc|mae|mse|rmse|latency|"
        r"execution time|throughput|specificity|sensitivity)\b|\b\d+(?:\.\d+)?\s*(?:%|percent|ms|seconds?)",
        re.I,
    ),
    "future_work": re.compile(
        r"\b(?:future (?:work|research)|further research|we plan to|should be (?:evaluated|investigated)|"
        r"remain(?:s)? to be (?:tested|investigated|explored))\b",
        re.I,
    ),
}


def _sentences(passages):
    seen = set()
    result = []
    for passage in passages:
        paper_id, page = passage.get("paper_id"), passage.get("page")
        text = " ".join(str(passage.get("text", "")).split())
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            quote = " ".join(sentence.split())
            key = (paper_id, page, quote)
            if len(quote) >= 20 and key not in seen:
                seen.add(key)
                result.append((paper_id, page, quote))
    return result


def _claim(paper_id, page, quote):
    return {
        "text": quote,
        "evidence": {"paper_id": paper_id, "page": page, "quote": quote},
    }


class DeterministicProvider(AnalysisProvider):
    name = "deterministic"

    def generate(self, instructions, data):
        if "Extract research information for one paper" in instructions:
            return self._extract(data)
        if "Compare the selected papers and propose" in instructions:
            return self._gaps(data)
        if "Independently audit proposed research gaps" in instructions:
            return self._review(data)
        raise ValueError("Unsupported deterministic analysis stage.")

    def _extract(self, data):
        paper_id = data["paper_id"]
        passages = data.get("passages", [])
        sentences = _sentences(passages)
        topic_terms = {
            term.casefold() for term in re.findall(r"[^\W_]+", data.get("topic", ""))
            if len(term) > 2
        }

        def rank(item):
            paper, page, quote = item
            term_score = sum(1 for term in topic_terms if re.search(r"\b" + re.escape(term) + r"\b", quote, re.I))
            category_score = sum(1 for pattern in _PATTERNS.values() if pattern.search(quote))
            return (-term_score - category_score, page, quote)

        ranked = sorted((item for item in sentences if item[0] == paper_id), key=rank)
        selected = {}
        for field, pattern in _PATTERNS.items():
            selected[field] = [
                _claim(source_id, page, quote)
                for source_id, page, quote in [item for item in ranked if pattern.search(item[2])][:3]
            ]
        summary = _claim(*ranked[0]) if ranked else None
        return {
            "summary": summary,
            "methodology": selected["methodology"],
            "datasets": selected["datasets"],
            "findings": selected["findings"],
            "limitations": selected["limitations"],
            "objectives": selected["objectives"],
            "algorithms": selected["algorithms"],
            "performance_metrics": selected["performance_metrics"],
            "future_work": selected["future_work"],
        }

    def _gaps(self, data):
        papers = data.get("papers", [])
        if len(papers) < 2:
            return {"gaps": []}
        limitations = {}
        for paper in papers:
            paper_id = paper.get("paper_id")
            sentences = [
                (source_id, page, quote)
                for source_id, page, quote in _sentences(paper.get("passages", []))
                if source_id == paper_id and _PATTERNS["limitations"].search(quote)
            ]
            if not sentences:
                return {"gaps": []}
            limitations[paper_id] = sentences[0]
        evidence = [
            {"paper_id": paper_id, "page": page, "quote": quote}
            for paper_id, (_source, page, quote) in limitations.items()
        ]
        dataset_terms = re.compile(r"\b(?:data(?:set)?|sample|participant|image|farm|site|cohort)\b", re.I)
        gap_type = "dataset" if any(dataset_terms.search(item["quote"]) for item in evidence) else "methodology"
        return {
            "gaps": [{
                "type": gap_type,
                "description": (
                    "Each selected paper explicitly reports a study limitation; "
                    "whether the reported findings generalize beyond those settings remains an open question "
                    "within this selected evidence set."
                ),
                "recommendation": (
                    "Test the reported approaches on an independent, shared evaluation set that addresses "
                    "the stated limitations, and report results separately by study setting."
                ),
                "evidence": evidence,
                "basis": "inferred",
            }]
        }

    def _review(self, data):
        reviews = []
        for candidate in data.get("candidates", []):
            citations = candidate.get("evidence", [])
            supported = len(citations) >= 2 and all(
                isinstance(item.get("context"), str)
                and item.get("quote", "") in item["context"]
                and _PATTERNS["limitations"].search(item.get("quote", ""))
                for item in citations
            )
            reviews.append({"id": candidate.get("id"), "supported": bool(supported)})
        return {"reviews": reviews}
