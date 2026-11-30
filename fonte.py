"""texto ASCII <-> bits, 8 bits por caractere (mais significativo primeiro)"""
import numpy as np


def texto_para_bits(texto):
    fora = sorted({c for c in texto if ord(c) > 127})
    if fora:
        raise ValueError(f"caracteres fora do ASCII: {''.join(fora)!r}")
    return np.unpackbits(np.frombuffer(texto.encode("ascii"), dtype=np.uint8))


def bits_para_texto(bits):
    bits = np.asarray(bits, dtype=np.uint8)
    octetos = np.packbits(bits[: len(bits) // 8 * 8])
    # byte que veio com erro e nao da pra imprimir aparece como ?
    return "".join(chr(o) if 32 <= o < 127 else "?" for o in octetos)
