import json
from src.agent import derivacion

def test_derivar_registra_ticket(tmp_path, monkeypatch):
    ruta = tmp_path / "cola.jsonl"
    monkeypatch.setattr(derivacion, "RUTA_COLA", str(ruta))
    tid = derivacion.derivar("T-1", "CLI-001", "mi correo es ana@correo.cl",
                             {"motivo": "pedido_no_autorizado"})
    linea = json.loads(ruta.read_text(encoding="utf-8").strip())
    assert linea["ticket_id"] == tid
    assert "[EMAIL]" in linea["resumen_mensaje"]