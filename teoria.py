"""BER teorica em AWGN

BPSK e QPSK: Q(raiz(2 Eb/N0)) = erfc(raiz(Eb/N0)) / 2
vale tambem com Manchester porque o receptor compara as duas metades do bit
"""
import math


def ber_teorica(ebn0_db):
    return 0.5 * math.erfc(math.sqrt(10 ** (ebn0_db / 10)))
