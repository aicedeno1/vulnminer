import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.descubrimiento import (LENGUAJES_SIN_MODELO, RAIZ_SERVICIO, descubrir, listar_microservicios,
                                      microservicio_de)


def crear(raiz: Path, archivos) -> None:
    contenidos = archivos if isinstance(archivos, dict) else {ruta: "x = 1\n" for ruta in archivos}
    for ruta, texto in contenidos.items():
        destino = raiz / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")


def por_archivo(archivos: list[dict]) -> dict:
    return {a["relativa"]: a["microservicio"] for a in archivos}


class Microservicios(unittest.TestCase):
    def test_servicios_dentro_de_services_con_marcadores(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["services/user-service/requirements.txt", "services/user-service/src/app.py",
                         "services/product-service/package.json", "services/product-service/server.js",
                         "gateway/package.json", "gateway/index.js", "docker-compose.yml"])
            servicios = por_archivo(descubrir(raiz))
            self.assertEqual(servicios["services/user-service/src/app.py"], "services/user-service")
            self.assertEqual(servicios["services/product-service/server.js"], "services/product-service")
            self.assertEqual(servicios["gateway/index.js"], "gateway")
            self.assertEqual(servicios["docker-compose.yml"], RAIZ_SERVICIO)
            self.assertEqual(listar_microservicios(descubrir(raiz)),
                             ["gateway", "services/product-service", "services/user-service"])

    def test_el_codigo_compartido_en_la_raiz_escaneada_cuenta_como_servicio(self):   # M6: servicios/common/
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "servicios"
            crear(raiz, ["orders/requirements.txt", "orders/app.py", "common/security.py", "common/http.js",
                         "Shared/util.py", "tests/test_x.py", "scripts/util.py"])
            archivos = descubrir(raiz)
            servicios = por_archivo(archivos)
            self.assertEqual((servicios["common/security.py"], servicios["common/http.js"]), ("common", "common"))
            self.assertEqual(servicios["Shared/util.py"], "Shared")   # sin distinguir mayúsculas
            self.assertEqual(servicios["orders/app.py"], "orders")
            self.assertIsNone(servicios["tests/test_x.py"])   # sin marcador ni nombre compartido, sigue fuera
            self.assertIsNone(servicios["scripts/util.py"])
            self.assertEqual(listar_microservicios(archivos), ["Shared", "common", "orders"])

    def test_las_variantes_de_dockerfile_se_descubren(self):   # M6: Dockerfile.node y Dockerfile.python
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "servicios"
            crear(raiz, ["orders/requirements.txt", "Dockerfile.node", "Dockerfile.python", "api.Dockerfile",
                         "Dockerfile", "LEEME.txt"])
            archivos = {a["relativa"]: a for a in descubrir(raiz)}
            for nombre in ("Dockerfile.node", "Dockerfile.python", "api.Dockerfile", "Dockerfile"):
                with self.subTest(nombre=nombre):
                    self.assertEqual((archivos[nombre]["lenguaje"], archivos[nombre]["microservicio"]),
                                     ("dockerfile", RAIZ_SERVICIO))
            self.assertNotIn("LEEME.txt", archivos)

    def test_carpeta_contenedora_sin_marcadores(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["services/auth/app.py", "services/catalog/main.js"])
            self.assertEqual(listar_microservicios(descubrir(raiz)), ["services/auth", "services/catalog"])

    def test_carpetas_que_construye_el_docker_compose(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, {"docker-compose.yml": ("services:\n  gateway:\n    build: ./api-gateway\n"
                                                "  orders:\n    build:\n      context: \"./order-service\"\n"
                                                "      dockerfile: Dockerfile.dev\n"
                                                "  db:\n    image: postgres\n"),
                         "api-gateway/index.js": "x = 1\n", "order-service/app/main.py": "x = 1\n",
                         "docs/ejemplo.py": "x = 1\n"})
            servicios = por_archivo(descubrir(raiz))
            self.assertEqual(servicios["api-gateway/index.js"], "api-gateway")
            self.assertEqual(servicios["order-service/app/main.py"], "order-service")
            self.assertIsNone(servicios["docs/ejemplo.py"])
            self.assertEqual(listar_microservicios(descubrir(raiz)), ["api-gateway", "order-service"])

    def test_la_raiz_nunca_es_un_microservicio(self):
        # Como el propio repositorio de vulnminer: marcadores en la raíz y código suelto en scripts/, src/, tests/.
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "vulnminer"
            crear(raiz, ["requirements.txt", "pyproject.toml", "scripts/inventario.py", "src/vulnminer/cli.py",
                         "tests/test_cli.py", "setup_local.py"])
            archivos = descubrir(raiz)
            self.assertEqual(listar_microservicios(archivos), [])
            self.assertTrue(all(a["microservicio"] is None for a in archivos))

    def test_carpetas_sin_marcador_no_son_microservicios(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["auth_service/requirements.txt", "auth_service/app.py", "scripts/migrar.py"])
            servicios = por_archivo(descubrir(raiz))
            self.assertEqual(servicios["auth_service/app.py"], "auth_service")
            self.assertIsNone(servicios["scripts/migrar.py"])

    def test_node_modules_no_se_recorre(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["api/package.json", "api/server.js", "node_modules/lib/package.json",
                         "node_modules/lib/index.js", "api/node_modules/dep/index.js"])
            archivos = descubrir(raiz)
            self.assertEqual(listar_microservicios(archivos), ["api"])
            self.assertFalse(any("node_modules" in a["relativa"] for a in archivos))

    def test_la_raiz_y_lo_que_queda_fuera_no_inflan_el_conteo(self):
        archivos = [{"microservicio": RAIZ_SERVICIO}, {"microservicio": "a"}, {"microservicio": "b"},
                    {"microservicio": None}]
        self.assertEqual(listar_microservicios(archivos), ["a", "b"])
        self.assertEqual(listar_microservicios([{"microservicio": RAIZ_SERVICIO}]), [])

    def test_microservicio_de(self):
        self.assertEqual(microservicio_de("api/src/app.py", {("api",)}), "api")
        self.assertEqual(microservicio_de("api/front/x.js", {("api",), ("api", "front")}), "api/front")
        self.assertIsNone(microservicio_de("scripts/x.py", {("api",)}))
        self.assertEqual(microservicio_de("docker-compose.yml", set(), "docker-compose"), RAIZ_SERVICIO)
        self.assertEqual(microservicio_de("Dockerfile", set(), "dockerfile"), RAIZ_SERVICIO)
        self.assertIsNone(microservicio_de("setup.py", set(), "python"))


class Archivos(unittest.TestCase):
    def test_rutas_relativas_siempre_con_barra_normal(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["services/auth/src/app.py"])
            self.assertEqual([a["relativa"] for a in descubrir(raiz)], ["services/auth/src/app.py"])

    def test_dependencias_se_descubren_pero_no_son_para_el_modelo(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["api/requirements.txt", "api/package.json", "api/openapi.yml", "api/app.py",
                         "productos/pom.xml", "productos/src/main/resources/application.yml",
                         "productos/src/main/resources/application.properties",
                         "productos/src/main/java/Producto.java"])
            archivos = {a["relativa"]: a for a in descubrir(raiz)}
            lenguajes = {ruta: a["lenguaje"] for ruta, a in archivos.items()}
            self.assertEqual(lenguajes["api/requirements.txt"], "dependencias")
            self.assertEqual(lenguajes["api/package.json"], "dependencias")
            self.assertEqual(lenguajes["api/openapi.yml"], "openapi")
            self.assertEqual(lenguajes["api/app.py"], "python")
            # Spring Boot (§6 del enunciado): se descubren dentro de su microservicio y se cuentan, sin modelo.
            self.assertEqual(lenguajes["productos/pom.xml"], "dependencias")
            self.assertEqual(lenguajes["productos/src/main/resources/application.yml"], "config-spring")
            self.assertEqual(lenguajes["productos/src/main/resources/application.properties"], "config-spring")
            self.assertEqual(lenguajes["productos/src/main/java/Producto.java"], "java")
            self.assertEqual(archivos["productos/src/main/resources/application.yml"]["microservicio"], "productos")
            self.assertEqual(LENGUAJES_SIN_MODELO, {"openapi", "dependencias", "config-spring", "java"})


if __name__ == "__main__":
    unittest.main()
