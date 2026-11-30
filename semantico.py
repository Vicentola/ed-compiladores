# Analisador semântico: confere se o programa faz sentido depois que o parser montou a árvore.
# A regra aqui é a das variáveis: uma variável só pode ser lida depois de receber valor com 'set'.
# Para isso ele mantém uma TABELA DE SÍMBOLOS (nome -> endereço) e percorre a árvore na ordem
# do programa. Para no primeiro erro (levanta ErroSemantico).
# A tabela também é entregue ao gerador de código, que usa o endereço de cada variável.

from dataclasses import dataclass

from arvore import Numero, Variavel, Operacao, Imprimir, Atribuicao, Se, Enquanto, Bloco
from erros import ErroSemantico


# Uma entrada da tabela de símbolos: o que o compilador sabe sobre uma variável.
@dataclass
class Simbolo:
    nome: str
    # Posição da variável na memória do programa MEPA (0, 1, 2...). Cada variável nova pega a próxima.
    endereco: int
    # Linha do 'set' que criou a variável (só informativa).
    linha: int


class Semantico:

    def __init__(self):
        # nome da variável -> Simbolo. Cresce conforme os 'set' são encontrados.
        self.tabela = {}

    # Ponto de entrada: recebe a lista de comandos que o parser devolveu e analisa um por vez, em ordem.
    # Devolve a tabela de símbolos (também fica guardada em self.tabela).
    def analisar(self, comandos):
        for comando in comandos:
            self.comando(comando)
        return self.tabela

    # Analisa UM comando. O tipo do nó (Atribuicao, Imprimir, Se...) decide o que fazer.
    def comando(self, no):
        if isinstance(no, Atribuicao):
            # A expressão é analisada ANTES de registrar a variável. Assim (set x (+ x 1)) com 'x'
            # ainda sem valor é erro: se registrasse primeiro, o 'x' da expressão pareceria válido.
            self.expressao(no.expressao)
            # O primeiro 'set' cria a variável (e dá a ela o próximo endereço); os seguintes só atualizam o valor.
            if no.nome not in self.tabela:
                self.tabela[no.nome] = Simbolo(no.nome, len(self.tabela), no.linha)

        elif isinstance(no, Imprimir):
            self.expressao(no.expressao)

        elif isinstance(no, Se):
            # Condição, ramo verdadeiro e ramo falso, na ordem em que aparecem no programa.
            self.expressao(no.condicao)
            self.comando(no.verdadeiro)
            self.comando(no.falso)

        elif isinstance(no, Enquanto):
            self.expressao(no.condicao)
            self.comando(no.comando)

        elif isinstance(no, Bloco):
            # begin é só um agrupador: analisa cada comando de dentro, em ordem.
            for filho in no.comandos:
                self.comando(filho)

        else:
            raise TypeError(f"Nó de comando desconhecido: {no!r}")

    # Analisa UMA expressão. Só a leitura de variável pode dar erro.
    def expressao(self, no):
        if isinstance(no, Numero):
            # Constante: não há nada para conferir.
            return

        if isinstance(no, Variavel):
            # Leitura de variável: ela precisa já estar na tabela, ou seja, ter recebido valor antes.
            if no.nome not in self.tabela:
                raise ErroSemantico(no.nome, no.linha)
            return

        if isinstance(no, Operacao):
            # Confere os dois operandos, da esquerda para a direita (o erro reportado é o primeiro do texto).
            self.expressao(no.esquerda)
            self.expressao(no.direita)
            return

        raise TypeError(f"Nó de expressão desconhecido: {no!r}")
