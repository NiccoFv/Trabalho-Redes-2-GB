# Trabalho 2 - Redes de Computadores (GB)

Simulador de transmissão digital em Python. Uma mensagem em ASCII vira bits e pode passar pela codificação Manchester antes da modulação em BPSK ou QPSK. O canal soma ruído AWGN e o receptor tenta recuperar o texto. A comparação usa as quatro combinações, com e sem Manchester, pra ver o efeito na BER e na eficiência espectral.

```mermaid
flowchart TD
    texto["Texto ASCII"] --> enviados["Bits enviados"]
    enviados --> linha["Manchester (opcional)"]
    linha --> modulacao["Modulação BPSK ou QPSK"]
    modulacao --> canal["Canal AWGN"]
    snr["SNR ajustável"] -.-> canal
    canal --> demodulacao["Demodulação"]
    demodulacao --> decodificacao["Decodificação (quando usada)"]
    decodificacao --> recebidos["Bits recebidos"]
    recebidos --> saida["Texto recebido"]
    enviados -.-> ber["Cálculo da BER"]
    recebidos -.-> ber
```

## Arquivos

```text
Trabalho-Redes-2-GB/
├── fonte.py       texto ASCII <-> bits
├── linha.py       codificação e decodificação Manchester
├── modulacao.py   BPSK e QPSK com Gray
├── canal.py       ruído AWGN para uma Eb/N0
├── teoria.py      BER teórica
├── simulador.py   cadeia completa e os modos demo e curvas
└── resultados/    CSV, log e gráficos da rodada de comparação
```

## Como instalar

Precisa de Python 3. O `pip` instala o NumPy e o Matplotlib a partir de `requirements.txt`.

```bash
git clone https://github.com/NiccoFv/Trabalho-Redes-2-GB.git
cd Trabalho-Redes-2-GB
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

No Windows, use `py -m venv .venv` pra criar o ambiente e `.\.venv\Scripts\Activate.ps1` pra ativar no PowerShell. Depois rode `pip install -r requirements.txt`.

## Como usar

### O modo `demo` mostra cada etapa de uma transmissão

```bash
python simulador.py demo --mensagem "Redes de Computadores" --modulacao qpsk --linha manchester --snr 0 --seed 43
```

| Parâmetro | Valores | Padrão |
|---|---|---|
| `--mensagem` | texto ASCII | frase de exemplo |
| `--modulacao` | `bpsk`, `qpsk` | `qpsk` |
| `--linha` | `nenhuma` (sem codificação), `manchester` | `nenhuma` |
| `--snr` | Eb/N0 em dB | `6` |
| `--seed` | semente do ruído | `1` |
| `--pausa` | espera Enter entre as etapas | desligado |

O comando acima usa QPSK + Manchester a 0 dB. Esta foi a saída no fim da execução.

```text
[7/7] Resultado
  Enviada  : Redes de Computadores
  Recebida : ?ef?{ ee"C??pqtadords
  Erros    : 10 de 168 bits
  BER      : 5.9524e-02
  Teórica  : 7.8650e-02
```

Trocando `--snr 0` por `--snr 10`, a mesma mensagem chegou inteira, com 0 erros em 168 bits. Uma mensagem curta dá uma ideia do efeito do ruído. Pra medir a BER com mais precisão, o modo `curvas` repete a mensagem até completar o número de bits pedido.

### O modo `curvas` gera os gráficos BER x SNR

Este é o comando da rodada salva em `resultados/`.

```bash
python simulador.py curvas --snr-min 0 --snr-max 12 --passo 0.5 --bits 4000000 --seed 43
```

O programa repete a mensagem até completar 4 milhões de bits por ponto e testa cada cadeia de 0 a 12 dB, de 0,5 em 0,5 dB. A cada execução grava estes arquivos em `resultados/`.

- `ber.csv` com erros, BER medida, BER teórica e pares inválidos do Manchester por cadeia e SNR
- `simulacao.log` com os parâmetros e uma linha por ponto
- `ber_ebn0.png`, `ber_es_n0.png`, `constelacoes.png` e `formas_de_onda.png`

Pra uma rodada mais rápida, `python simulador.py curvas` usa passo de 1 dB, 1 milhão de bits por ponto e seed 42. Os limites padrão são 0 e 12 dB. Use `--mensagem` pra trocar o texto de entrada.

## Como funciona

**Fonte.** Cada caractere vira 8 bits (`'R'` = 82 = `01010010`). O programa pede texto ASCII, então caracteres como `ç` e `ã` são recusados. Na volta, qualquer byte fora da faixa ASCII imprimível aparece como `?`.

**Manchester** (IEEE 802.3). Bit 0 vira `10` e bit 1 vira `01`. Na forma de onda antes da modulação, os dois chips têm níveis opostos. Isso garante uma transição no meio do bit, o que ajuda a recuperar o relógio, e deixa o nível médio em zero. Sem codificação, o bit vai direto pro modulador.

![Forma de onda Manchester antes da modulação](resultados/formas_de_onda.png)

**Modulação.** Chip 0 vira -1 e chip 1 vira +1. No BPSK é um chip por símbolo. No QPSK são dois, um no eixo I e outro no Q, divididos por √2 pra manter a energia por símbolo em Es = 1 (mapeamento Gray). Com Manchester, o QPSK põe os dois chips do par no mesmo símbolo e usa só dois pontos opostos da constelação. O canal trabalha com os pontos I + jQ em banda base.

**Canal AWGN.** Soma ruído gaussiano em I e Q. `--snr` é a Eb/N0 em dB, a razão entre a energia por bit de informação e a densidade de ruído. Com Es = 1, N0 = 1 / (k · Eb/N0), usando a razão em escala linear na fórmula. O k é o número de bits de informação por símbolo e cai pela metade com Manchester.

**Receptor.** Sem Manchester, basta decidir pelo sinal de I no BPSK e pelo de I e Q no QPSK. Com Manchester, o receptor compara os valores dos dois chips antes dessa decisão. Se o segundo é maior, sai 1. Se o primeiro é maior, sai 0. Assim o receptor usa a energia dos dois chips. Ele também conta quantos pares virariam `00` ou `11` se a decisão fosse feita chip a chip.

**BER.** Divide o número de bits de informação errados pelo total enviado. A curva teórica para BPSK e QPSK em AWGN é ½·erfc(√(Eb/N0)), com Eb/N0 em escala linear. Com o receptor comparando os dois chips, a mesma curva vale pras cadeias com Manchester.

## Resultados

O `ber.csv` tem 100 medições. São 25 pontos por cadeia, com 4 milhões de bits em cada ponto e seed 43. O `simulacao.log` guarda a contagem de erros e de pares inválidos em cada ponto.

![BER x Eb/N0 nas quatro cadeias](resultados/ber_ebn0.png)

| Eb/N0 | BPSK | QPSK | BPSK + Manchester | QPSK + Manchester | Teórica |
|---:|---:|---:|---:|---:|---:|
| 0 dB | 7,88e-2 | 7,87e-2 | 7,87e-2 | 7,86e-2 | 7,86e-2 |
| 4 dB | 1,25e-2 | 1,26e-2 | 1,25e-2 | 1,26e-2 | 1,25e-2 |
| 6 dB | 2,37e-3 | 2,39e-3 | 2,42e-3 | 2,39e-3 | 2,39e-3 |
| 6,5 dB | 1,40e-3 | 1,40e-3 | 1,42e-3 | 1,40e-3 | 1,40e-3 |
| 7 dB | 7,77e-4 | 7,79e-4 | 7,73e-4 | 8,01e-4 | 7,73e-4 |
| 8 dB | 1,85e-4 | 1,94e-4 | 1,88e-4 | 2,01e-4 | 1,91e-4 |
| 10 dB | 1,75e-6 | 4,50e-6 | 2,50e-6 | 3,50e-6 | 3,87e-6 |
| 11 dB | 2,50e-7 | 2,50e-7 | 2,50e-7 | 5,00e-7 | 2,61e-7 |
| 11,5 dB | 0 | 0 | 0 | 0 | 5,33e-8 |
| 12 dB | 0 | 0 | 0 | 0 | 9,01e-9 |

Em 10 dB foram de 7 a 18 erros por cadeia. Em 11 dB foram 2 erros no QPSK + Manchester e 1 em cada uma das outras cadeias. Em 11,5 e 12 dB, as quatro passaram 4 milhões de bits sem erro observado em cada ponto. Esses zeros ficam no CSV e na tabela. O gráfico usa escala logarítmica, então só desenha os pontos medidos com erro.

As quatro cadeias ficam perto da mesma curva em Eb/N0. Em 6,5 dB todas ficaram acima de BER de 10⁻³ e em 7 dB todas ficaram abaixo. Interpolando entre os dois pontos na escala do gráfico, dá uns 6,8 dB nas quatro.

![BER x Es/N0 nas quatro cadeias](resultados/ber_es_n0.png)

É o mesmo CSV com o eixo na razão por símbolo (Es/N0 = Eb/N0 · k em escala linear). Sem Manchester, o QPSK divide a energia do símbolo entre dois bits. Pra chegar na mesma BER, ele precisa de uns 3 dB a mais de Es/N0 que o BPSK. Em cada modulação, o Manchester leva metade dos bits de informação por símbolo, então precisa de uns 3 dB a menos de Es/N0 pra mesma BER, com metade da taxa na mesma banda.

![Constelações de BPSK e QPSK em 4 e 10 dB](resultados/constelacoes.png)

As constelações são de BPSK e QPSK sem Manchester, a 4 e 10 dB de Eb/N0. Em 4 dB as nuvens chegam perto das fronteiras de decisão. Em 10 dB ficam mais separadas, o que bate com a queda da BER na tabela.

### Eficiência espectral

| Cadeia | bits/s/Hz |
|---|---:|
| BPSK | 1 |
| QPSK | 2 |
| BPSK + Manchester | 0,5 |
| QPSK + Manchester | 1 |

Considerando pulso ideal de Nyquist (banda = taxa de símbolos), a eficiência é o número de bits de informação por símbolo. Com Manchester são dois chips pra cada bit, então a eficiência cai pela metade em cada modulação. Pra manter a mesma taxa útil, a banda exigida dobra.

### Conclusão

- Com a mesma Eb/N0, BPSK e QPSK ficaram com BER parecida. Sem Manchester, o QPSK leva o dobro de bits na mesma banda e foi o mais eficiente dos quatro esquemas.
- Com Manchester, comparar os dois chips manteve a BER por bit perto da curva sem codificação. Em 6 dB, o BPSK + Manchester teve uns 179 mil pares inválidos e 9,7 mil bits errados. Mesmo quando os dois chips caem do mesmo lado do zero, a comparação entre eles ainda pode recuperar o bit certo.

## Vídeo

O vídeo mostra o modo `demo` e roda `curvas` com os parâmetros padrão. Os arquivos acima são da rodada maior descrita neste README.

[Demonstração do simulador no YouTube](https://youtu.be/y8Xxt-N2HHc)
