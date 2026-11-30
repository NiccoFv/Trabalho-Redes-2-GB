"""codificacao de linha Manchester (IEEE 802.3): 0 -> 10, 1 -> 01"""
import numpy as np


def manchester_codificar(bits):
    bits = np.asarray(bits, dtype=np.uint8)
    chips = np.empty(2 * len(bits), dtype=np.uint8)
    chips[0::2] = 1 - bits
    chips[1::2] = bits
    return chips


def manchester_decodificar(suaves):
    """recebe o valor de cada chip antes da decisao (positivo = 1)

    o bit sai comparando as duas metades, se a segunda e maior o sinal subiu entao e 1.
    assim o bit usa a energia dos dois chips. ler so um chip perderia 3 dB
    devolve (bits, pares invalidos). par invalido = 00 ou 11 decidindo chip a chip,
    mostra que teve erro mas nao corrige
    """
    suaves = np.asarray(suaves, dtype=float)
    a, b = suaves[0::2], suaves[1::2]
    bits = (b > a).astype(np.uint8)
    invalidos = int(np.sum((a > 0) == (b > 0)))
    return bits, invalidos
