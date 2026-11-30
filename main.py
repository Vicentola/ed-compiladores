# Ponto de entrada: lê um arquivo Mini-LISP, roda o scanner, o parser, o analisador semântico
# e o gerador, e imprime o código MEPA ou a mensagem do primeiro erro.
# Uso: python main.py <arquivo> [--tabela]   (--tabela mostra também a tabela de símbolos)

import sys

from scanner import Scanner
from parser import Parser
from semantico import Semantico
from gerador import Gerador
from erros import ErroLexico, ErroSintatico, ErroSemantico


def main():
    # sys.argv[0] é o nome do script; sem mais nada na linha de comando, falta o caminho do arquivo.
    if len(sys.argv) < 2:
        print("Uso: python main.py <arquivo>")
        return

    caminho = sys.argv[1]

    try:
        # 'utf-8-sig' descarta o marcador (BOM) que alguns editores do Windows gravam no começo do arquivo.
        with open(caminho, 'r', encoding='utf-8-sig') as arquivo:
            texto = arquivo.read()

        # Etapa 1 (léxico): texto -> lista de tokens.
        tokens = Scanner(texto).scan()
        # Etapa 2 (sintático): tokens -> lista de comandos (a árvore).
        comandos = Parser(tokens).programa()
        # Etapa 3 (semântico): confere as variáveis e monta a tabela de símbolos.
        semantico = Semantico()
        semantico.analisar(comandos)
        # Etapa 4 (gerador): árvore + tabela de símbolos -> lista de linhas de código MEPA.
        codigo = Gerador(semantico.tabela).gerar(comandos)

    # O arquivo informado não existe.
    except FileNotFoundError:
        print(f"Arquivo não encontrado: {caminho}")

    # Erro do enunciado: mostra só a mensagem, sem traceback.
    except (ErroLexico, ErroSintatico, ErroSemantico) as erro:
        print(erro)

    # Sem erros: imprime o código MEPA (e antes dele a tabela de símbolos, se pedida com --tabela).
    else:
        if '--tabela' in sys.argv[2:]:
            print("Tabela de símbolos:")
            for simbolo in semantico.tabela.values():
                print(f"  {simbolo.nome}  endereço {simbolo.endereco}  (linha {simbolo.linha})")
            print()
            print("Código MEPA:")
        for linha in codigo:
            print(linha)


if __name__ == '__main__':
    main()




    

