"""Converte imagens protegidas do RPG Maker (.png_ e .rpgmvp) em PNG normal.

Uso pelo terminal:
    python converter.py                  (lê config.toml, ao lado do programa)
    python converter.py outro.toml       (lê outro arquivo de configuração)

O arquivo TOML informa a pasta principal ("origem") e a de saída ("saida").
Procura em todas as subpastas e salva tudo junto na pasta de saída.
Nomes repetidos ganham um número: Porta.png, Porta_1.png, Porta_2.png...
Os originais não são alterados. Requer Python 3.11 ou mais novo.
"""
import os
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    sys.exit("Este programa precisa do Python 3.11 ou mais novo.")

INICIO_PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452")
FIM_PNG = bytes.fromhex("49454e44ae426082")
EXTENSOES = {".png_", ".rpgmvp"}


def converter(dados):
    """Devolve os bytes do PNG ou gera ValueError se o arquivo não servir."""
    if dados[:5] != b"RPGMV":
        raise ValueError("não é uma imagem protegida do RPG Maker")
    if not dados.endswith(FIM_PNG):
        raise ValueError("arquivo incompleto ou corrompido")
    return INICIO_PNG + dados[32:]


def ler_config(caminho):
    """Lê o TOML e devolve (origem, saida)."""
    try:
        config = tomllib.loads(caminho.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        sys.exit(f"Arquivo de configuração não encontrado: {caminho}")
    except (OSError, UnicodeDecodeError) as erro:
        sys.exit(f"Não foi possível ler {caminho}: {erro}")
    except tomllib.TOMLDecodeError as erro:
        sys.exit(
            f"Erro em {caminho}: {erro}\n"
            "Escreva os endereços entre aspas simples, por exemplo:\n"
            "origem = 'C:\\MeuJogo\\img'"
        )

    origem = config.get("origem")
    saida = config.get("saida", "output")
    for nome, valor in (("origem", origem), ("saida", saida)):
        if not isinstance(valor, str) or not valor.strip():
            sys.exit(f'Preencha "{nome}" em {caminho}')

    # Endereços relativos contam a partir da pasta do arquivo TOML
    base = caminho.parent
    return tuple(
        (base / Path(valor.strip()).expanduser()).resolve()
        for valor in (origem, saida)
    )


def escolher_destino(saida, nome, png, usados):
    """Acha um nome livre; reaproveita o PNG igual de uma execução anterior."""
    destino = saida / f"{nome}.png"
    numero = 0
    while destino.name.lower() in usados or (
        destino.exists() and destino.read_bytes() != png
    ):
        numero += 1
        destino = saida / f"{nome}_{numero}.png"
    return destino


def main():
    if len(sys.argv) > 1:
        caminho = Path(sys.argv[1]).resolve()
    else:
        caminho = Path(__file__).resolve().parent / "config.toml"
    origem, saida = ler_config(caminho)
    if not origem.is_dir():
        sys.exit(f'Pasta não encontrada: {origem}\nConfira "origem" em {caminho}')

    convertidos = 0
    falhas = []
    usados = set()

    for pasta, subpastas, nomes in os.walk(origem):
        subpastas.sort()  # mesma ordem sempre, para repetir os mesmos nomes
        for nome in sorted(nomes):
            arquivo = Path(pasta) / nome
            if arquivo.suffix.lower() not in EXTENSOES:
                continue
            relativo = arquivo.relative_to(origem)
            try:
                png = converter(arquivo.read_bytes())
                destino = escolher_destino(saida, arquivo.stem, png, usados)
                saida.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(png)
            except (OSError, ValueError) as erro:
                falhas.append((relativo, erro))
                continue
            usados.add(destino.name.lower())
            convertidos += 1
            print(f"Convertido: {relativo} -> {destino.name}")

    print(f"\n{convertidos} imagem(ns) convertida(s).")
    if convertidos:
        print(f"Salvas em: {saida}")
    if falhas:
        print(f"{len(falhas)} arquivo(s) não convertido(s):")
        for relativo, erro in falhas:
            print(f"  {relativo}: {erro}")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
