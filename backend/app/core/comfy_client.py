import json
import logging
import time
import uuid
from pathlib import Path
from typing import List

import requests

logger = logging.getLogger(__name__)

COMFY_HOST = "http://127.0.0.1:8189"
WORKFLOW_PATH = (
    Path(__file__).resolve().parent.parent.parent / "config" / "comfy_workflow.json"
)

# Folder where ComfyUI is saving images (we will read from here and copy to our static dir later)
COMFY_OUTPUT_DIR = Path(
    r"D:\Nova Console v1\comfyui\output"
)  # TODO: set this to your actual ComfyUI output folder


def load_base_workflow() -> dict:
    with open(WORKFLOW_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def update_workflow_prompts(workflow: dict, positive_text: str, negative_text: str) -> dict:
    """
    You need to adjust node IDs here to match your saved workflow.
    For now this assumes:
    - node "3" is CLIPTextEncode for positive
    - node "4" is CLIPTextEncode for negative
    You can see these IDs in the JSON.
    """
    wf = json.loads(json.dumps(workflow))  # deep copy

    # Change these to match your workflow node IDs
    POSITIVE_NODE_ID = "3"
    NEGATIVE_NODE_ID = "4"

    if POSITIVE_NODE_ID in wf:
        wf[POSITIVE_NODE_ID]["inputs"]["text"] = positive_text
    if NEGATIVE_NODE_ID in wf:
        wf[NEGATIVE_NODE_ID]["inputs"]["text"] = negative_text

    return wf


def queue_prompt(workflow: dict) -> str:
    client_id = str(uuid.uuid4())
    payload = {"prompt": workflow, "client_id": client_id}

    logger.info(f"Queuing prompt to ComfyUI at {COMFY_HOST}/prompt")
    try:
        resp = requests.post(f"{COMFY_HOST}/prompt", json=payload, timeout=30)
        if resp.status_code != 200:
            error_text = resp.text
            logger.error(f"ComfyUI Error Response ({resp.status_code}): {error_text}")
        resp.raise_for_status()
        data = resp.json()
        prompt_id = data["prompt_id"]
        logger.info(f"Prompt queued successfully with ID: {prompt_id}")
        return prompt_id
    except requests.exceptions.RequestException as e:
        logger.exception(f"Failed to connect to ComfyUI at {COMFY_HOST}: {e}")
        raise RuntimeError(f"ComfyUI connection failed. Is ComfyUI running on {COMFY_HOST}?") from e


def get_progress(prompt_id: str) -> dict:
    """Get current progress for a prompt"""
    try:
        resp = requests.get(f"{COMFY_HOST}/queue", timeout=5)
        if resp.status_code == 200:
            queue_data = resp.json()
            # Check if this prompt is currently running
            for item in queue_data.get("queue_running", []):
                if item[1] == prompt_id:
                    # Get execution info
                    exec_resp = requests.get(f"{COMFY_HOST}/prompt/{prompt_id}", timeout=5)
                    if exec_resp.status_code == 200:
                        exec_data = exec_resp.json()
                        # Try to extract progress from execution data
                        return exec_data
    except:
        pass
    return {}


def wait_for_result(prompt_id: str, timeout_sec: int = 600) -> List[Path]:
    """
    Poll ComfyUI history for this prompt_id and return a list of image file paths
    that were generated and saved by the workflow.
    """
    start = time.time()
    last_progress = 0
    
    while True:
        if time.time() - start > timeout_sec:
            raise TimeoutError("ComfyUI generation timed out")

        # Try to get progress
        try:
            progress_resp = requests.get(f"{COMFY_HOST}/queue", timeout=5)
            if progress_resp.status_code == 200:
                queue_data = progress_resp.json()
                # Check if prompt is in running queue
                for item in queue_data.get("queue_running", []):
                    if len(item) > 1 and item[1] == prompt_id:
                        # Estimate progress (since we're running, we're at least partway through)
                        elapsed = time.time() - start
                        # Rough estimate: assume ~60 seconds total for 35 steps
                        estimated_progress = min(int((elapsed / 60.0) * 100), 95)
                        if estimated_progress > last_progress:
                            last_progress = estimated_progress
                            logger.info(f"Generation progress: ~{estimated_progress}%")
        except:
            pass

        resp = requests.get(f"{COMFY_HOST}/history/{prompt_id}", timeout=10)
        if resp.status_code == 404:
            time.sleep(1)
            continue

        resp.raise_for_status()
        hist = resp.json()
        entry = hist.get(prompt_id)

        if not entry:
            time.sleep(1)
            continue

        status = entry["status"].get("completed")
        if status:
            logger.info("Generation progress: 100%")
            # Collect images from the output
            image_paths: List[Path] = []
            for node_id, node_data in entry["outputs"].items():
                for img in node_data.get("images", []):
                    # Example: {"filename": "ComfyUI_00001_.png", "subfolder": "", "type": "output"}
                    filename = img["filename"]
                    subfolder = img.get("subfolder", "")
                    img_path = COMFY_OUTPUT_DIR / subfolder / filename
                    image_paths.append(img_path)
            return image_paths

        time.sleep(1)


def generate_with_comfy(positive_prompt: str, negative_prompt: str, num_images: int = 1) -> List[Path]:
    """
    Sends the workflow to ComfyUI, waits for completion, and returns paths to the images in Comfy's output folder.
    NOTE: For multiple images we usually set the KSampler 'batch_size' in the workflow; here we just request once.
    """
    logger.info("Loading base workflow")
    base_workflow = load_base_workflow()
    
    logger.info("Updating workflow with prompts")
    logger.debug(f"Positive prompt: {positive_prompt}")
    logger.debug(f"Negative prompt: {negative_prompt}")
    wf = update_workflow_prompts(base_workflow, positive_prompt, negative_prompt)

    prompt_id = queue_prompt(wf)
    
    logger.info(f"Waiting for ComfyUI to generate images (prompt_id: {prompt_id})")
    images = wait_for_result(prompt_id)

    if not images:
        logger.error("ComfyUI returned no images")
        raise RuntimeError("ComfyUI returned no images")

    logger.info(f"Received {len(images)} image(s) from ComfyUI")
    # If more images are requested than produced, just cap at what we got
    return images[:num_images]
