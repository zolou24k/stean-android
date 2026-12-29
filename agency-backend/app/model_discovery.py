"""Live public Hugging Face model discovery with conservative metadata filtering.
This is discovery only: it never downloads or installs model files.
"""
import re
import httpx

HF_API = "https://huggingface.co/api/models"
ALLOWED_TASKS = {
    "text-generation", "text2text-generation", "image-to-text", "text-to-image",
    "automatic-speech-recognition", "text-to-speech", "image-classification",
    "sentence-similarity", "feature-extraction",
}
SAFE_LICENSE_HINTS = {
    "apache-2.0", "mit", "bsd-3-clause", "bsd-2-clause", "cc0-1.0",
    "cc-by-4.0", "cc-by-3.0", "isc", "unlicense",
}


class DiscoveryFailure(RuntimeError):
    pass


def discover_models(*, task: str = "text-generation", query: str = "", limit: int = 20) -> list[dict]:
    task = task.strip().lower()
    if task not in ALLOWED_TASKS:
        raise ValueError("Unsupported task filter.")
    limit = max(1, min(int(limit), 30))
    params = {"pipeline_tag": task, "sort": "downloads", "direction": -1,
              "limit": limit, "full": "false"}
    if query.strip():
        params["search"] = query.strip()[:80]
    try:
        response = httpx.get(HF_API, params=params, headers={"User-Agent":"BMO-Hybrid-Brain/0.1"},
                             timeout=20.0)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, list):
            raise DiscoveryFailure("Model hub returned an unexpected response.")
        items = []
        for model in data:
            if not isinstance(model, dict) or not model.get("id"):
                continue
            tags = model.get("tags") if isinstance(model.get("tags"), list) else []
            license_tag = next((str(tag).lower().replace("license:", "")
                                for tag in tags if str(tag).lower().startswith("license:")), "")
            items.append({
                "id": str(model["id"]),
                "hub": "Hugging Face",
                "model_url": "https://huggingface.co/" + str(model["id"]),
                "pipeline_tag": model.get("pipeline_tag") or task,
                "downloads": int(model.get("downloads") or 0),
                "likes": int(model.get("likes") or 0),
                "license": license_tag or "unspecified — review model card",
                "license_hint_permissive": license_tag in SAFE_LICENSE_HINTS,
                "verified_license": False,
                "install_state": "not_installed",
                "download_enabled": False,
                "warning": "Check the exact model card, files, runtime support, and license before installing.",
            })
        return items
    except DiscoveryFailure:
        raise
    except (httpx.HTTPError, ValueError, TypeError) as exc:
        raise DiscoveryFailure("Model hub lookup failed; try again later.") from exc
