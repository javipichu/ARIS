import requests
import json
import unicodedata
from config import OLLAMA_URL, MODELO_OLLAMA


def normalize_text(text: str) -> str:
    text = text.lower().strip()
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text


def detect_profile(user_text: str) -> dict:
    normalized = normalize_text(user_text)

    prompt = f"""
Analiza la petición del usuario y clasifícala.

Perfiles posibles:
- imagen_realista
- web_creator
- estudio_ciberseguridad

Reglas:
- Si el usuario pide imágenes, fotos, portada visual, hero, banner o contenido gráfico, prioriza imagen_realista.
- Si mezcla imágenes y web, marca la tarea como mixta y usa imagen_realista como perfil principal.
- Usa web_creator si el foco principal es crear una web, estructura, código o interfaz.
- Usa estudio_ciberseguridad para estudio, explicación, prácticas defensivas o laboratorios controlados.
- No inventes. Si hay mezcla, indícalo.

Devuelve SOLO JSON válido con esta estructura:
{{
  "profile": "imagen_realista",
  "reason": "explicación breve",
  "is_mixed": true,
  "secondary_profiles": ["web_creator"]
}}

Petición:
{user_text}
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODELO_OLLAMA,
                "prompt": prompt,
                "stream": False
            },
            timeout=60
        )
        response.raise_for_status()
        raw = response.json()["response"].strip()
        data = json.loads(raw)

        # validación mínima
        profile = data.get("profile", "").strip()
        if profile not in ["imagen_realista", "web_creator", "estudio_ciberseguridad"]:
            raise ValueError("Perfil inválido")

        data.setdefault("reason", "Sin motivo especificado.")
        data.setdefault("is_mixed", False)
        data.setdefault("secondary_profiles", [])
        return data

    except Exception:
        # fallback con reglas locales
        image_keywords = [
            "imagen", "imagenes", "foto", "fotos", "hero",
            "portada", "banner", "visual", "mockup"
        ]
        web_keywords = [
            "web", "landing", "react", "html", "css",
            "javascript", "app", "pagina", "sitio"
        ]
        cyber_keywords = [
            "ciberseguridad", "pentesting", "laboratorio",
            "vulnerabilidad", "xss", "sqli", "seguridad",
            "red team", "blue team", "ctf"
        ]

        has_image = any(k in normalized for k in image_keywords)
        has_web = any(k in normalized for k in web_keywords)
        has_cyber = any(k in normalized for k in cyber_keywords)

        if has_image and has_web:
            return {
                "profile": "imagen_realista",
                "reason": "Detectada tarea mixta imagen+web. Se prioriza imagen porque el objetivo principal es visual.",
                "is_mixed": True,
                "secondary_profiles": ["web_creator"]
            }
        if has_image:
            return {
                "profile": "imagen_realista",
                "reason": "Detectadas palabras clave relacionadas con generación visual.",
                "is_mixed": False,
                "secondary_profiles": []
            }
        if has_web:
            return {
                "profile": "web_creator",
                "reason": "Detectadas palabras clave relacionadas con creación web.",
                "is_mixed": False,
                "secondary_profiles": []
            }
        if has_cyber:
            return {
                "profile": "estudio_ciberseguridad",
                "reason": "Detectadas palabras clave relacionadas con ciberseguridad.",
                "is_mixed": False,
                "secondary_profiles": []
            }

        return {
            "profile": "imagen_realista",
            "reason": "No se pudo clasificar con certeza. Se propone imagen_realista por defecto.",
            "is_mixed": False,
            "secondary_profiles": []
        }