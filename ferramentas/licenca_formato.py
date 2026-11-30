# WMusic Rack — formato da chave de licença (igual ao do plugin e ao do gerador no celular)
import base64, datetime, struct
import ed25519_puro as ed

DOMINIO = b"WMusicRack-licenca-v1"
PREFIXO = "WMRK"
WIN, MAC = 1, 2
DIA_ZERO = datetime.date(2026, 1, 1)

def _b32(b): return base64.b32encode(b).decode().rstrip("=")
def _unb32(s):
    s = s + "=" * (-len(s) % 8)
    return base64.b32decode(s)

def montar(semente: bytes, nome: str, plataformas: int, numero: int, codigos=(), data=None) -> str:
    """plataformas: WIN, MAC ou WIN|MAC. codigos: até 2 códigos de computador ('ABCD-EFGH'), opcional."""
    nome_b = nome.strip().encode("utf-8")[:48]
    data = data or datetime.date.today()
    dia = (data - DIA_ZERO).days
    cods = [_unb32(c.replace("-", "").upper()) for c in codigos][:2]
    for c in cods:
        if len(c) != 5: raise ValueError("código do computador deve ter 8 caracteres")
    carga = struct.pack("<BBIHB", 1, plataformas, numero, dia, len(cods)) + b"".join(cods) + bytes([len(nome_b)]) + nome_b
    assin = ed.sign(semente, DOMINIO + carga)
    corpo = _b32(carga + assin)
    return PREFIXO + "-" + "-".join(corpo[i:i + 5] for i in range(0, len(corpo), 5))

def ler(publica: bytes, serial: str):
    """Devolve dict com os dados ou levanta ValueError."""
    s = "".join(ch for ch in serial.upper() if ch.isalnum())
    if not s.startswith(PREFIXO): raise ValueError("não começa com WMRK")
    blob = _unb32(s[len(PREFIXO):])
    if len(blob) < 10 + 64: raise ValueError("curta demais")
    carga, assin = blob[:-64], blob[-64:]
    if not ed.verify(publica, DOMINIO + carga, assin): raise ValueError("assinatura inválida")
    ver, plat, numero, dia, n = struct.unpack("<BBIHB", carga[:9])
    pos = 9; cods = []
    for _ in range(n): cods.append(_b32(carga[pos:pos + 5])); pos += 5
    ln = carga[pos]; nome = carga[pos + 1:pos + 1 + ln].decode("utf-8")
    return { "versao": ver, "plataformas": plat, "numero": numero, "data": DIA_ZERO + datetime.timedelta(days=dia),
             "codigos": [c[:4] + "-" + c[4:] for c in cods], "nome": nome }
