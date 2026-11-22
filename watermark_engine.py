"""Small adapter around the Hugging Face Transformers text watermark API."""

from __future__ import annotations

import math
import os
import random
import re
from dataclasses import dataclass, field
from typing import Any

import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    WatermarkDetector,
    WatermarkingConfig,
)


from paraphrase import replace_synonyms

MODEL_ID = "openai-community/gpt2"
DEFAULT_KEY = 15485863


def _secret_key() -> int:
    """Watermark key: the WATERMARK_KEY environment variable, else a demo default."""
    raw = os.environ.get("WATERMARK_KEY", "").strip()
    try:
        return int(raw) if raw else DEFAULT_KEY
    except ValueError:
        return DEFAULT_KEY


@dataclass
class WatermarkEngine:
    tokenizer: Any
    model: Any
    detector: Any
    watermark_config: Any
    device: str
    _detectors: dict = field(default_factory=dict, repr=False)

    @classmethod
    def load(cls, model_id: str = MODEL_ID) -> "WatermarkEngine":
        device = "cuda" if torch.cuda.is_available() else "cpu"
        tokenizer = AutoTokenizer.from_pretrained(model_id)
        # GPT-2 has no pad token; EOS is safe for batched generation here.
        if tokenizer.pad_token_id is None:
            tokenizer.pad_token = tokenizer.eos_token
        model = AutoModelForCausalLM.from_pretrained(model_id).to(device)
        model.eval()
        config = WatermarkingConfig(
            greenlist_ratio=0.25,
            bias=2.0,
            hashing_key=_secret_key(),
            seeding_scheme="lefthash",
        )
        detector = WatermarkDetector(
            model_config=model.config,
            device=device,
            watermarking_config=config,
        )
        return cls(tokenizer, model, detector, config, device)

    def _config_with(self, key: int | None = None, bias: float | None = None):
        cfg = self.watermark_config
        return WatermarkingConfig(
            greenlist_ratio=cfg.greenlist_ratio,
            bias=cfg.bias if bias is None else float(bias),
            hashing_key=cfg.hashing_key if key is None else int(key),
            seeding_scheme=cfg.seeding_scheme,
        )

    def with_key(self, key: int) -> "WatermarkEngine":
        """A new engine that shares this model but uses a different secret key."""
        cfg = self._config_with(key=int(key))
        detector = WatermarkDetector(
            model_config=self.model.config, device=self.device, watermarking_config=cfg
        )
        return WatermarkEngine(self.tokenizer, self.model, detector, cfg, self.device)

    def detector_for_key(self, key: int | None = None):
        """Detector for the real key (None) or for any other key (cached)."""
        if key is None or int(key) == int(self.watermark_config.hashing_key):
            return self.detector
        key = int(key)
        if key not in self._detectors:
            if len(self._detectors) > 32:
                self._detectors.clear()
            self._detectors[key] = WatermarkDetector(
                model_config=self.model.config,
                device=self.device,
                watermarking_config=self._config_with(key=key),
            )
        return self._detectors[key]

    def generate(self, prompt: str, max_new_tokens: int = 60,
                 temperature: float = 0.8, watermarked: bool = True,
                 bias: float | None = None) -> str:
        prompt = prompt.strip()
        if not prompt:
            raise ValueError("Enter a prompt before generating text.")
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        kwargs = {
            **inputs,
            "do_sample": True,
            "temperature": max(float(temperature), 0.05),
            "top_p": 0.9,
            "top_k": 50,
            "repetition_penalty": 1.15,
            "no_repeat_ngram_size": 3,
            "max_new_tokens": int(max_new_tokens),
            "pad_token_id": self.tokenizer.eos_token_id,
        }
        if watermarked:
            kwargs["watermarking_config"] = (
                self.watermark_config if bias is None
                else self._config_with(bias=bias)
            )
        with torch.no_grad():
            output_ids = self.model.generate(**kwargs)
        # Display only newly generated content; retain prompt separately in UI.
        return self.tokenizer.decode(
            output_ids[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True
        ).strip()

    def detect(self, text: str, key: int | None = None) -> dict[str, Any]:
        """Score `text`. `key` tries a different secret key (None = the real one)."""
        if not text.strip():
            raise ValueError("Enter text to analyze.")
        encoded = self.tokenizer(
            text, return_tensors="pt", truncation=True, max_length=1024
        )["input_ids"]
        # Transformers' built-in detector expects [batch, sequence], not a 1D row.
        result = self.detector_for_key(key)(encoded, return_dict=True)
        def scalar(name: str, default: Any = None) -> Any:
            value = getattr(result, name, default)
            if value is None:
                return default
            if hasattr(value, "detach"):
                value = value.detach().cpu().numpy()
            if hasattr(value, "item"):
                try:
                    return value.item()
                except ValueError:
                    pass
            try:
                return value[0].item() if hasattr(value[0], "item") else value[0]
            except (TypeError, IndexError, KeyError):
                return value

        p_value = float(scalar("p_value", float("nan")))
        # Some API versions return zero for underflow; present it as below resolution.
        return {
            "tokens_scored": int(scalar("num_tokens_scored", 0)),
            "green_tokens": int(scalar("num_green_tokens", 0)),
            "green_fraction": float(scalar("green_fraction", float("nan"))),
            "z_score": float(scalar("z_score", float("nan"))),
            "p_value": p_value,
            "p_value_display": "< 1e-300" if p_value == 0 else f"{p_value:.3g}",
            "detected": bool(scalar("prediction", False)),
        }

    def perplexity(self, prompt: str, continuation: str) -> float:
        """GPT-2 perplexity of `continuation` given `prompt` (lower = more fluent)."""
        prompt_ids = self.tokenizer(prompt.strip(), return_tensors="pt")["input_ids"][0]
        cont_ids = self.tokenizer(" " + continuation.strip(), return_tensors="pt")["input_ids"][0]
        if len(cont_ids) == 0:
            return float("nan")
        ids = torch.cat([prompt_ids, cont_ids])[-1024:].unsqueeze(0).to(self.device)
        labels = ids.clone()
        labels[0, : max(0, ids.shape[1] - len(cont_ids))] = -100  # score only the continuation
        with torch.no_grad():
            loss = self.model(ids, labels=labels).loss
        return float(math.exp(loss.item()))

    def delete_words(self, text: str, deletion_percent: int, seed: int = 7) -> str:
        words = text.split()
        if len(words) < 2 or deletion_percent <= 0:
            return text
        count = min(len(words) - 1, round(len(words) * deletion_percent / 100))
        rng = random.Random(seed)
        remove = set(rng.sample(range(len(words)), count))
        return " ".join(word for i, word in enumerate(words) if i not in remove)

    def edit_text(self, text: str, edit_type: str, percent: int = 30,
                  seed: int = 7) -> str:
        """Apply a reproducible text edit for the robustness demo."""
        words = text.split()
        if not words:
            return text
        rng = random.Random(seed)

        if edit_type == "Random word deletion":
            return self.delete_words(text, percent, seed)
        if edit_type == "Synonym replacement":
            return replace_synonyms(text, percent, seed)
        if edit_type == "Truncate from the end":
            keep_count = max(1, round(len(words) * (100 - percent) / 100))
            return " ".join(words[:keep_count])
        if edit_type == "Insert extra words":
            insert_count = max(1, round(len(words) * percent / 100))
            filler = ["however", "also", "for example", "in addition"]
            for _ in range(insert_count):
                words.insert(rng.randrange(len(words) + 1), rng.choice(filler))
            return " ".join(words)
        if edit_type == "Reorder sentences":
            sentences = [
                part.strip()
                for part in re.split(r"(?<=[.!?])\s+", text.strip())
                if part.strip()
            ]
            if len(sentences) < 2:
                return text
            rng.shuffle(sentences)
            return " ".join(sentences)
        if edit_type == "Lowercase and remove punctuation":
            return re.sub(r"[^\w\s]", "", text.lower())
        raise ValueError(f"Unknown text edit: {edit_type}")

