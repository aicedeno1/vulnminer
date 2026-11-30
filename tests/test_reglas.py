"""Reglas de análisis estático complementario (RF04): detectan el patrón inseguro y no su versión corregida."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vulnminer.reglas import indicadores


def ids(codigo: str, lenguaje: str = "python") -> set[str]:
    return {i["regla"] for i in indicadores(list(enumerate(codigo.split("\n"), 1)), lenguaje)}


class Reglas(unittest.TestCase):
    def test_vulnerable_frente_a_corregido(self):
        casos = [  # (vulnerable, corregido, lenguaje, regla)
            ("subprocess.check_output(request.args['c'], shell=True)", "subprocess.check_output(['ping', host])",
             "python", "ejecucion_de_comandos"),
            ("cur.execute(\"SELECT * FROM t WHERE id = '\" + uid + \"'\")",
             "cur.execute('SELECT * FROM t WHERE id = %s', (uid,))", "python", "sql_concatenado"),
            ("return requests.get(request.args['url']).text", "return requests.get(API_URL).text", "python",
             "peticion_a_url_del_usuario"),
            ("const data = jwt.decode(token);", "const data = jwt.verify(token, process.env.KEY);", "javascript",
             "jwt_sin_verificar"),
            ("h = hashlib.md5(pw.encode())", "h = bcrypt.hashpw(pw.encode(), bcrypt.gensalt())", "python",
             "cripto_debil"),
            ("FROM node:20\nRUN npm ci\nCMD node app.js", "FROM node:20\nUSER node\nCMD node app.js", "dockerfile",
             "contenedor_privilegiado"),
        ]
        for vulnerable, corregido, lenguaje, regla in casos:
            with self.subTest(regla=regla):
                self.assertIn(regla, ids(vulnerable, lenguaje))
                self.assertNotIn(regla, ids(corregido, lenguaje))

    def test_trae_linea_cwe_y_categorias(self):
        [indicador] = indicadores([(10, "def f():"), (11, "    os.system('ping ' + host)")], "python")
        self.assertEqual((indicador["linea"], indicador["cwe"], indicador["categorias"]), (11, "CWE-78", ["A05:2025"]))


if __name__ == "__main__":
    unittest.main()
