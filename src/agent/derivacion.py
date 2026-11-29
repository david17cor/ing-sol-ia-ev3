# src/agent/derivacion.py
import json, os, time, uuid
from src.observability.privacy import enmascarar

RUTA_COLA = "data/logs/cola_derivaciones.jsonl"

def derivar(caso_id, cliente_id, mensaje, resultado):
    """Registra un caso escalado para atención humana. No modifica el resultado del pipeline."""
    ticket = {
        "ticket_id": uuid.uuid4().hex[:8],
        "caso_id": caso_id,
        "cliente_id": cliente_id,
        "motivo": resultado.get("motivo"),
        "intencion": resultado.get("intencion"),
        "prioridad": resultado.get("prioridad"),
        "resumen_mensaje": enmascarar(mensaje)[:200],
        "creado": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    os.makedirs(os.path.dirname(RUTA_COLA), exist_ok=True)
    with open(RUTA_COLA, "a", encoding="utf-8") as f:
        f.write(json.dumps(ticket, ensure_ascii=False) + "\n")
    return ticket["ticket_id"]