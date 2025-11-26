from dataclasses import dataclass
from app.core.config import CHARACTERS, ROOMS, SCENES, NEGATIVE_PROMPT

@dataclass
class PromptResult:
    prompt: str
    negative_prompt: str

def build_prompt(scene_id: str, mood: str) -> PromptResult:
    scene = SCENES[scene_id]
    room = ROOMS[scene["room"]]

    prompt = scene["base_prompt"]
    char_styles = []

    for char_name in scene["characters"]:
        c = CHARACTERS[char_name]
        prompt = prompt.replace(f"{{{char_name}}}", c["token"])
        char_styles.append(c["style_prompt"])

    mood_text = scene["moods"][mood]

    full_prompt = ", ".join([
        prompt,
        room["style_prompt"],
        *char_styles,
        mood_text,
    ])

    return PromptResult(
        prompt=full_prompt,
        negative_prompt=NEGATIVE_PROMPT,
    )
