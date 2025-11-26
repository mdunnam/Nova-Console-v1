import yaml
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # points to backend/
CONFIG_DIR = BASE_DIR / "config"

def load_yaml(name: str):
    with open(CONFIG_DIR / f"{name}.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

CHARACTERS = load_yaml("characters")
ROOMS = load_yaml("rooms")
SCENES = load_yaml("scenes")

NEGATIVE_PROMPT = (
    "blurry, distorted, extra limbs, extra fingers, bad hands, bad feet, mutated hands, "
    "poorly drawn hands, poorly drawn face, mutation, deformed, ugly, bad anatomy, "
    "bad proportions, extra limbs, cloned face, disfigured, out of frame, "
    "gross proportions, malformed limbs, missing arms, missing legs, extra arms, extra legs, "
    "fused fingers, too many fingers, long neck, low quality, worst quality, low resolution, "
    "watermark, text, signature, username, jpeg artifacts, duplicate, morbid, mutilated"
)
