"""F5: formato, contrato, confidencialidad y fallos de envío; ninguna prueba usa red."""
import contextlib
import copy
import io
from http.client import HTTPException, IncompleteRead
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock as Mock, patch
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "ci"))
import notificar_telegram as telegram


def report():
    return {"commit": "a" * 40, "resultado_general": "vulnerabilidades", "bloqueantes": 1, "hallazgos": [
        {"archivo": "orders/app.py", "linea": 12, "microservicio": "orders", "severidad": "alta",
         "categorias_owasp_2025": ["A05:2025"], "categorias_api_2023": [],
         "fragmento": "CODIGO_PRIVADO", "evidencia": "SECRETO_PRIVADO", "linea_codigo": "LINEA_PRIVADA"}]}


class Telegram(unittest.TestCase):
    def test_alerta_prioriza_bloqueante_y_distingue_servicios(self):
        data = report()
        data["microservicios_modificados"] = ["users", "orders"]
        item = data["hallazgos"][0]
        item["bloqueante"] = True
        data["hallazgos"] += [dict(item, archivo="a.py", bloqueante=False)] * 8
        text = telegram.build_message(data, self.env)
        for expected in ["MERGE BLOQUEADO", "modificados: orders, users", "con hallazgos: orders\n",
                         "Advertencias: 8", "orders/app.py:12"]:
            self.assertIn(expected, text)

    def test_error_usa_sha_del_pr_si_falta_commit(self):
        event = {"pull_request": {"head": {"sha": "b" * 40}}}
        for fields in ({}, {"commit": None}):
            data = dict(fields, resultado_general="error", bloqueantes=0, hallazgos=[])
            text = telegram.build_message(data, self.env, event)
            self.assertIn("BLOQUEO PREVENTIVO", text)
            self.assertIn("b" * 40, text)
            self.assertNotIn("Total de vulnerabilidades", text)
        with self.assertRaises(ValueError):
            telegram.build_message(dict(report(), commit=None), self.env)

    def test_error_no_indica_cero_hallazgos(self):
        text = telegram.build_message(dict(report(), resultado_general="error", bloqueantes=0,
                                           hallazgos=[], error="privado"), self.env)
        self.assertIn("BLOQUEO PREVENTIVO", text)
        self.assertNotIn("privado", text)
        self.assertNotIn("Total de vulnerabilidades detectadas", text)

    def test_exitoso_sin_lista_de_modificados(self):
        text = telegram.build_message(dict(report(), resultado_general="exitoso", bloqueantes=0), self.env)
        self.assertIn("Sin bloqueantes de seguridad", text)
        self.assertNotIn("MERGE BLOQUEADO", text)
        self.assertNotIn("Microservicios modificados", text)

    def test_modificados_invalidos(self):
        with self.assertRaises(ValueError):
            telegram.build_message(dict(report(), microservicios_modificados=[{}]), self.env)

    def test_reporte_ausente_con_sha_envia_aviso_preventivo(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(telegram, "send_message") as send:
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(telegram.main(["--reporte", str(Path(directory) / "ausente.json")], self.env), 0)
            text = send.call_args.args[0]
            self.assertIn("BLOQUEO PREVENTIVO", text)
            self.assertIn(self.env["GITHUB_SHA"], text)
            self.assertNotIn("Total de vulnerabilidades", text)

    def test_reporte_ausente_sin_sha_no_envia_y_explica_la_ausencia(self):
        with tempfile.TemporaryDirectory() as directory:
            output = io.StringIO()
            with patch.object(telegram, "send_message") as send, contextlib.redirect_stderr(output):
                self.assertEqual(telegram.main(["--reporte", str(Path(directory) / "ausente.json")], {}), 2)
                send.assert_not_called()
            self.assertIn("análisis sin resultado disponible", output.getvalue())

    def test_dry_run_en_consola_cp1252(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "reporte.json"
            value = report()
            value["hallazgos"][0]["archivo"] = "📁/app.py"
            path.write_text(json.dumps(value), encoding="utf-8")
            raw = io.BytesIO()
            stream = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
            with contextlib.redirect_stdout(stream), patch.object(telegram, "send_message") as send:
                self.assertEqual(telegram.main(["--reporte", str(path), "--dry-run"], {}), 0)
                send.assert_not_called()
            stream.flush()
            self.assertIn("Estado: Integración rechazada", raw.getvalue().decode("cp1252"))
            stream.detach()

    def test_error_de_protocolo_en_apertura_y_lectura_no_filtra_detalles(self):
        for phase in ("open", "read"):
            opener = Mock()
            if phase == "open":
                opener.open.side_effect = HTTPException("TOKEN_PRIVADO")
            else:
                opener.open.return_value.__enter__.return_value.read.side_effect = IncompleteRead(b"TOKEN_PRIVADO")
            with self.subTest(phase=phase), self.assertRaises(telegram.NotificationError) as error:
                telegram.send_message("mensaje", "123:token_Prueba", "-456", opener)
            self.assertNotIn("TOKEN_PRIVADO", str(error.exception))

    def setUp(self):
        self.env = {"GITHUB_REPOSITORY": "equipo/repo", "GITHUB_ACTOR": "stefany", "GITHUB_RUN_ID": "456",
                    "GITHUB_HEAD_REF": "feature/st-f4", "GITHUB_BASE_REF": "dev", "GITHUB_SHA": "a" * 40}

    def test_mensaje_contiene_los_datos_y_ubicacion(self):
        text = telegram.build_message(report(), self.env, {"number": 12})
        for expected in ["equipo/repo", "Desarrollador: stefany", "a" * 40, "Pull Request: #12", "Integración: feature/st-f4 -> dev", "orders",
                         "Total de vulnerabilidades detectadas: 1", "Bloqueantes: 1", "Vulnerabilidad 1: Inyección (A05:2025 / alta)", "A05:2025", "alta", "vulnerabilidades",
                         "https://github.com/equipo/repo/actions/runs/456", "orders/app.py:12"]:
            self.assertIn(expected, text)

    def test_no_incluye_codigo_ni_secretos(self):
        value = report()
        value["hallazgos"][0]["archivo"] = "123:token_Privado.py"
        text = telegram.build_message(value, {**self.env, "TELEGRAM_BOT_TOKEN": "123:token_Privado"})
        for secret in ["CODIGO_PRIVADO", "SECRETO_PRIVADO", "LINEA_PRIVADA", "123:token_Privado"]:
            self.assertNotIn(secret, text)
        self.assertIn("[redactado]", text)

    def test_limite_telegram_con_unicode_y_muchos_hallazgos(self):
        value = report()
        value["hallazgos"] = [copy.deepcopy(value["hallazgos"][0]) for _ in range(500)]
        for finding in value["hallazgos"]:
            finding["archivo"] = "📁" * 5000
        text = telegram.build_message(value, self.env)
        self.assertLessEqual(len(text.encode("utf-16-le")) // 2, 4096)
        self.assertIn("492 hallazgos más", text)
        self.assertIn("Enlace:", text)

    def test_reporte_legacy_no_se_inventa_resultado_exitoso(self):
        with self.assertRaises(ValueError):
            telegram.validate_report({"hallazgos": []})

    def test_rechaza_contradicciones_y_tipos_invalidos(self):
        for key, value in [("resultado_general", "exitoso"), ("bloqueantes", True), ("bloqueantes", -1),
                           ("bloqueantes", 2), ("commit", ""), ("hallazgos", {})]:
            with self.subTest(field=key, value=value), self.assertRaises(ValueError):
                telegram.validate_report({**report(), key: value})

    def test_evento_pr_usa_sha_de_la_rama_no_merge_sintetico(self):
        event = {"pull_request": {"number": 2, "head": {"sha": "a" * 40, "ref": "feature/st-f5"}, "base": {"ref": "dev"}}}
        self.assertIn("feature/st-f5", telegram.build_message(report(), {**self.env, "GITHUB_SHA": "b" * 40}, event))
        with self.assertRaises(ValueError):
            telegram.build_message(report(), {**self.env, "GITHUB_SHA": "b" * 40})

    def test_envio_https_json_sin_parse_mode_y_con_timeout(self):
        opener = Mock()
        response = opener.open.return_value.__enter__.return_value
        response.status = 200
        response.read.return_value = b'{"ok":true}'
        telegram.send_message("<texto>&", "123:token_Prueba", "-456", opener)
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.telegram.org/bot123:token_Prueba/sendMessage")
        self.assertEqual(opener.open.call_args.kwargs["timeout"], 10)
        payload = json.loads(request.data)
        self.assertEqual(payload["text"], "<texto>&")
        self.assertNotIn("parse_mode", payload)

    def test_no_sigue_redirecciones(self):
        self.assertIsNone(telegram.NoRedirect().redirect_request(None, None, 302, "", {}, "https://otro.test"))

    def test_error_http_no_revela_token(self):
        opener = Mock()
        opener.open.side_effect = HTTPError("https://api.telegram.org/bot123:PRIVADO/sendMessage", 401, "PRIVADO", {}, None)
        with self.assertRaises(telegram.NotificationError) as error:
            telegram.send_message("mensaje", "123:PRIVADO", "-456", opener)
        self.assertEqual(str(error.exception), "Telegram devolvió HTTP 401")

    def test_fallos_red_y_respuesta_invalida(self):
        opener = Mock()
        for error in [URLError("token_privado"), TimeoutError("token_privado")]:
            opener.open.side_effect = error
            with self.assertRaisesRegex(telegram.NotificationError, "No se pudo confirmar"):
                telegram.send_message("mensaje", "123:PRIVADO", "-456", opener)
        opener.open.side_effect = None
        response = opener.open.return_value.__enter__.return_value
        response.status = 200
        for raw in [b'{"ok": false}', b'invalido', b'[]', b'x' * 65537]:
            response.read.return_value = raw
            with self.assertRaises(telegram.NotificationError):
                telegram.send_message("mensaje", "123:PRIVADO", "-456", opener)

    def test_dry_run_no_necesita_secretos_ni_hace_red(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "reporte.json"
            path.write_text(json.dumps(report()), encoding="utf-8")
            with patch.object(telegram, "send_message") as send, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(telegram.main(["--reporte", str(path), "--dry-run"], self.env), 0)
                send.assert_not_called()

    def test_e12_fallo_no_modifica_reporte_ni_filtra_excepcion(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "reporte.json"
            original = json.dumps(report())
            path.write_text(original, encoding="utf-8")
            output = io.StringIO()
            with patch.object(telegram, "send_message", side_effect=telegram.NotificationError("Telegram devolvió HTTP 401")), contextlib.redirect_stderr(output):
                self.assertEqual(telegram.main(["--reporte", str(path)], self.env), 1)
            self.assertIn("El resultado del análisis no cambia", output.getvalue())
            self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_entrada_invalida_sale_dos_sin_envio(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "reporte.json"
            path.write_text('{"hallazgos": []}', encoding="utf-8")
            with patch.object(telegram, "send_message") as send, contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(telegram.main(["--reporte", str(path)], self.env), 2)
                send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
