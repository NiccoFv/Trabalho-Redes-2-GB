"""simulador de transmissao digital

texto ASCII -> bits -> Manchester (opcional) -> BPSK/QPSK -> canal AWGN -> demodulacao
-> decodificacao -> bits -> texto, e no fim a BER

  python simulador.py demo     manda uma mensagem e mostra cada etapa
  python simulador.py curvas   varre a SNR e gera csv, log e graficos em resultados/
"""
import argparse
import csv
import logging
import math
import time
from pathlib import Path

import numpy as np

from canal import awgn
from fonte import bits_para_texto, texto_para_bits
from linha import manchester_codificar, manchester_decodificar
from modulacao import BITS_POR_SIMBOLO, demodular, modular
from teoria import ber_teorica

MENSAGEM_PADRAO = "Redes de Computadores - transmissao digital com Manchester, BPSK e QPSK"
PASTA = Path("resultados")
# (modulacao, usa manchester)
CADEIAS = [("bpsk", False), ("qpsk", False), ("bpsk", True), ("qpsk", True)]
log = logging.getLogger("simulador")


def nome(esquema, manchester):
    return esquema.upper() + (" + Manchester" if manchester else "")


def bits_info_por_simbolo(esquema, manchester):
    # tambem e a eficiencia espectral em bits/s/Hz, considerando pulso ideal de Nyquist
    return BITS_POR_SIMBOLO[esquema] / (2 if manchester else 1)


def transmitir(bits, esquema, manchester, ebn0_db, rng):
    """passa os bits pela cadeia toda
    devolve (bits recebidos, erros, pares invalidos, simbolos recebidos)"""
    chips = manchester_codificar(bits) if manchester else bits
    simbolos = modular(chips, esquema)
    recebido = awgn(simbolos, ebn0_db, len(bits) / len(simbolos), rng)
    suaves = demodular(recebido, esquema, len(chips))
    if manchester:
        bits_rx, invalidos = manchester_decodificar(suaves)
    else:
        bits_rx, invalidos = (suaves > 0).astype(np.uint8), 0
    return bits_rx, int(np.sum(bits_rx != bits)), invalidos, recebido


def mostra_bits(bits, n=32):
    s = "".join(str(int(b)) for b in bits[:n])
    return " ".join(s[i:i + 8] for i in range(0, len(s), 8)) + (" ..." if len(bits) > n else "")


def mostra_simbolos(simbolos, n=4):
    s = "  ".join(f"{z.real:+.2f}{z.imag:+.2f}j" for z in simbolos[:n])
    return s + ("  ..." if len(simbolos) > n else "")


def cmd_demo(args):
    rng = np.random.default_rng(args.seed)
    bits = texto_para_bits(args.mensagem)
    esquema, man = args.modulacao, args.linha == "manchester"
    bits_rx, erros, invalidos, recebido = transmitir(bits, esquema, man, args.snr, rng)
    # refaz a parte sem ruido so pra mostrar na tela
    chips = manchester_codificar(bits) if man else bits
    simbolos = modular(chips, esquema)
    chips_rx = (demodular(recebido, esquema, len(chips)) > 0).astype(np.uint8)

    def etapa(n, titulo, *linhas):
        if n > 1:
            if args.pausa:
                input()  # espera Enter, usado na gravacao do video
            else:
                print()
        print(f"[{n}/7] {titulo}")
        for texto in linhas:
            print(f"  {texto}")

    etapa(1, "Fonte: texto ASCII -> bits (8 por caractere)",
          f"Mensagem : {args.mensagem}",
          f"Bits     : {mostra_bits(bits)}  ({len(bits)} bits)")
    regra = "Manchester (0 -> 10, 1 -> 01)" if man else "nenhuma, NRZ (bit vai direto)"
    etapa(2, f"Codificação de linha: {regra}",
          f"Chips    : {mostra_bits(chips)}  ({len(chips)} chips)")
    etapa(3, f"Modulação: {esquema.upper()} ({BITS_POR_SIMBOLO[esquema]} chip(s) por símbolo)",
          f"Símbolos : {mostra_simbolos(simbolos)}  ({len(simbolos)} símbolos)")
    etapa(4, f"Canal AWGN: Eb/N0 = {args.snr} dB, seed = {args.seed}",
          f"Recebido : {mostra_simbolos(recebido)}")
    etapa(5, "Demodulação: sinal de I e Q", f"Chips    : {mostra_bits(chips_rx)}")
    if man:
        etapa(6, "Decodificação Manchester: compara as duas metades de cada bit",
              f"Bits     : {mostra_bits(bits_rx)}",
              f"Pares inválidos (00 ou 11): {invalidos}")
    else:
        etapa(6, "Decodificação: NRZ, chip = bit", f"Bits     : {mostra_bits(bits_rx)}")
    etapa(7, "Resultado",
          f"Enviada  : {args.mensagem}",
          f"Recebida : {bits_para_texto(bits_rx)}",
          f"Erros    : {erros} de {len(bits)} bits",
          f"BER      : {erros / len(bits):.4e}",
          f"Teórica  : {ber_teorica(args.snr):.4e}")


def cmd_curvas(args):
    bits = np.resize(texto_para_bits(args.mensagem), args.bits)  # repete a mensagem ate --bits
    n_pontos = int(math.floor((args.snr_max - args.snr_min) / args.passo + 1e-9)) + 1
    snrs = args.snr_min + args.passo * np.arange(n_pontos)  # nao passa do --snr-max
    rng = np.random.default_rng(args.seed)

    PASTA.mkdir(exist_ok=True)
    arquivo_log = logging.FileHandler(PASTA / "simulacao.log", mode="w", encoding="utf-8")
    arquivo_log.setFormatter(logging.Formatter("%(asctime)s %(message)s", "%Y-%m-%d %H:%M:%S"))
    log.addHandler(arquivo_log)
    log.setLevel(logging.INFO)
    log.info("bits=%d seed=%d Eb/N0 de %g a %g dB mensagem=%r", args.bits, args.seed,
             snrs[0], snrs[-1], args.mensagem)

    inicio = time.perf_counter()
    colunas = snrs[::max(1, (len(snrs) + 3) // 4)]  # ate 4 colunas no resumo da tela
    print(f"{len(CADEIAS)} cadeias x {len(snrs)} pontos, {args.bits} bits por ponto "
          f"(detalhes em {PASTA}/simulacao.log)\n")
    print(f"{'BER por Eb/N0':<20}" + "".join(f"{f'{s:g} dB':>10}" for s in colunas))

    dados = []
    for esquema, man in CADEIAS:
        ber = {}
        for snr in snrs:
            snr = float(snr)
            _, erros, invalidos, _ = transmitir(bits, esquema, man, snr, rng)
            ber[snr] = erros / args.bits
            dados.append({"modulacao": esquema, "linha": "manchester" if man else "nrz",
                          "ebn0_db": snr, "bits": args.bits, "erros": erros, "ber": ber[snr],
                          "ber_teorica": ber_teorica(snr), "pares_invalidos": invalidos})
            log.info("%-17s Eb/N0=%5.1f dB erros=%7d BER=%.3e teorica=%.3e invalidos=%d",
                     nome(esquema, man), snr, erros, ber[snr], ber_teorica(snr), invalidos)
        print(f"{nome(esquema, man):<20}" + "".join(
            f"{(f'{ber[float(s)]:.1e}' if ber[float(s)] else '0'):>10}" for s in colunas))

    with open(PASTA / "ber.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(dados[0]))
        w.writeheader()
        w.writerows(dados)

    graficos(dados, args)
    duracao = time.perf_counter() - inicio
    log.info("tempo total %.1f s", duracao)
    print(f"\nTempo total: {duracao:.1f} s. CSV, log e gráficos em {PASTA}/")
    print("\nEficiência espectral (bits/s/Hz, pulso ideal de Nyquist):")
    for esquema, man in CADEIAS:
        print(f"  {nome(esquema, man):<20}{bits_info_por_simbolo(esquema, man):g}")


def graficos(dados, args):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cores = {"bpsk": "tab:blue", "qpsk": "tab:orange"}

    # mesma simulacao em dois eixos: Eb/N0 (energia por bit) e Es/N0 (energia por simbolo)
    for arquivo, es_n0 in (("ber_ebn0.png", False), ("ber_es_n0.png", True)):
        fig, ax = plt.subplots(figsize=(8, 5.5))
        for esquema, man in CADEIAS:
            pts = [d for d in dados if d["modulacao"] == esquema
                   and d["linha"] == ("manchester" if man else "nrz")]
            desloc = 10 * math.log10(bits_info_por_simbolo(esquema, man)) if es_n0 else 0
            com_erro = [d for d in pts if d["erros"] > 0]  # zero nao aparece em escala log
            ax.semilogy([d["ebn0_db"] + desloc for d in com_erro], [d["ber"] for d in com_erro],
                        "x--" if man else "o", color=cores[esquema], label=nome(esquema, man))
            if es_n0:
                ax.semilogy([d["ebn0_db"] + desloc for d in pts], [d["ber_teorica"] for d in pts],
                            "-", color=cores[esquema], alpha=0.3)
        if es_n0:
            ax.set(title="BER x SNR do canal (Es/N0 por símbolo)", xlabel="Es/N0 (dB)")
        else:
            x = [d["ebn0_db"] for d in dados[:len(dados) // len(CADEIAS)]]
            ax.semilogy(x, [ber_teorica(s) for s in x], "k-", alpha=0.5, label="teórica")
            ax.set(title="BER x SNR por bit (Eb/N0)", xlabel="Eb/N0 (dB)")
        ax.set(ylabel="BER", ylim=(1e-7, 1))
        ax.grid(True, which="both", alpha=0.3)
        ax.legend(fontsize=9)
        fig.tight_layout()
        fig.savefig(PASTA / arquivo, dpi=120)
        plt.close(fig)

    # forma de onda NRZ x Manchester do primeiro caractere
    bits = texto_para_bits(args.mensagem[0])
    ondas = [("NRZ", 2.0 * bits - 1, 1), ("Manchester", 2.0 * manchester_codificar(bits) - 1, 2)]
    fig, eixos = plt.subplots(2, 1, figsize=(9, 4.5), sharex=True)
    for ax, (rotulo, niveis, por_bit) in zip(eixos, ondas):
        t = np.arange(len(niveis) + 1) / por_bit
        ax.step(t, np.append(niveis, niveis[-1]), where="post", lw=2)
        ax.set(ylabel=rotulo, ylim=(-1.5, 1.6), yticks=[-1, 1])
        ax.set_xticks(np.arange(len(bits) + 1))
        ax.grid(alpha=0.3)
    for i, b in enumerate(bits):
        eixos[0].text(i + 0.5, 1.2, str(b), ha="center")
    eixos[0].set_title(f"caractere {args.mensagem[0]!r} (ASCII {ord(args.mensagem[0])})")
    eixos[-1].set_xlabel("tempo (períodos de bit)")
    fig.tight_layout()
    fig.savefig(PASTA / "formas_de_onda.png", dpi=120)
    plt.close(fig)

    # constelacoes recebidas em 4 e 10 dB
    rng = np.random.default_rng(args.seed)
    bits = np.resize(texto_para_bits(args.mensagem), 4000)
    fig, eixos = plt.subplots(2, 2, figsize=(9, 9))
    for col, esquema in enumerate(BITS_POR_SIMBOLO):
        ideal = modular([0, 0, 0, 1, 1, 0, 1, 1], esquema)  # todos os pontos possiveis
        for lin, snr in enumerate((4, 10)):
            ax = eixos[lin, col]
            _, _, _, recebido = transmitir(bits, esquema, False, snr, rng)
            ax.scatter(recebido.real, recebido.imag, s=3, alpha=0.3, color=cores[esquema])
            ax.scatter(ideal.real, ideal.imag, s=60, c="red", marker="x")
            ax.set(title=f"{esquema.upper()}, Eb/N0 = {snr} dB", xlabel="I", ylabel="Q",
                   xlim=(-2, 2), ylim=(-2, 2), aspect="equal")
            ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(PASTA / "constelacoes.png", dpi=120)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="modo", required=True)

    demo = sub.add_parser("demo", help="manda uma mensagem e mostra cada etapa")
    demo.add_argument("--mensagem", default=MENSAGEM_PADRAO, help="texto ASCII")
    demo.add_argument("--modulacao", choices=["bpsk", "qpsk"], default="qpsk")
    demo.add_argument("--linha", choices=["nrz", "manchester"], default="nrz",
                      help="nrz = sem codificação")
    demo.add_argument("--snr", type=float, default=6.0, help="Eb/N0 em dB")
    demo.add_argument("--seed", type=int, default=1)
    demo.add_argument("--pausa", action="store_true", help="espera Enter entre as etapas")

    curvas = sub.add_parser("curvas", help="gera BER x SNR em resultados/")
    curvas.add_argument("--mensagem", default=MENSAGEM_PADRAO,
                        help="texto fonte, repetido até completar --bits")
    curvas.add_argument("--snr-min", type=float, default=0.0)
    curvas.add_argument("--snr-max", type=float, default=12.0)
    curvas.add_argument("--passo", type=float, default=1.0)
    curvas.add_argument("--bits", type=int, default=1_000_000)
    curvas.add_argument("--seed", type=int, default=42)

    args = parser.parse_args()
    if not args.mensagem:
        parser.error("--mensagem não pode ser vazia")
    if args.modo == "curvas":
        if args.bits < 1:
            parser.error("--bits deve ser >= 1")
        if not args.passo > 0:
            parser.error("--passo deve ser > 0")
        if not args.snr_min <= args.snr_max:
            parser.error("--snr-min deve ser <= --snr-max")
    try:
        (cmd_demo if args.modo == "demo" else cmd_curvas)(args)
    except ValueError as erro:  # mensagem fora do ASCII, seed negativa
        parser.error(str(erro))


if __name__ == "__main__":
    main()
