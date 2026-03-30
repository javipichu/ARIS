from memory import SessionMemory
from router import detect_profile
from clarifier import (
    analyze_image_request,
    build_image_questions,
    apply_numbered_answers,
    image_request_is_complete,
)
from image_executor import execute_image_request


BANNER = """
=========================
 ARIS v1
 Asistente de Razonamiento Inteligente y Sistemas
=========================
"""


def print_questions(questions: list[str]):
    print("\nARIS necesita concretar estos puntos antes de seguir:\n")
    for i, q in enumerate(questions, start=1):
        print(f"{i}. {q}")
    print("\nPuedes responder en bloque, por ejemplo:")
    print("1. 5 imágenes")
    print("2. horizontal")
    print("3. hero web")
    print("4. foto real premium\n")


def handle_image_flow(memory: SessionMemory, user_text: str):
    analysis = analyze_image_request(user_text)
    data = analysis["data"]
    missing = analysis["missing"]

    if missing:
        questions = build_image_questions(missing)
        memory.set_pending(data, questions)
        print_questions(questions)
        return

    print("\nARIS ha reunido suficiente información.")
    print("Perfil: imagen_realista")
    print("Ejecutando generación...\n")

    result = execute_image_request(data)

    print("✅ Generación terminada.")
    print(f"Modelo usado: {result['model']}")
    print(f"Resolución: {result['dimensions'][0]}x{result['dimensions'][1]}")
    print(f"Imágenes generadas: {result['quantity_generated']}\n")

    print("Rutas generadas:")
    for p in result["paths"]:
        print(f" - {p}")

    print("\nPrompt positivo usado:")
    print(result["positive_prompt"])

    print("\nPrompt negativo usado:")
    print(result["negative_prompt"])


def handle_pending(memory: SessionMemory, user_text: str):
    data = memory.pending_request
    updated = apply_numbered_answers(data, user_text)

    if not image_request_is_complete(updated):
        analysis = analyze_image_request(updated["subject"])
        merged = analysis["data"]

        for key in ["quantity", "format", "use_case", "style", "subject"]:
            if updated.get(key) is not None:
                merged[key] = updated[key]

        missing = []
        if merged["quantity"] is None:
            missing.append("cantidad")
        if merged["format"] is None:
            missing.append("formato")
        if merged["use_case"] is None:
            missing.append("uso_final")
        if merged["style"] is None:
            missing.append("estilo_visual")

        memory.set_pending(merged, build_image_questions(missing))
        print_questions(memory.pending_questions)
        return

    memory.clear_pending()
    print("\nARIS ya tiene todos los datos necesarios.")
    print("Ejecutando generación...\n")

    result = execute_image_request(updated)

    print("✅ Generación terminada.")
    print(f"Modelo usado: {result['model']}")
    print(f"Resolución: {result['dimensions'][0]}x{result['dimensions'][1]}")
    print(f"Imágenes generadas: {result['quantity_generated']}\n")

    print("Rutas generadas:")
    for p in result["paths"]:
        print(f" - {p}")

    print("\nPrompt positivo usado:")
    print(result["positive_prompt"])

    print("\nPrompt negativo usado:")
    print(result["negative_prompt"])


def main():
    memory = SessionMemory()
    print(BANNER)
    print("Escribe tu petición. Usa 'salir' para cerrar.\n")

    while True:
        user_text = input("> ").strip()
        if not user_text:
            continue

        if user_text.lower() in ("salir", "exit", "quit"):
            print("Cerrando ARIS.")
            break

        memory.add_message("user", user_text)

        if memory.pending_request is not None:
            handle_pending(memory, user_text)
            continue

        profile_data = detect_profile(user_text)
        proposed_profile = profile_data.get("profile", "imagen_realista")
        reason = profile_data.get("reason", "Sin razón especificada.")
        is_mixed = profile_data.get("is_mixed", False)
        secondary_profiles = profile_data.get("secondary_profiles", [])

        print(f"\nARIS propone el perfil principal: {proposed_profile}")
        print(f"Motivo: {reason}")

        if is_mixed:
            print("ARIS ha detectado una tarea mixta.")
            if secondary_profiles:
                print("Perfiles secundarios detectados: " + ", ".join(secondary_profiles))
                print("ARIS sugiere considerar estos perfiles adicionales.")
                 
        choice = input("¿Continuar con este perfil? [S/n/cambiar]: ").strip().lower()
        if choice == "cambiar":
            manual = input("Escribe el perfil (imagen_realista / web_creator / estudio_ciberseguridad): ").strip()
            if manual:
                proposed_profile = manual

        memory.set_profile(proposed_profile)

        if proposed_profile == "imagen_realista":
            handle_image_flow(memory, user_text)
        elif proposed_profile == "web_creator":
            print("\n[ARIS] Perfil web_creator detectado.")
            print("La v1 todavía no ejecuta este perfil; queda preparado para la siguiente fase.\n")
        elif proposed_profile == "estudio_ciberseguridad":
            print("\n[ARIS] Perfil estudio_ciberseguridad detectado.")
            print("La v1 todavía no ejecuta este perfil; queda preparado para la siguiente fase.\n")
        else:
            print("\n[ARIS] Perfil no reconocido. Usa uno de los perfiles válidos.\n")


if __name__ == "__main__":
    main()