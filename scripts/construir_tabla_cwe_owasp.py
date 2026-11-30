#!/usr/bin/env python3
"""A5 · Tabla de correspondencias CWE–OWASP (Top 10:2025 y API Security Top 10:2023).

Los datos de abajo se copiaron el 23-nov-2026 de las páginas OFICIALES de OWASP:
  * Top 10:2025: sección «List of Mapped CWEs» de https://top10.owasp.org/2025/<categoría>
  * API Top 10 2023: referencias «External» que citan un CWE en https://api-security.owasp.org/editions/2023/en/<categoría>/
Las erratas de las propias páginas se corrigen con MITRE y se anotan en la columna `nota` (ver NOTAS).

Genera:
  docs/owasp/tabla_cwe_owasp.csv          una fila por (categoría, CWE): las 20 categorías
  docs/owasp/tabla_temas_cwe_owasp.csv    los temas del dataset_v0 contrastados con la tabla (¿respaldadas por un CWE?)
  docs/owasp/candidatos_codeql_por_cwe.csv carpetas de CodeQL aún sin usar que la tabla respalda para categorías evaluadas
                                    (solo si data/external/codeql existe)

Uso:  python scripts/construir_tabla_cwe_owasp.py
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from vulnminer.fragmentos import contar_marcas  # noqa: E402

DOCS = RAIZ / "docs" / "owasp"
EXT_CODIGO = {".py", ".js", ".jsx", ".mjs", ".ts", ".tsx"}
EVALUADAS = ["A01:2025", "A02:2025", "A04:2025", "A05:2025", "A07:2025", "API2:2023", "API4:2023", "API7:2023", "API8:2023"]
URL_T10 = "https://top10.owasp.org/2025/"
URL_API = "https://api-security.owasp.org/editions/2023/en/"

# código: (nombre oficial, nombre en español del PDF, página, estado según el Excel del equipo)
CATEGORIAS = {
    "A01:2025": ("Broken Access Control", "Pérdida de control de acceso", "A01_2025-Broken_Access_Control", "evaluada"),
    "A02:2025": ("Security Misconfiguration", "Configuración de seguridad incorrecta", "A02_2025-Security_Misconfiguration", "evaluada"),
    "A03:2025": ("Software Supply Chain Failures", "Fallas en la cadena de suministro de software", "A03_2025-Software_Supply_Chain_Failures", "no evaluada"),
    "A04:2025": ("Cryptographic Failures", "Fallas criptográficas", "A04_2025-Cryptographic_Failures", "evaluada"),
    "A05:2025": ("Injection", "Inyección", "A05_2025-Injection", "evaluada"),
    "A06:2025": ("Insecure Design", "Diseño inseguro", "A06_2025-Insecure_Design", "no evaluada"),
    "A07:2025": ("Authentication Failures", "Fallas de autenticación", "A07_2025-Authentication_Failures", "evaluada"),
    "A08:2025": ("Software or Data Integrity Failures", "Fallas en la integridad del software o de los datos", "A08_2025-Software_or_Data_Integrity_Failures", "no evaluada (reemplazo)"),
    "A09:2025": ("Security Logging and Alerting Failures", "Fallas en el registro, alerta y monitoreo de seguridad", "A09_2025-Security_Logging_and_Alerting_Failures", "no evaluada"),
    "A10:2025": ("Mishandling of Exceptional Conditions", "Manejo inadecuado de condiciones excepcionales", "A10_2025-Mishandling_of_Exceptional_Conditions", "no evaluada (reemplazo)"),
    "API1:2023": ("Broken Object Level Authorization", "Autorización incorrecta a nivel de objeto", "0xa1-broken-object-level-authorization", "no evaluada"),
    "API2:2023": ("Broken Authentication", "Autenticación incorrecta", "0xa2-broken-authentication", "evaluada"),
    "API3:2023": ("Broken Object Property Level Authorization", "Autorización incorrecta a nivel de propiedades del objeto", "0xa3-broken-object-property-level-authorization", "no evaluada (sin datos)"),
    "API4:2023": ("Unrestricted Resource Consumption", "Consumo ilimitado de recursos", "0xa4-unrestricted-resource-consumption", "evaluada"),
    "API5:2023": ("Broken Function Level Authorization", "Autorización incorrecta a nivel de función", "0xa5-broken-function-level-authorization", "no evaluada"),
    "API6:2023": ("Unrestricted Access to Sensitive Business Flows", "Acceso ilimitado a flujos de negocio sensibles", "0xa6-unrestricted-access-to-sensitive-business-flows", "no evaluada"),
    "API7:2023": ("Server Side Request Forgery", "Falsificación de solicitudes del lado del servidor", "0xa7-server-side-request-forgery", "evaluada"),
    "API8:2023": ("Security Misconfiguration", "Configuración de seguridad incorrecta", "0xa8-security-misconfiguration", "evaluada"),
    "API9:2023": ("Improper Inventory Management", "Gestión inadecuada del inventario de API", "0xa9-improper-inventory-management", "no evaluada"),
    "API10:2023": ("Unsafe Consumption of APIs", "Consumo inseguro de API", "0xaa-unsafe-consumption-of-apis", "no evaluada"),
}

# Total de CWE que dice cada página del Top 10 (las verificaciones del script comparan con esto).
TOTAL_PAGINA = {"A01:2025": 40, "A02:2025": 16, "A03:2025": 6, "A04:2025": 32, "A05:2025": 37, "A06:2025": 39,
                "A07:2025": 36, "A08:2025": 14, "A09:2025": 5, "A10:2025": 24}

LISTAS_TOP10 = {
    "A01:2025": """CWE-22 | Improper Limitation of a Pathname to a Restricted Directory ('Path Traversal')
CWE-23 | Relative Path Traversal
CWE-36 | Absolute Path Traversal
CWE-59 | Improper Link Resolution Before File Access ('Link Following')
CWE-61 | UNIX Symbolic Link (Symlink) Following
CWE-65 | Windows Hard Link
CWE-200 | Exposure of Sensitive Information to an Unauthorized Actor
CWE-201 | Exposure of Sensitive Information Through Sent Data
CWE-219 | Storage of File with Sensitive Data Under Web Root
CWE-276 | Incorrect Default Permissions
CWE-281 | Improper Preservation of Permissions
CWE-282 | Improper Ownership Management
CWE-283 | Unverified Ownership
CWE-284 | Improper Access Control
CWE-285 | Improper Authorization
CWE-352 | Cross-Site Request Forgery (CSRF)
CWE-359 | Exposure of Private Personal Information to an Unauthorized Actor
CWE-377 | Insecure Temporary File
CWE-379 | Creation of Temporary File in Directory with Insecure Permissions
CWE-402 | Transmission of Private Resources into a New Sphere ('Resource Leak')
CWE-424 | Improper Protection of Alternate Path
CWE-425 | Direct Request ('Forced Browsing')
CWE-441 | Unintended Proxy or Intermediary ('Confused Deputy')
CWE-497 | Exposure of Sensitive System Information to an Unauthorized Control Sphere
CWE-538 | Insertion of Sensitive Information into Externally-Accessible File or Directory
CWE-540 | Inclusion of Sensitive Information in Source Code
CWE-548 | Exposure of Information Through Directory Listing
CWE-552 | Files or Directories Accessible to External Parties
CWE-566 | Authorization Bypass Through User-Controlled SQL Primary Key
CWE-601 | URL Redirection to Untrusted Site ('Open Redirect')
CWE-615 | Inclusion of Sensitive Information in Source Code Comments
CWE-639 | Authorization Bypass Through User-Controlled Key
CWE-668 | Exposure of Resource to Wrong Sphere
CWE-732 | Incorrect Permission Assignment for Critical Resource
CWE-749 | Exposed Dangerous Method or Function
CWE-862 | Missing Authorization
CWE-863 | Incorrect Authorization
CWE-918 | Server-Side Request Forgery (SSRF)
CWE-922 | Insecure Storage of Sensitive Information
CWE-1275 | Sensitive Cookie with Improper SameSite Attribute""",
    "A02:2025": """CWE-5 | J2EE Misconfiguration: Data Transmission Without Encryption
CWE-11 | ASP.NET Misconfiguration: Creating Debug Binary
CWE-13 | ASP.NET Misconfiguration: Password in Configuration File
CWE-15 | External Control of System or Configuration Setting
CWE-16 | Configuration
CWE-260 | Password in Configuration File
CWE-315 | Cleartext Storage of Sensitive Information in a Cookie
CWE-489 | Active Debug Code
CWE-526 | Exposure of Sensitive Information Through Environmental Variables
CWE-547 | Use of Hard-coded, Security-relevant Constants
CWE-611 | Improper Restriction of XML External Entity Reference
CWE-614 | Sensitive Cookie in HTTPS Session Without 'Secure' Attribute
CWE-776 | Improper Restriction of Recursive Entity References in DTDs ('XML Entity Expansion')
CWE-942 | Permissive Cross-domain Policy with Untrusted Domains
CWE-1004 | Sensitive Cookie Without 'HttpOnly' Flag
CWE-1174 | ASP.NET Misconfiguration: Improper Model Validation""",
    "A03:2025": """CWE-477 | Use of Obsolete Function
CWE-1035 | 2017 Top 10 A9: Using Components with Known Vulnerabilities
CWE-1104 | Use of Unmaintained Third Party Components
CWE-1329 | Reliance on Component That is Not Updateable
CWE-1357 | Reliance on Insufficiently Trustworthy Component
CWE-1395 | Dependency on Vulnerable Third-Party Component""",
    "A04:2025": """CWE-261 | Weak Encoding for Password
CWE-296 | Improper Following of a Certificate's Chain of Trust
CWE-319 | Cleartext Transmission of Sensitive Information
CWE-320 | Key Management Errors (Prohibited)
CWE-321 | Use of Hard-coded Cryptographic Key
CWE-322 | Key Exchange without Entity Authentication
CWE-323 | Reusing a Nonce, Key Pair in Encryption
CWE-324 | Use of a Key Past its Expiration Date
CWE-325 | Missing Required Cryptographic Step
CWE-326 | Inadequate Encryption Strength
CWE-327 | Use of a Broken or Risky Cryptographic Algorithm
CWE-328 | Reversible One-Way Hash
CWE-329 | Not Using a Random IV with CBC Mode
CWE-330 | Use of Insufficiently Random Values
CWE-331 | Insufficient Entropy
CWE-332 | Insufficient Entropy in PRNG
CWE-334 | Small Space of Random Values
CWE-335 | Incorrect Usage of Seeds in Pseudo-Random Number Generator(PRNG)
CWE-336 | Same Seed in Pseudo-Random Number Generator (PRNG)
CWE-337 | Predictable Seed in Pseudo-Random Number Generator (PRNG)
CWE-338 | Use of Cryptographically Weak Pseudo-Random Number Generator(PRNG)
CWE-340 | Generation of Predictable Numbers or Identifiers
CWE-342 | Predictable Exact Value from Previous Values
CWE-347 | Improper Verification of Cryptographic Signature
CWE-523 | Unprotected Transport of Credentials
CWE-757 | Selection of Less-Secure Algorithm During Negotiation('Algorithm Downgrade')
CWE-759 | Use of a One-Way Hash without a Salt
CWE-760 | Use of a One-Way Hash with a Predictable Salt
CWE-780 | Use of RSA Algorithm without OAEP
CWE-916 | Use of Password Hash With Insufficient Computational Effort
CWE-1240 | Use of a Cryptographic Primitive with a Risky Implementation
CWE-1241 | Use of Predictable Algorithm in Random Number Generator""",
    "A05:2025": """CWE-20 | Improper Input Validation
CWE-74 | Improper Neutralization of Special Elements in Output Used by a Downstream Component ('Injection')
CWE-76 | Improper Neutralization of Equivalent Special Elements
CWE-77 | Improper Neutralization of Special Elements used in a Command ('Command Injection')
CWE-78 | Improper Neutralization of Special Elements used in an OS Command ('OS Command Injection')
CWE-79 | Improper Neutralization of Input During Web Page Generation ('Cross-site Scripting')
CWE-80 | Improper Neutralization of Script-Related HTML Tags in a Web Page (Basic XSS)
CWE-83 | Improper Neutralization of Script in Attributes in a Web Page
CWE-86 | Improper Neutralization of Invalid Characters in Identifiers in Web Pages
CWE-88 | Improper Neutralization of Argument Delimiters in a Command ('Argument Injection')
CWE-89 | Improper Neutralization of Special Elements used in an SQL Command ('SQL Injection')
CWE-90 | Improper Neutralization of Special Elements used in an LDAP Query ('LDAP Injection')
CWE-91 | XML Injection (aka Blind XPath Injection)
CWE-93 | Improper Neutralization of CRLF Sequences ('CRLF Injection')
CWE-94 | Improper Control of Generation of Code ('Code Injection')
CWE-95 | Improper Neutralization of Directives in Dynamically Evaluated Code ('Eval Injection')
CWE-96 | Improper Neutralization of Directives in Statically Saved Code ('Static Code Injection')
CWE-97 | Improper Neutralization of Server-Side Includes (SSI) Within a Web Page
CWE-98 | Improper Control of Filename for Include/Require Statement in PHP Program ('PHP Remote File Inclusion')
CWE-99 | Improper Control of Resource Identifiers ('Resource Injection')
CWE-103 | Struts: Incomplete validate() Method Definition
CWE-104 | Struts: Form Bean Does Not Extend Validation Class
CWE-112 | Missing XML Validation
CWE-113 | Improper Neutralization of CRLF Sequences in HTTP Headers ('HTTP Response Splitting')
CWE-114 | Process Control
CWE-115 | Misinterpretation of Output
CWE-116 | Improper Encoding or Escaping of Output
CWE-129 | Improper Validation of Array Index
CWE-159 | Improper Handling of Invalid Use of Special Elements
CWE-470 | Use of Externally-Controlled Input to Select Classes or Code ('Unsafe Reflection')
CWE-493 | Critical Public Variable Without Final Modifier
CWE-500 | Public Static Field Not Marked Final
CWE-564 | SQL Injection: Hibernate
CWE-610 | Externally Controlled Reference to a Resource in Another Sphere
CWE-643 | Improper Neutralization of Data within XPath Expressions ('XPath Injection')
CWE-644 | Improper Neutralization of HTTP Headers for Scripting Syntax
CWE-917 | Improper Neutralization of Special Elements used in an Expression Language Statement ('Expression Language Injection')""",
    "A06:2025": """CWE-73 | External Control of File Name or Path
CWE-183 | Permissive List of Allowed Inputs
CWE-256 | Unprotected Storage of Credentials
CWE-266 | Incorrect Privilege Assignment
CWE-269 | Improper Privilege Management
CWE-286 | Incorrect User Management
CWE-311 | Missing Encryption of Sensitive Data
CWE-312 | Cleartext Storage of Sensitive Information
CWE-313 | Cleartext Storage in a File or on Disk
CWE-316 | Cleartext Storage of Sensitive Information in Memory
CWE-362 | Concurrent Execution using Shared Resource with Improper Synchronization ('Race Condition')
CWE-382 | J2EE Bad Practices: Use of System.exit()
CWE-419 | Unprotected Primary Channel
CWE-434 | Unrestricted Upload of File with Dangerous Type
CWE-436 | Interpretation Conflict
CWE-444 | Inconsistent Interpretation of HTTP Requests ('HTTP Request Smuggling')
CWE-451 | User Interface (UI) Misrepresentation of Critical Information
CWE-454 | External Initialization of Trusted Variables or Data Stores
CWE-472 | External Control of Assumed-Immutable Web Parameter
CWE-501 | Trust Boundary Violation
CWE-522 | Insufficiently Protected Credentials
CWE-525 | Use of Web Browser Cache Containing Sensitive Information
CWE-539 | Use of Persistent Cookies Containing Sensitive Information
CWE-598 | Use of GET Request Method With Sensitive Query Strings
CWE-602 | Client-Side Enforcement of Server-Side Security
CWE-628 | Function Call with Incorrectly Specified Arguments
CWE-642 | External Control of Critical State Data
CWE-646 | Reliance on File Name or Extension of Externally-Supplied File
CWE-653 | Insufficient Compartmentalization
CWE-656 | Reliance on Security Through Obscurity
CWE-657 | Violation of Secure Design Principles
CWE-676 | Use of Potentially Dangerous Function
CWE-693 | Protection Mechanism Failure
CWE-799 | Improper Control of Interaction Frequency
CWE-807 | Reliance on Untrusted Inputs in a Security Decision
CWE-841 | Improper Enforcement of Behavioral Workflow
CWE-1021 | Improper Restriction of Rendered UI Layers or Frames
CWE-1022 | Use of Web Link to Untrusted Target with window.opener Access
CWE-1125 | Excessive Attack Surface""",
    "A07:2025": """CWE-258 | Empty Password in Configuration File
CWE-259 | Use of Hard-coded Password
CWE-287 | Improper Authentication
CWE-288 | Authentication Bypass Using an Alternate Path or Channel
CWE-289 | Authentication Bypass by Alternate Name
CWE-290 | Authentication Bypass by Spoofing
CWE-291 | Reliance on IP Address for Authentication
CWE-293 | Using Referer Field for Authentication
CWE-294 | Authentication Bypass by Capture-replay
CWE-295 | Improper Certificate Validation
CWE-297 | Improper Validation of Certificate with Host Mismatch
CWE-298 | Improper Validation of Certificate Expiration
CWE-299 | Improper Check for Certificate Revocation
CWE-300 | Channel Accessible by Non-Endpoint
CWE-302 | Authentication Bypass by Assumed-Immutable Data
CWE-303 | Incorrect Implementation of Authentication Algorithm
CWE-304 | Missing Critical Step in Authentication
CWE-305 | Authentication Bypass by Primary Weakness
CWE-306 | Missing Authentication for Critical Function
CWE-307 | Improper Restriction of Excessive Authentication Attempts
CWE-308 | Use of Single-factor Authentication
CWE-309 | Use of Password System for Primary Authentication
CWE-346 | Origin Validation Error
CWE-350 | Reliance on Reverse DNS Resolution for a Security-Critical Action
CWE-384 | Session Fixation
CWE-521 | Weak Password Requirements
CWE-613 | Insufficient Session Expiration
CWE-620 | Unverified Password Change
CWE-640 | Weak Password Recovery Mechanism for Forgotten Password
CWE-798 | Use of Hard-coded Credentials
CWE-940 | Improper Verification of Source of a Communication Channel
CWE-941 | Incorrectly Specified Destination in a Communication Channel
CWE-1390 | Weak Authentication
CWE-1391 | Use of Weak Credentials
CWE-1392 | Use of Default Credentials
CWE-1393 | Use of Default Password""",
    "A08:2025": """CWE-345 | Insufficient Verification of Data Authenticity
CWE-353 | Missing Support for Integrity Check
CWE-426 | Untrusted Search Path
CWE-427 | Uncontrolled Search Path Element
CWE-494 | Download of Code Without Integrity Check
CWE-502 | Deserialization of Untrusted Data
CWE-506 | Embedded Malicious Code
CWE-509 | Replicating Malicious Code (Virus or Worm)
CWE-565 | Reliance on Cookies without Validation and Integrity Checking
CWE-784 | Reliance on Cookies without Validation and Integrity Checking in a Security Decision
CWE-829 | Inclusion of Functionality from Untrusted Control Sphere
CWE-830 | Inclusion of Web Functionality from an Untrusted Source
CWE-915 | Improperly Controlled Modification of Dynamically-Determined Object Attributes
CWE-926 | Improper Export of Android Application Components""",
    "A09:2025": """CWE-117 | Improper Output Neutralization for Logs
CWE-221 | Information Loss of Omission
CWE-223 | Omission of Security-relevant Information
CWE-532 | Insertion of Sensitive Information into Log File
CWE-778 | Insufficient Logging""",
    "A10:2025": """CWE-209 | Generation of Error Message Containing Sensitive Information
CWE-215 | Insertion of Sensitive Information Into Debugging Code
CWE-234 | Failure to Handle Missing Parameter
CWE-235 | Improper Handling of Extra Parameters
CWE-248 | Uncaught Exception
CWE-252 | Unchecked Return Value
CWE-274 | Improper Handling of Insufficient Privileges
CWE-280 | Improper Handling of Insufficient Permissions or Privileges
CWE-369 | Divide By Zero
CWE-390 | Detection of Error Condition Without Action
CWE-391 | Unchecked Error Condition
CWE-394 | Unexpected Status Code or Return Value
CWE-396 | Declaration of Catch for Generic Exception
CWE-397 | Declaration of Throws for Generic Exception
CWE-460 | Improper Cleanup on Thrown Exception
CWE-476 | NULL Pointer Dereference
CWE-478 | Missing Default Case in Multiple Condition Expression
CWE-484 | Omitted Break Statement in Switch
CWE-550 | Server-generated Error Message Containing Sensitive Information
CWE-636 | Not Failing Securely ('Failing Open')
CWE-703 | Improper Check or Handling of Exceptional Conditions
CWE-754 | Improper Check for Unusual or Exceptional Conditions
CWE-755 | Improper Handling of Exceptional Conditions
CWE-756 | Missing Custom Error Page""",
}

# API Top 10 2023: solo las referencias externas que citan un CWE (no es una lista de mapeo formal como la del Top 10).
REFERENCIAS_API = {
    "API1:2023": "CWE-285 | Improper Authorization\nCWE-639 | Authorization Bypass Through User-Controlled Key",
    "API2:2023": "CWE-204 | Observable Response Discrepancy\nCWE-307 | Improper Restriction of Excessive Authentication Attempts",
    "API3:2023": "CWE-213 | Exposure of Sensitive Information Due to Incompatible Policies\n"
                 "CWE-915 | Improperly Controlled Modification of Dynamically-Determined Object Attributes",
    "API4:2023": "CWE-770 | Allocation of Resources Without Limits or Throttling\nCWE-400 | Uncontrolled Resource Consumption\n"
                 "CWE-799 | Improper Control of Interaction Frequency",
    "API5:2023": "CWE-285 | Improper Authorization",
    "API6:2023": "",  # la página no cita ningún CWE
    "API7:2023": "CWE-918 | Server-Side Request Forgery (SSRF)",
    "API8:2023": "CWE-2 | Environmental Security Flaws\nCWE-16 | Configuration\n"
                 "CWE-209 | Generation of Error Message Containing Sensitive Information\n"
                 "CWE-319 | Cleartext Transmission of Sensitive Information\nCWE-388 | Error Handling\n"
                 "CWE-444 | Inconsistent Interpretation of HTTP Requests ('HTTP Request/Response Smuggling')\n"
                 "CWE-942 | Permissive Cross-domain Policy with Untrusted Domains",
    "API9:2023": "CWE-1059 | Incomplete Documentation",
    "API10:2023": "CWE-20 | Improper Input Validation\nCWE-200 | Exposure of Sensitive Information to an Unauthorized Actor\n"
                  "CWE-319 | Cleartext Transmission of Sensitive Information",
}

# Erratas de las páginas y avisos de MITRE (verificados el 23-nov-2026).
NOTAS = {
    ("A03:2025", 477): "La página de OWASP lista «CWE-447» con el nombre «Use of Obsolete Function»; su texto de contexto cita CWE-477. "
                       "MITRE: 477 = «Use of Obsolete Function», 447 = «Unimplemented or Unsupported Feature in UI». Se registra 477.",
    ("A07:2025", 298): "La página de OWASP repite el nombre de CWE-297 en 297, 298 y 299. Título según MITRE.",
    ("A07:2025", 299): "La página de OWASP repite el nombre de CWE-297 en 297, 298 y 299. Título según MITRE.",
    ("A02:2025", 16): "MITRE marca CWE-16 como PROHIBITED para mapear vulnerabilidades reales (agrupación obsoleta); OWASP lo lista igualmente. No usarlo como etiqueta de un fragmento.",
    ("API8:2023", 16): "MITRE marca CWE-16 como PROHIBITED para mapear vulnerabilidades reales; la página de API8 lo cita como referencia. No usarlo como etiqueta de un fragmento.",
    ("A04:2025", 320): "El nombre publicado ya lleva «(Prohibited)»: no usar para mapear.",
}

# Temas del dataset_v0: CWE que traen las fuentes, CWE propuestos para completar y categorías que asignó el equipo (Excel).
TEMAS = [
    # tema, cwe_fuente, cwe_propuesto, equipo (categorías de ambos estándares)
    ("path_traversal", [22], [22], ["A01:2025"]),
    ("ssrf", [918], [918], ["A01:2025", "API7:2023"]),
    ("cors_abierto", [942], [942], ["A02:2025", "API8:2023"]),
    ("debug_activo", [215], [215, 489], ["A02:2025", "API8:2023"]),
    ("contenedor_inseguro", [250, 284, 400, 440, 668, 710], [], ["A02:2025", "API8:2023"]),
    ("cripto_debil", [326, 327], [327], ["A04:2025"]),
    ("aleatoriedad_insegura", [338], [338], ["A04:2025"]),
    ("inyeccion_sql", [89], [89], ["A05:2025"]),
    ("inyeccion_comandos", [78], [78], ["A05:2025"]),
    ("inyeccion_codigo", [94], [94], ["A05:2025"]),
    ("xss", [79], [79], ["A05:2025"]),
    ("credenciales_en_codigo", [798], [798], ["A07:2025", "API2:2023"]),
    ("jwt_sin_verificar", [347], [347], ["A07:2025", "API2:2023"]),
    ("enumeracion_usuarios", [], [204], ["A07:2025", "API2:2023"]),
    ("asignacion_masiva", [], [915], ["API3:2023"]),
]


def parsear(texto):
    filas = []
    for linea in texto.strip().splitlines():
        m = re.match(r"CWE-(\d+)\s*\|\s*(.+)$", linea.strip())
        if m:
            filas.append((int(m.group(1)), m.group(2).strip()))
    return filas


def construir():
    filas = []
    for cat, texto in LISTAS_TOP10.items():
        for cwe, nombre in parsear(texto):
            filas.append((cat, cwe, nombre, "lista_oficial_top10"))
    for cat, texto in REFERENCIAS_API.items():
        for cwe, nombre in parsear(texto):
            filas.append((cat, cwe, nombre, "referencia_citada_api"))
    presentes = {f[0] for f in filas}
    for cat in CATEGORIAS:  # una categoría sin CWE citado (API6) también debe aparecer en la tabla
        if cat not in presentes:
            filas.append((cat, None, "(la página no cita ningún CWE)", "sin_cwe_citado"))
    por_cwe = defaultdict(list)
    for cat, cwe, _, _ in filas:
        if cwe is not None:
            por_cwe[cwe].append(cat)
    salida = []
    for cat, cwe, nombre, tipo in filas:
        nombre_en, nombre_es, pagina, estado = CATEGORIAS[cat]
        url = (URL_T10 if cat.endswith("2025") else URL_API) + pagina + ("" if cat.endswith("2025") else "/")
        salida.append(dict(
            estandar="OWASP Top 10:2025" if cat.endswith("2025") else "OWASP API Security Top 10:2023",
            categoria=cat, categoria_nombre_en=nombre_en, categoria_nombre_es=nombre_es, estado_equipo=estado,
            cwe=f"CWE-{cwe}" if cwe is not None else "", cwe_nombre=nombre, tipo_relacion=tipo,
            tambien_en=";".join(c for c in por_cwe[cwe] if c != cat) if cwe is not None else "", fuente_url=url,
            nota=NOTAS.get((cat, cwe), "")))
    return pd.DataFrame(salida), por_cwe


def verificar(df):
    print("== verificaciones de la tabla ==")
    ok = True
    for cat, total in TOTAL_PAGINA.items():
        n = int((df.categoria == cat).sum())
        coincide = n == total
        ok &= coincide
        print(f"  {cat}: {n} CWE (la página dice {total}) {'OK' if coincide else 'NO COINCIDE'}")
    t10 = df[df.tipo_relacion == "lista_oficial_top10"]
    print(f"  Top 10: {len(t10)} filas, {t10.cwe.nunique()} CWE distintos (la introducción de OWASP dice 248 en total)")
    repetidos = t10.groupby("cwe").categoria.nunique()
    print(f"  CWE listados en más de una categoría del Top 10: {int((repetidos > 1).sum())}")
    print(f"  API: {int((df.tipo_relacion == 'referencia_citada_api').sum())} referencias; API6 no cita ningún CWE")
    return ok


def temas(df):
    cats_de = defaultdict(set)
    for r in df.itertuples():
        if r.cwe:
            cats_de[int(r.cwe.split("-")[1])].add(r.categoria)
    filas = []
    for tema, fuente, propuesto, equipo in TEMAS:
        cwes = sorted(set(fuente) | set(propuesto))
        oficial = set().union(*[cats_de.get(c, set()) for c in cwes]) if cwes else set()
        detalle = "; ".join(f"CWE-{c}→{'/'.join(sorted(cats_de.get(c, []))) or 'ninguna'}" for c in cwes)
        respaldadas = sorted(set(equipo) & oficial)
        sin = sorted(set(equipo) - oficial)
        extra = sorted((oficial & set(EVALUADAS)) - set(equipo))
        filas.append(dict(tema=tema, cwe_en_fuente=";".join(f"CWE-{c}" for c in fuente) or "(ninguno)",
                          cwe_propuesto=";".join(f"CWE-{c}" for c in propuesto) or "(ninguno)",
                          categorias_equipo=";".join(equipo), correspondencia_por_cwe=detalle,
                          equipo_respaldadas_por_cwe=";".join(respaldadas), equipo_sin_respaldo_por_cwe=";".join(sin),
                          evaluadas_que_el_cwe_sugiere_y_no_estan=";".join(extra)))
    return pd.DataFrame(filas)


def candidatos(df, por_cwe):
    base = RAIZ / "data" / "external" / "codeql"
    if not base.is_dir():
        print("  (sin data/external/codeql: se omite la búsqueda de candidatos)")
        return None
    inv = pd.read_csv(RAIZ / "data" / "raw" / "inventario_a3.csv", keep_default_na=False)
    usadas = list(inv[(inv.fuente == "codeql") & (inv.estado == "seleccionado")].ruta)
    filas = []
    for lang, sub in (("python", "python/ql/test/query-tests/Security"), ("javascript", "javascript/ql/test/query-tests/Security")):
        for carpeta in sorted((base / sub).iterdir()):
            m = re.match(r"CWE-0*(\d+)", carpeta.name)
            if not carpeta.is_dir() or not m:
                continue
            cwe = int(m.group(1))
            cats = [c for c in por_cwe.get(cwe, []) if c in EVALUADAS]
            if not cats:
                continue
            archivos = [p for p in carpeta.rglob("*") if p.is_file() and p.suffix in EXT_CODIGO and "node_modules" not in p.parts]
            marcas = sum(contar_marcas(p.read_text(encoding="utf-8", errors="replace"))["alerta"] for p in archivos)
            prefijo = f"{sub}/{carpeta.name}"
            filas.append(dict(lenguaje=lang, carpeta=carpeta.name, cwe=f"CWE-{cwe}",
                              categorias_evaluadas_que_respalda_la_tabla=";".join(sorted(cats)),
                              archivos=len(archivos), marcas_de_alerta=marcas,
                              ya_usada=any(u.startswith(prefijo) for u in usadas)))
    return pd.DataFrame(filas)


def main():
    df, por_cwe = construir()
    ok = verificar(df)
    DOCS.mkdir(exist_ok=True)
    df.to_csv(DOCS / "tabla_cwe_owasp.csv", index=False, encoding="utf-8", lineterminator="\n")
    print(f"\nEscrito docs/owasp/tabla_cwe_owasp.csv: {len(df)} filas, {df.categoria.nunique()} categorías")
    t = temas(df)
    t.to_csv(DOCS / "tabla_temas_cwe_owasp.csv", index=False, encoding="utf-8", lineterminator="\n")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 70)
    print("\n== temas del dataset contrastados con la tabla oficial ==")
    print(t[["tema", "cwe_en_fuente", "cwe_propuesto", "categorias_equipo", "equipo_sin_respaldo_por_cwe",
             "evaluadas_que_el_cwe_sugiere_y_no_estan"]].to_string(index=False))
    c = candidatos(df, por_cwe)
    if c is not None:
        c.to_csv(DOCS / "candidatos_codeql_por_cwe.csv", index=False, encoding="utf-8", lineterminator="\n")
        nuevos = c[~c.ya_usada].sort_values("marcas_de_alerta", ascending=False)
        print(f"\n== carpetas de CodeQL AÚN SIN USAR que la tabla respalda para categorías evaluadas: {len(nuevos)} ==")
        print(nuevos.head(30).to_string(index=False))
        print("\nresumen por categoría (carpetas sin usar, archivos, marcas de alerta):")
        r = nuevos.assign(cat=nuevos.categorias_evaluadas_que_respalda_la_tabla.str.split(";")).explode("cat")
        print(r.groupby(["cat", "lenguaje"]).agg(carpetas=("carpeta", "count"), archivos=("archivos", "sum"),
                                                 marcas=("marcas_de_alerta", "sum")).to_string())
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
