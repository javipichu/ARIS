import re


def analyze_image_request(user_text: str) -> dict:
    text = user_text.lower()

    data = {
        "raw_request": user_text,
        "quantity": None,
        "format": None,
        "use_case": None,
        "style": None,
        "subject": None
    }

    m = re.search(r"(\d+)\s*(imagen|imágenes|foto|fotos|version|versiones)", text)
    if m:
        data["quantity"] = int(m.group(1))

    if "horizontal" in text:
        data["format"] = "horizontal"
    elif "vertical" in text:
        data["format"] = "vertical"
    elif "cuadrad" in text:
        data["format"] = "cuadrado"

    if "hero" in text or "portada" in text:
        data["use_case"] = "hero_web"
    elif "instagram" in text or "redes" in text:
        data["use_case"] = "redes"
    elif "banner" in text:
        data["use_case"] = "banner"

    if "realista" in text or "foto real" in text or "fotográfico" in text:
        data["style"] = "foto_real"
    elif "premium" in text:
        data["style"] = "premium_realista"

    data["subject"] = user_text.strip()

    missing = []
    if data["quantity"] is None:
        missing.append("cantidad")
    if data["format"] is None:
        missing.append("formato")
    if data["use_case"] is None:
        missing.append("uso_final")
    if data["style"] is None:
        missing.append("estilo_visual")

    return {
        "data": data,
        "missing": missing
    }


def build_image_questions(missing_fields: list[str]) -> list[str]:
    mapping = {
        "cantidad": "¿Cuántas imágenes quieres generar?",
        "formato": "¿Qué formato quieres: horizontal, cuadrado o vertical?",
        "uso_final": "¿Para qué uso final son: hero web, banner, catálogo o redes?",
        "estilo_visual": "¿Qué estilo visual quieres: foto real, comercial, premium o más creativo?"
    }
    return [mapping[field] for field in missing_fields]


def apply_numbered_answers(request_data: dict, answer_text: str) -> dict:
    lines = [line.strip() for line in answer_text.splitlines() if line.strip()]
    cleaned = []

    for line in lines:
        line = re.sub(r"^\d+[\.\-\)]\s*", "", line)
        cleaned.append(line)

    for idx, field in enumerate(["cantidad", "formato", "uso_final", "estilo_visual"]):
        pass

    pending_missing = []
    if request_data["quantity"] is None:
        pending_missing.append("quantity")
    if request_data["format"] is None:
        pending_missing.append("format")
    if request_data["use_case"] is None:
        pending_missing.append("use_case")
    if request_data["style"] is None:
        pending_missing.append("style")

    for i, field in enumerate(pending_missing):
        if i >= len(cleaned):
            break
        value = cleaned[i].lower()

        if field == "quantity":
            m = re.search(r"\d+", value)
            if m:
                request_data["quantity"] = int(m.group())
        elif field == "format":
            if "horizontal" in value:
                request_data["format"] = "horizontal"
            elif "vertical" in value:
                request_data["format"] = "vertical"
            elif "cuadrad" in value:
                request_data["format"] = "cuadrado"
        elif field == "use_case":
            if "hero" in value or "portada" in value:
                request_data["use_case"] = "hero_web"
            elif "banner" in value:
                request_data["use_case"] = "banner"
            elif "catálogo" in value or "catalogo" in value:
                request_data["use_case"] = "catalogo"
            elif "redes" in value or "instagram" in value:
                request_data["use_case"] = "redes"
        elif field == "style":
            if "foto real" in value or "realista" in value:
                request_data["style"] = "foto_real"
            elif "premium" in value:
                request_data["style"] = "premium_realista"
            elif "comercial" in value:
                request_data["style"] = "comercial"
            elif "creativ" in value:
                request_data["style"] = "creativo"

    return request_data


def image_request_is_complete(data: dict) -> bool:
    return all([
        data.get("quantity") is not None,
        data.get("format") is not None,
        data.get("use_case") is not None,
        data.get("style") is not None,
        data.get("subject") is not None
    ])