import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.descubrimiento import (LENGUAJES_SIN_MODELO, RAIZ_SERVICIO, SIN_SERVICIO, descubrir,
                                      listar_microservicios, microservicio_de, motivo_exclusion)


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


class Exclusiones(unittest.TestCase):
    """Archivos de código de un microservicio que dan ruido: se marcan con `excluido` y la CLI no los analiza."""

    def test_motivos(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, {"api/package.json": "{}", "api/server.js": "x = 1\n",
                         "api/public/jquery.min.js": "x = 1\n", "api/public/app.bundle.js": "x = 1\n",
                         "api/public/vendor/raphael.js": "x = 1\n",
                         "api/tests/helpers.py": "x = 1\n", "api/test_api.py": "x = 1\n", "api/api_test.py": "x = 1\n",
                         "api/src/users.spec.ts": "x = 1\n", "api/src/users.test.js": "x = 1\n",
                         "api/migrations/0001_initial.py": "x = 1\n", "api/proto/service_pb2.py": "x = 1\n",
                         "api/src/tipos.d.ts": "x = 1\n",
                         "api/public/bundle_largo.js": "var a=" + "1+" * 800 + "1;\n"})
            motivos = {a["relativa"]: a["excluido"] for a in descubrir(raiz)}
            self.assertIsNone(motivos["api/server.js"])
            self.assertEqual(motivos["api/public/jquery.min.js"], "minificado")
            self.assertEqual(motivos["api/public/app.bundle.js"], "minificado")
            self.assertEqual(motivos["api/public/bundle_largo.js"], "minificado")  # por contenido: línea de 1 600 caracteres
            self.assertEqual(motivos["api/public/vendor/raphael.js"], "vendor")
            for archivo in ("api/tests/helpers.py", "api/test_api.py", "api/api_test.py", "api/src/users.spec.ts",
                            "api/src/users.test.js"):
                self.assertEqual(motivos[archivo], "pruebas", archivo)
            self.assertEqual(motivos["api/migrations/0001_initial.py"], "migraciones")
            self.assertEqual(motivos["api/proto/service_pb2.py"], "generado")
            self.assertEqual(motivos["api/src/tipos.d.ts"], "generado")

    def test_las_configuraciones_nunca_se_excluyen(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["api/tests/Dockerfile", "api/vendor/requirements.txt", "api/package.json"])
            self.assertTrue(all(a["excluido"] is None for a in descubrir(raiz)))

    def test_un_nombre_parecido_no_es_una_prueba(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, ["api/package.json", "api/attestation.js", "api/contest.py", "api/latest/app.py"])
            self.assertTrue(all(a["excluido"] is None for a in descubrir(raiz)))

    def test_motivo_exclusion_sin_ruta_no_lee_contenido(self):
        self.assertIsNone(motivo_exclusion(("api",), "app.js", "javascript"))
        self.assertEqual(motivo_exclusion(("api", "Tests"), "app.js", "javascript"), "pruebas")

    def test_recursos_del_navegador_y_librerias_de_terceros(self):
        """jquery, bootstrap, three.js… sin minificar ni en vendor/ no son código del servicio."""
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "tienda"
            crear(raiz, {"web/package.json": "{}",
                         "web/static/jquery/jquery.js": "x = 1\n", "web/static/bootstrap/js/bootstrap.js": "x = 1\n",
                         "web/public/js/angular-route.js": "x = 1\n", "web/src/assets/private/three.js": "x = 1\n",
                         "web/src/assets/tipos.ts": "x = 1\n", "web/static/materialize.js": "x = 1\n",
                         "web/lib/jquery-3.3.1.js": "x = 1\n", "web/js/jquery.sparkline.js": "x = 1\n",
                         "web/src/server.js": "x = 1\n", "web/src/bootstrap.js": "x = 1\n", "web/src/three.ts": "x = 1\n",
                         "web/src/jqueryish.js": "x = 1\n", "web/static/helpers.py": "x = 1\n", "web/static/Dockerfile": "FROM x\n"})
            motivos = {a["relativa"]: a["excluido"] for a in descubrir(raiz)}
            for archivo in ("web/static/bootstrap/js/bootstrap.js", "web/public/js/angular-route.js",
                            "web/src/assets/private/three.js", "web/src/assets/tipos.ts"):
                self.assertEqual(motivos[archivo], "estaticos", archivo)
            self.assertEqual(motivos["web/static/jquery/jquery.js"], "libreria")  # el nombre de la librería manda sobre la carpeta
            self.assertEqual(motivos["web/static/materialize.js"], "libreria")
            for archivo in ("web/lib/jquery-3.3.1.js", "web/js/jquery.sparkline.js"):
                self.assertEqual(motivos[archivo], "libreria", archivo)
            # Un `bootstrap.js` o `three.ts` fuera de las carpetas estáticas puede ser el arranque de la aplicación: se analiza.
            for archivo in ("web/src/server.js", "web/src/bootstrap.js", "web/src/three.ts", "web/src/jqueryish.js",
                            "web/static/helpers.py", "web/static/Dockerfile"):
                self.assertIsNone(motivos[archivo], archivo)

    def test_el_motivo_nuevo_se_informa(self):
        self.assertEqual(motivo_exclusion(("api", "public"), "app.js", "javascript"), "estaticos")
        self.assertEqual(motivo_exclusion(("api", "Static"), "app.js", "javascript"), "estaticos")  # sin distinguir mayúsculas
        self.assertEqual(motivo_exclusion(("api",), "jquery.min.js", "javascript"), "minificado")  # lo anterior no cambia
        self.assertEqual(motivo_exclusion(("api", "vendor"), "jquery.js", "javascript"), "vendor")
        self.assertIsNone(motivo_exclusion(("api", "public"), "app.py", "python"))


class CodigoFueraDeServicios(unittest.TestCase):
    """`incluir_todo` (--analyze-all): el código que no es de ningún microservicio se agrupa en SIN_SERVICIO."""

    def test_por_defecto_el_codigo_suelto_queda_fuera(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "monolito"
            crear(raiz, ["requirements.txt", "manage.py", "app/views.py", "Dockerfile"])
            por_defecto = por_archivo(descubrir(raiz))
            self.assertIsNone(por_defecto["app/views.py"])
            self.assertIsNone(por_defecto["manage.py"])
            self.assertEqual(listar_microservicios(descubrir(raiz)), [])

    def test_con_incluir_todo_el_codigo_suelto_se_analiza(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "monolito"
            crear(raiz, ["requirements.txt", "manage.py", "app/views.py", "Dockerfile", "api/package.json", "api/x.js"])
            servicios = por_archivo(descubrir(raiz, incluir_todo=True))
            self.assertEqual(servicios["app/views.py"], SIN_SERVICIO)
            self.assertEqual(servicios["manage.py"], SIN_SERVICIO)
            self.assertEqual(servicios["api/x.js"], "api")           # un servicio real no cambia
            self.assertEqual(servicios["Dockerfile"], RAIZ_SERVICIO)  # el despliegue sigue siendo la raíz
            self.assertIsNone(servicios["requirements.txt"])         # las dependencias no son código
            self.assertEqual(listar_microservicios(descubrir(raiz, incluir_todo=True)), [SIN_SERVICIO, "api"])

    def test_microservicio_de_con_incluir_todo(self):
        self.assertEqual(microservicio_de("scripts/x.py", {("api",)}, "python", incluir_todo=True), SIN_SERVICIO)
        self.assertIsNone(microservicio_de("scripts/x.txt", {("api",)}, "dependencias", incluir_todo=True))
        self.assertIsNone(microservicio_de("scripts/x.py", {("api",)}, "python"))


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
