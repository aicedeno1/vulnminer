import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.descubrimiento import (LENGUAJES_SIN_MODELO, RAIZ_SERVICIO, descubrir, listar_microservicios,
                                      microservicio_de)


def crear(raiz: Path, archivos: list[str]) -> None:
    for ruta in archivos:
        destino = raiz / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text("x = 1\n", encoding="utf-8")


def por_archivo(archivos: list[dict]) -> dict:
    return {a["relativa"]: a["microservicio"] for a in archivos}


class Microservicios(unittest.TestCase):
    def test_servicios_dentro_de_services_con_marcadores(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["services/user-service/requirements.txt", "services/user-service/src/app.py",
                         "services/product-service/package.json", "services/product-service/server.js",
                         "gateway/index.js", "docker-compose.yml"])
            servicios = por_archivo(descubrir(raiz))
            self.assertEqual(servicios["services/user-service/src/app.py"], "services/user-service")
            self.assertEqual(servicios["services/product-service/server.js"], "services/product-service")
            self.assertEqual(servicios["gateway/index.js"], "gateway")
            self.assertEqual(servicios["docker-compose.yml"], RAIZ_SERVICIO)
            self.assertEqual(listar_microservicios(descubrir(raiz)),
                             ["gateway", "services/product-service", "services/user-service"])

    def test_carpeta_contenedora_sin_marcadores(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["services/auth/app.py", "services/catalog/main.js"])
            self.assertEqual(listar_microservicios(descubrir(raiz)), ["services/auth", "services/catalog"])

    def test_carpetas_de_primer_nivel_sin_marcadores(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["auth_service/app.py", "auth_service/models/user.py", "catalog_service/utils.py"])
            servicios = por_archivo(descubrir(raiz))
            self.assertEqual(set(servicios.values()), {"auth_service", "catalog_service"})

    def test_proyecto_de_un_solo_servicio_con_marcador_en_la_raiz(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "mi-api"
            crear(raiz, ["requirements.txt", "app.py", "src/util.py", "src/db/conexion.py"])
            self.assertEqual(set(por_archivo(descubrir(raiz)).values()), {"mi-api"})

    def test_un_marcador_en_node_modules_no_crea_un_servicio(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["api/server.js", "node_modules/lib/package.json", "node_modules/lib/index.js"])
            self.assertEqual(set(por_archivo(descubrir(raiz)).values()), {"api"})

    def test_archivos_sueltos_de_la_raiz_no_inflan_el_conteo(self):
        archivos = [{"microservicio": RAIZ_SERVICIO}, {"microservicio": "a"}, {"microservicio": "b"}]
        self.assertEqual(listar_microservicios(archivos), ["a", "b"])
        self.assertEqual(listar_microservicios([{"microservicio": RAIZ_SERVICIO}]), [RAIZ_SERVICIO])

    def test_microservicio_de_sin_marcadores_usa_la_carpeta_de_primer_nivel(self):
        self.assertEqual(microservicio_de("api/app.py"), "api")
        self.assertEqual(microservicio_de("app.py"), RAIZ_SERVICIO)


class Archivos(unittest.TestCase):
    def test_rutas_relativas_siempre_con_barra_normal(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["services/auth/src/app.py"])
            self.assertEqual([a["relativa"] for a in descubrir(raiz)], ["services/auth/src/app.py"])

    def test_dependencias_se_descubren_pero_no_son_para_el_modelo(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["api/requirements.txt", "api/package.json", "api/openapi.yml", "api/app.py"])
            lenguajes = {a["relativa"]: a["lenguaje"] for a in descubrir(raiz)}
            self.assertEqual(lenguajes["api/requirements.txt"], "dependencias")
            self.assertEqual(lenguajes["api/package.json"], "dependencias")
            self.assertEqual(lenguajes["api/openapi.yml"], "openapi")
            self.assertEqual(lenguajes["api/app.py"], "python")
            self.assertEqual(LENGUAJES_SIN_MODELO, {"openapi", "dependencias"})


if __name__ == "__main__":
    unittest.main()
