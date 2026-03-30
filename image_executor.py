import os
import re
import time
import requests
from pathlib import Path
from config import (
    OLLAMA_URL,
    COMFY_URL,
    COMFY_HISTORY_URL,
    MODELO_OLLAMA,
    MODELO_IMAGEN,
    COMFY_OUTPUT_DIR,
)


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "_", text)
    return text[:60] if text else "proyecto"


def choose_dimensions(format_name: str, use_case: str) -> tuple[int, int]:
    if format_name == "horizontal":
        return (1344, 768) if use_case in ("hero_web", "banner") else (1024, 576)
    if format_name == "vertical":
        return (768, 1344)
    return (768, 768)


def generate_visual_prompt(request_data: dict) -> tuple[str, str]:
    prompt = f"""
Convierte esta petición en un prompt profesional para generación de imágenes.
Reglas:
- Devuelve SOLO JSON válido
- En inglés
- Orientado a imagen fotográfica útil y profesional
- Sin explicaciones

JSON de salida:
{{
  "positive_prompt": "prompt positivo",
  "negative_prompt": "prompt negativo"
}}

Petición:
- Tema: {request_data["subject"]}
- Estilo: {request_data["style"]}
- Uso final: {request_data["use_case"]}
- Formato: {request_data["format"]}
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODELO_OLLAMA,
            "prompt": prompt,
            "stream": False
        },
        timeout=120
    )
    response.raise_for_status()
    raw = response.json()["response"].strip()

    import json
    try:
        data = json.loads(raw)
        positive = data["positive_prompt"].strip()
        negative = data["negative_prompt"].strip()
        return positive, negative
    except Exception:
        fallback_positive = (
            "a modern premium fruit shop, realistic photo, natural lighting, "
            "high detail, professional photography, clean composition"
        )
        fallback_negative = "blurry, low quality, text, watermark, distorted"
        return fallback_positive, fallback_negative


def build_workflow(positive_prompt: str, negative_prompt: str, width: int, height: int, seed: int, prefix: str) -> dict:
    return {
        "3": {
            "inputs": {
                "seed": seed,
                "steps": 35,
                "cfg": 6.8,
                "sampler_name": "dpm_2",
                "scheduler": "karras",
                "denoise": 1,
                "model": ["4", 0],
                "positive": ["5", 0],
                "negative": ["6", 0],
                "latent_image": ["7", 0]
            },
            "class_type": "KSampler"
        },
        "4": {
            "inputs": {
                "ckpt_name": MODELO_IMAGEN
            },
            "class_type": "CheckpointLoaderSimple"
        },
        "5": {
            "inputs": {
                "text": positive_prompt,
                "clip": ["4", 1]
            },
            "class_type": "CLIPTextEncode"
        },
        "6": {
            "inputs": {
                "text": negative_prompt,
                "clip": ["4", 1]
            },
            "class_type": "CLIPTextEncode"
        },
        "7": {
            "inputs": {
                "width": width,
                "height": height,
                "batch_size": 1
            },
            "class_type": "EmptyLatentImage"
        },
        "8": {
            "inputs": {
                "samples": ["3", 0],
                "vae": ["4", 2]
            },
            "class_type": "VAEDecode"
        },
        "9": {
            "inputs": {
                "filename_prefix": prefix,
                "images": ["8", 0]
            },
            "class_type": "SaveImage"
        }
    }


def send_prompt_to_comfy(workflow: dict) -> str:
    response = requests.post(COMFY_URL, json={"prompt": workflow}, timeout=60)
    response.raise_for_status()
    data = response.json()
    return data.get("prompt_id")


def wait_for_history(prompt_id: str, timeout_seconds: int = 180) -> dict:
    start = time.time()
    while time.time() - start < timeout_seconds:
        response = requests.get(COMFY_HISTORY_URL, timeout=30)
        response.raise_for_status()
        history = response.json()
        if prompt_id in history:
            return history[prompt_id]
        time.sleep(2)
    raise TimeoutError("ComfyUI no devolvió resultado a tiempo.")


def extract_paths(history_item: dict) -> list[str]:
    paths = []
    outputs = history_item.get("outputs", {})
    for _, node_output in outputs.items():
        for image in node_output.get("images", []):
            filename = image.get("filename")
            subfolder = image.get("subfolder", "")
            if filename:
                path = Path(COMFY_OUTPUT_DIR)
                if subfolder:
                    path = path / subfolder
                path = path / filename
                paths.append(str(path))
    return paths


def save_metadata(image_path: str, original_request: str, positive: str, negative: str, request_data: dict):
    meta_path = Path(image_path).with_suffix(".txt")
    content = f"""Petición original:
{original_request}

Datos interpretados:
{request_data}

Prompt positivo:
{positive}

Prompt negativo:
{negative}
"""
    meta_path.write_text(content, encoding="utf-8")


def execute_image_request(request_data: dict) -> dict:
    quantity = request_data["quantity"]
    width, height = choose_dimensions(request_data["format"], request_data["use_case"])
    positive_prompt, negative_prompt = generate_visual_prompt(request_data)

    project_name = slugify(request_data["subject"])
    timestamp = int(time.time())

    all_paths = []

    for i in range(quantity):
        seed = int(time.time()) + i
        prefix = f"aris_{project_name}_{timestamp}_{i}"
        workflow = build_workflow(
            positive_prompt=positive_prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            seed=seed,
            prefix=prefix
        )
        prompt_id = send_prompt_to_comfy(workflow)
        if not prompt_id:
            continue
        history_item = wait_for_history(prompt_id)
        paths = extract_paths(history_item)
        for p in paths:
            try:
                save_metadata(
                    image_path=p,
                    original_request=request_data["subject"],
                    positive=positive_prompt,
                    negative=negative_prompt,
                    request_data=request_data
                )
            except Exception:
                pass
        all_paths.extend(paths)

    return {
        "quantity_requested": quantity,
        "quantity_generated": len(all_paths),
        "paths": all_paths,
        "positive_prompt": positive_prompt,
        "negative_prompt": negative_prompt,
        "dimensions": [width, height],
        "model": MODELO_IMAGEN
    }