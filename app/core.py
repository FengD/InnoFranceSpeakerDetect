from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Optional

from kimia_infer.api.kimia import KimiAudio


DEFAULT_MODEL_PATH = os.getenv("KIMI_AUDIO_MODEL_PATH", "Kimi-Audio-7B-Instruct")

DEFAULT_PROMPT = """
你将收到一段只包含一位说话人的声音片段.
请为这位说话人输出一个 JSON 对象，并严格遵守以下字段定义：
1. design_text
   - 描述【这个说话人在内容中的身份或职责】
   - 例如：主持人、技术讲解者、嘉宾、提问者
   - 不要包含任何声音、音色、语速相关描述
2. design_instruct
   - 描述【这个说话人的声音特征】，用于声音建模或模仿
   - 必须包含：性别、年龄范围、语速、音色或声纹特征
   - 可以补充职业气质或性格特征
   - 不要描述内容职责

请严格只输出 JSON 数组，不要输出任何额外说明或文字。
样例如下
[
  {
    "design_text": "",
    "design_instruct": ""
  }
]
""".strip()

DEFAULT_SAMPLING_PARAMS = {
    "text_temperature": 0.1,
    "text_top_k": 5,
    "text_repetition_penalty": 1.0,
    "text_repetition_window_size": 16,
}


@dataclass(frozen=True)
class SpeakerDetectResult:
    speakers: list[dict[str, Any]]
    raw_output: str


class SpeakerDetector:
    def __init__(
        self,
        model_path: Optional[str] = None,
        prompt: Optional[str] = None,
        sampling_params: Optional[dict[str, Any]] = None,
    ) -> None:
        self.model_path = model_path or DEFAULT_MODEL_PATH
        self.prompt = prompt or DEFAULT_PROMPT
        self.sampling_params = sampling_params or dict(DEFAULT_SAMPLING_PARAMS)
        self._model: Optional[KimiAudio] = None

    def _load_model(self) -> KimiAudio:
        if self._model is None:
            self._model = KimiAudio(model_path=self.model_path, load_detokenizer=False)
        return self._model

    def detect(self, audio_path: str) -> SpeakerDetectResult:
        model = self._load_model()
        messages = [
            {"role": "user", "message_type": "text", "content": self.prompt},
            {"role": "user", "message_type": "audio", "content": audio_path},
        ]
        _, text_output = model.generate(
            messages,
            **self.sampling_params,
            output_type="text",
        )
        speakers = _parse_speaker_output(text_output)
        return SpeakerDetectResult(speakers=speakers, raw_output=text_output)


def _parse_speaker_output(text_output: str) -> list[dict[str, Any]]:
    parsed = _try_parse_json(text_output)
    if parsed is None:
        trimmed = _extract_json_array(text_output)
        if trimmed:
            parsed = _try_parse_json(trimmed)
    if not isinstance(parsed, list):
        raise ValueError("Speaker detection output is not a JSON array")
    cleaned: list[dict[str, Any]] = []
    for item in parsed:
        if not isinstance(item, dict):
            continue
        design_text = str(item.get("design_text", "")).strip()
        design_instruct = str(item.get("design_instruct", "")).strip()
        if not design_text and not design_instruct:
            continue
        cleaned.append(
            {
                "design_text": design_text,
                "design_instruct": design_instruct,
            }
        )
    if not cleaned:
        raise ValueError("Speaker detection output has no valid entries")
    return cleaned


def _try_parse_json(value: str) -> Optional[Any]:
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return None


def _extract_json_array(value: str) -> Optional[str]:
    start = value.find("[")
    end = value.rfind("]")
    if start == -1 or end == -1 or end <= start:
        return None
    return value[start : end + 1]
