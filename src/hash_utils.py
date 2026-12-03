"""Hash de archivos estable entre sistemas operativos (D-V3-038).

Los archivos de texto de outputs/v3/ (CSV, Markdown, JSON, .tex) se generaron
y comprometieron en Windows, con fin de linea CRLF; un checkout del mismo
repositorio en Linux/CI normaliza a LF (comportamiento tipico de Git salvo
.gitattributes en contrario). Un SHA-256 "crudo" (de los bytes tal cual) de
un archivo de texto cambia solo por esa diferencia de fin de linea, aunque el
contenido logico sea identico - lo que hacia fallar en Linux cualquier
comparacion de hashes guardados en Windows (y viceversa).

hash_estable(ruta) devuelve las 3 variantes de SHA-256 necesarias para que
una comparacion tolere esa diferencia: el hash ya guardado (calculado en
CUALQUIERA de los dos sistemas operativos, con CUALQUIERA de los dos fines de
linea) coincide con alguna de las 3 si el contenido logico no cambio.
"""
import hashlib
import os

EXTENSIONES_DE_TEXTO = {".csv", ".md", ".txt", ".tex", ".json"}


def hash_estable(ruta):
    """Devuelve {'crudo': ..., 'lf': ..., 'crlf': ...} (SHA-256 hexadecimal).

    - 'crudo': hash de los bytes del archivo tal cual estan en disco.
    - 'lf': hash tras normalizar todo CRLF a LF (fin de linea unix).
    - 'crlf': hash tras normalizar todo LF (ya sea original o resultante de
      normalizar CRLF) a CRLF (fin de linea windows).

    Para extensiones no textuales (modelos binarios, imagenes, PDF, etc.) la
    normalizacion de fin de linea no tiene sentido: las 3 claves devuelven el
    mismo hash crudo.

    Una comparacion "coincide" si el hash ya guardado (de cualquier sistema
    operativo) aparece en hash_estable(ruta).values() del archivo actual.
    """
    with open(ruta, "rb") as f:
        crudo_bytes = f.read()
    crudo = hashlib.sha256(crudo_bytes).hexdigest()

    ext = os.path.splitext(ruta)[1].lower()
    if ext not in EXTENSIONES_DE_TEXTO:
        return {"crudo": crudo, "lf": crudo, "crlf": crudo}

    lf_bytes = crudo_bytes.replace(b"\r\n", b"\n")
    crlf_bytes = lf_bytes.replace(b"\n", b"\r\n")
    lf = hashlib.sha256(lf_bytes).hexdigest()
    crlf = hashlib.sha256(crlf_bytes).hexdigest()
    return {"crudo": crudo, "lf": lf, "crlf": crlf}


def coincide_hash_guardado(ruta, hash_guardado):
    """True si `hash_guardado` (de cualquier sistema operativo/fin de linea)
    coincide con alguna de las 3 variantes de hash_estable(ruta)."""
    return hash_guardado in hash_estable(ruta).values()
