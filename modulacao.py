"""BPSK e QPSK com mapeamento Gray, energia media por simbolo Es = 1

chip 0 vira -1 e chip 1 vira +1. no QPSK o primeiro chip vai no eixo I e o segundo no Q,
dividido por raiz de 2 pra continuar com Es = 1
"""
import numpy as np

BITS_POR_SIMBOLO = {"bpsk": 1, "qpsk": 2}


def modular(chips, esquema):
    niveis = 2.0 * np.asarray(chips, dtype=float) - 1
    if esquema == "bpsk":
        return niveis.astype(complex)
    if len(niveis) % 2:  # numero impar de chips, completa o ultimo simbolo
        niveis = np.append(niveis, -1.0)
    return (niveis[0::2] + 1j * niveis[1::2]) / np.sqrt(2)


def demodular(simbolos, esquema, n_chips):
    """devolve o valor de cada chip antes da decisao (positivo = 1)

    com Gray decidir pelo sinal de I e de Q e o mesmo que escolher o ponto mais proximo
    """
    if esquema == "bpsk":
        suaves = simbolos.real
    else:
        suaves = np.column_stack([simbolos.real, simbolos.imag]).ravel()
    return suaves[:n_chips]
