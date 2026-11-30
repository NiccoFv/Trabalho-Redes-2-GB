"""canal AWGN (ruido branco gaussiano aditivo)"""
import numpy as np


def awgn(simbolos, ebn0_db, bits_por_simbolo, rng):
    """soma ruido pra Eb/N0 pedida, em dB

    como Es = 1, N0 = 1 / (k * Eb/N0), com k = bits de informacao por simbolo.
    no Manchester k cai pela metade porque cada bit vira 2 chips
    variancia N0/2 em I e em Q
    """
    n0 = 1 / (bits_por_simbolo * 10 ** (ebn0_db / 10))
    sigma = np.sqrt(n0 / 2)
    n = len(simbolos)
    return simbolos + rng.normal(0, sigma, n) + 1j * rng.normal(0, sigma, n)
