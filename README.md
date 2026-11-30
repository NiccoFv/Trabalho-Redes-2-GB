# Trabalho 2 - Redes de Computadores (GB)

Simulador de um sistema de transmissão digital em Python. Uma mensagem em ASCII vira bits, passa pela codificação Manchester, é modulada em BPSK ou QPSK, recebe ruído AWGN e volta a ser texto no receptor. No fim o programa calcula a BER e gera os gráficos BER x SNR.

```text
texto ASCII -> bits -> Manchester -> BPSK/QPSK -> canal AWGN -> demodulação -> decodificação -> bits -> texto
                                                       ^                                          |
                                                 SNR ajustável                              cálculo da BER
```

## Arquivos

```text
fonte.py        texto ASCII <-> bits
linha.py        codificação Manchester (codifica e decodifica)
modulacao.py    BPSK e QPSK com Gray
canal.py        ruído AWGN para uma Eb/N0
teoria.py       BER teórica
simulador.py    cadeia completa e os dois modos (demo e curvas)
resultados/     CSV, log e gráficos gerados pelo modo curvas
```

## Como instalar

Precisa de Python 3.

```bash
git clone https://github.com/NiccoFv/Trabalho-Redes-2-GB.git
cd Trabalho-Redes-2-GB
python3 -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

No Windows troque `python3` por `py`.

## Como usar

### demo: manda uma mensagem e mostra cada etapa

```bash
python simulador.py demo --mensagem "Redes de Computadores" --linha manchester --snr 3
```

| Parâmetro | Valores | Padrão |
|---|---|---|
| `--mensagem` | texto ASCII | frase de exemplo |
| `--modulacao` | `bpsk`, `qpsk` | `qpsk` |
| `--linha` | `nrz` (sem codificação), `manchester` | `nrz` |
| `--snr` | Eb/N0 em dB | `6` |
| `--seed` | semente do ruído | `1` |
| `--pausa` | espera Enter entre as etapas | desligado |

Final da saída de `python simulador.py demo --mensagem "Redes de Computadores" --snr 0`:

```text
[7/7] Resultado
  Enviada  : Redes de Computadores
  Recebida : Redas Dm ComputadorEw
  Erros    : 5 de 168 bits
  BER      : 2.9762e-02
  Teórica  : 7.8650e-02
```

Com uma mensagem tão curta a BER medida varia bastante em torno da teórica. Para medir de verdade serve o modo `curvas`.

### curvas: gera os gráficos BER x SNR

```bash
python simulador.py curvas
```

Simula as 4 cadeias (BPSK, QPSK, BPSK + Manchester, QPSK + Manchester) de 0 a 12 dB, com 1 milhão de bits por ponto (a mensagem repetida), e grava em `resultados/`:

- `ber.csv`: uma linha por cadeia e SNR, com erros, BER, BER teórica e pares inválidos do Manchester
- `simulacao.log`: parâmetros e uma linha por ponto
- `ber_ebn0.png`, `ber_es_n0.png`, `constelacoes.png`, `formas_de_onda.png`

Parâmetros: `--snr-min` (0), `--snr-max` (12), `--passo` (1), `--bits` (1000000), `--seed` (42), `--mensagem`.

## Como funciona

**Fonte.** Cada caractere vira 8 bits (`'R'` = 82 = `01010010`). Caractere fora do ASCII (ç, ã) é recusado. Na volta, byte que chegou estragado e não dá pra imprimir aparece como `?`.

**Manchester** (IEEE 802.3). Bit 0 vira `10` e bit 1 vira `01`, então sempre tem uma transição no meio do bit. Isso ajuda no sincronismo do relógio e tira a componente DC, mas cada bit ocupa 2 chips e a banda dobra. A cadeia "NRZ" é a referência sem codificação, o bit vai direto pro modulador.

![formas de onda](resultados/formas_de_onda.png)

**Modulação.** Chip 0 vira -1 e chip 1 vira +1. No BPSK é um chip por símbolo. No QPSK são dois, um no eixo I e outro no Q, divididos por √2 pra manter energia média Es = 1 (mapeamento Gray). Cada símbolo é simulado como um ponto I + jQ, sem portadora.

**Canal AWGN.** Soma ruído gaussiano em I e Q. A SNR do programa é a Eb/N0 (energia por bit de informação), que é o jeito justo de comparar esquemas com quantidades diferentes de bits por símbolo. Com Es = 1, N0 = 1 / (k · Eb/N0), onde k é o número de bits de informação por símbolo (no Manchester é a metade).

**Receptor.** O demodulador decide pelo sinal de I e de Q, que com Gray é o mesmo que escolher o ponto mais próximo. No Manchester o bit sai comparando as duas metades ainda com ruído: se a segunda é maior o sinal subiu, então é 1. Assim o bit aproveita a energia dos dois chips. O receptor também conta os pares inválidos (`00` ou `11` decidindo chip a chip), que mostram que houve ruído naquele bit, mas não corrigem nada.

**BER** = bits errados / bits transmitidos. A teórica para BPSK e QPSK é ½·erfc(√(Eb/N0)), e com esse receptor ela vale também para o Manchester.

## Resultados

Gerados com `python simulador.py curvas` (seed 42, 1 milhão de bits por ponto).

![BER x Eb/N0](resultados/ber_ebn0.png)

| Eb/N0 | BPSK | QPSK | BPSK + Manchester | QPSK + Manchester | teórica |
|---:|---:|---:|---:|---:|---:|
| 0 dB | 7,88e-2 | 7,82e-2 | 7,89e-2 | 7,90e-2 | 7,86e-2 |
| 4 dB | 1,26e-2 | 1,25e-2 | 1,27e-2 | 1,25e-2 | 1,25e-2 |
| 6 dB | 2,41e-3 | 2,35e-3 | 2,45e-3 | 2,38e-3 | 2,39e-3 |
| 8 dB | 1,94e-4 | 1,95e-4 | 1,78e-4 | 1,86e-4 | 1,91e-4 |
| 10 dB | 8,0e-6 | 5,0e-6 | 5,0e-6 | 5,0e-6 | 3,9e-6 |

Pontos com zero erros (11 e 12 dB) ficam no CSV mas não aparecem no gráfico, porque log de zero não existe. Em 10 dB foram só 5 a 8 erros em 1 milhão de bits, por isso a diferença para a teórica.

Por bit, as 4 cadeias ficam em cima da mesma curva teórica e precisam de uns 6,8 dB para BER de 10⁻³.

![BER x Es/N0](resultados/ber_es_n0.png)

O mesmo CSV com o eixo na SNR de cada símbolo no canal (Es/N0 = Eb/N0 · k). Para a mesma potência por símbolo o QPSK erra mais que o BPSK, porque divide a energia do símbolo entre 2 bits (3 dB). O Manchester aparece 3 dB melhor porque cada bit usa 2 símbolos, mas isso custa metade da taxa.

![constelações](resultados/constelacoes.png)

Em 4 dB as nuvens já encostam na fronteira de decisão (os eixos). Em 10 dB ficam bem separadas.

### Eficiência espectral

| Cadeia | bits/s/Hz |
|---|---:|
| BPSK | 1 |
| QPSK | 2 |
| BPSK + Manchester | 0,5 |
| QPSK + Manchester | 1 |

Considerando pulso ideal de Nyquist (banda = taxa de símbolos), a eficiência é bits por símbolo x taxa do código. O Manchester tem taxa ½.

### Conclusão

- QPSK tem a mesma BER por bit que o BPSK e leva o dobro de bits na mesma banda. Não tem motivo pra usar BPSK nesse canal.
- O Manchester não melhora nem piora a BER por bit (com o receptor comparando as metades). O que ele muda é a banda, que cai pela metade. Em troca garante transição em todo bit (sincronismo), não tem DC e acusa ruído pelos pares inválidos. Em 6 dB foram uns 45 mil pares inválidos para 2,4 mil bits errados no BPSK, ou seja, ele acusa muito mais do que erra de fato.
- Se o receptor lesse só um chip do par, cada bit usaria metade da energia e o Manchester perderia 3 dB. Por isso a decisão compara as duas metades.

## Vídeo

(link do vídeo)
