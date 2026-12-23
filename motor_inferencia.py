import json
from typing import List, Dict, Tuple, Set


class MotorInferencia:
    def __init__(self, ruta_json: str = "conocimiento.json"):
        with open(ruta_json, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)

        self.metadatos = datos.get("metadatos", {})
        self.hechos_iniciales_dict: Dict[str, str] = datos.get("hechos_iniciales", {})
        self.hechos_intermedios_dict: Dict[str, str] = datos.get("hechos_intermedios", {})
        self.reglas: List[Dict] = datos.get("reglas", [])

        # Diccionario unificado para traducir cualquier hecho en el módulo de explicación
        self.diccionario_hechos: Dict[str, str] = {
            **self.hechos_iniciales_dict,
            **self.hechos_intermedios_dict
        }
        for regla in self.reglas:
            if regla["es_diagnostico_final"]:
                self.diccionario_hechos[regla["conclusion"]] = regla["descripcion"]

    def obtener_descripcion_hecho(self, clave_hecho: str) -> str:
        return self.diccionario_hechos.get(clave_hecho, clave_hecho)

    def inferir(self, sintomas_seleccionados: List[str]) -> Tuple[List[Dict], List[Dict], Set[str]]:
        """
        Ejecuta encadenamiento hacia adelante hasta alcanzar un punto fijo
        (cuando no se pueden deducir nuevos hechos).
        """
        base_hechos: Set[str] = set(sintomas_seleccionados)
        reglas_disparadas: Set[str] = set()
        traza_explicacion: List[Dict] = []
        diagnosticos_finales: List[Dict] = []

        iteracion = 0
        nuevo_hecho_deducido = True

        while nuevo_hecho_deducido:
            nuevo_hecho_deducido = False
            iteracion += 1

            for regla in self.reglas:
                regla_id = regla["id"]
                if regla_id in reglas_disparadas:
                    continue

                condiciones_pos = regla.get("condiciones", [])
                condiciones_neg = regla.get("condiciones_negadas", [])

                # Evaluar condiciones positivas y negadas (negación por fallo)
                cumple_positivas = all(cond in base_hechos for cond in condiciones_pos)
                cumple_negadas = all(cond not in base_hechos for cond in condiciones_neg)

                if cumple_positivas and cumple_negadas:
                    conclusion = regla["conclusion"]
                    base_hechos.add(conclusion)
                    reglas_disparadas.add(regla_id)
                    nuevo_hecho_deducido = True

                    # Guardar paso detallado para el módulo de explicación
                    traza_explicacion.append({
                        "iteracion": iteracion,
                        "regla_id": regla_id,
                        "subsistema": regla.get("subsistema", "General"),
                        "descripcion": regla["descripcion"],
                        "condiciones_cumplidas": [
                            {"id": c, "texto": self.obtener_descripcion_hecho(c)}
                            for c in condiciones_pos
                        ],
                        "condiciones_descartadas": [
                            {"id": c, "texto": self.obtener_descripcion_hecho(c)}
                            for c in condiciones_neg
                        ],
                        "hecho_deducido_id": conclusion,
                        "hecho_deducido_texto": self.obtener_descripcion_hecho(conclusion),
                        "es_final": regla["es_diagnostico_final"]
                    })

                    if regla["es_diagnostico_final"]:
                        diagnosticos_finales.append(regla)

        return diagnosticos_finales, traza_explicacion, base_hechos