# Gerador de código MEPA: percorre a árvore (já conferida pelo semântico) e produz as instruções.
# MEPA é uma máquina de PILHA: para calcular (+ a b) empilha-se a, empilha-se b e manda-se SOMA,
# que tira os dois do topo e empilha o resultado. As variáveis ficam em posições de memória
# reservadas no começo (AMEM) e liberadas no fim (DMEM); o endereço de cada uma vem da tabela
# de símbolos do semântico. Os desvios (if, while) usam rótulos (L1, L2...) e as instruções DSVS e DSVF.

from arvore import Numero, Variavel, Operacao, Imprimir, Atribuicao, Se, Enquanto, Bloco


# Operador da linguagem -> instrução MEPA que o executa.
# Comparações: CMME menor, CMMA maior, CMEG menor ou igual, CMAG maior ou igual, CMIG igual, CMDG diferente.
# Cada uma deixa 1 (verdadeiro) ou 0 (falso) no topo da pilha. O '%' não está aqui porque é tratado à parte.
OPERADORES = {
    '+': 'SOMA',
    '-': 'SUBT',
    '*': 'MULT',
    '/': 'DIVI',
    '<': 'CMME',
    '>': 'CMMA',
    '<=': 'CMEG',
    '>=': 'CMAG',
    '==': 'CMIG',
    '!=': 'CMDG',
}


class Gerador:

    # tabela: a tabela de símbolos devolvida por Semantico.analisar (nome -> Simbolo com o endereço).
    def __init__(self, tabela):
        self.tabela = tabela
        # Lista de linhas de código MEPA, em ordem de execução.
        self.codigo = []
        # Contador para criar rótulos novos (L1, L2, ...) sem nunca repetir.
        self.contador_rotulos = 0

    # Ponto de entrada: gera o programa MEPA completo e devolve a lista de linhas.
    # Estrutura: INPP (início), AMEM (reserva memória das variáveis), os comandos, DMEM (libera), PARA (fim).
    def gerar(self, comandos):
        self.codigo = []
        self.contador_rotulos = 0
        total = len(self.tabela)

        self.emitir('INPP')
        # Programa sem variáveis não precisa reservar nem liberar memória.
        if total > 0:
            self.emitir('AMEM', total)

        for comando in comandos:
            self.comando(comando)

        if total > 0:
            self.emitir('DMEM', total)
        self.emitir('PARA')

        return self.codigo

    # Acrescenta uma instrução ao fim do código. 'argumento' é opcional (CRCT 10, DSVF L1...).
    def emitir(self, instrucao, argumento = None):
        if argumento is None:
            self.codigo.append(f"    {instrucao}")
        else:
            self.codigo.append(f"    {instrucao} {argumento}")

    # Cria um rótulo novo: L1, L2, ...
    def novo_rotulo(self):
        self.contador_rotulos += 1
        return f"L{self.contador_rotulos}"

    # Marca a posição do rótulo no código. 'NADA' não faz nada: só existe para o rótulo ter onde ficar.
    def marcar(self, rotulo):
        self.codigo.append(f"{rotulo}: NADA")

    # Endereço de uma variável no formato 'nível,deslocamento'. O programa não tem funções, então o
    # nível léxico é sempre 0 e o deslocamento é a posição da variável na tabela.
    def endereco(self, nome):
        return f"0,{self.tabela[nome].endereco}"

    # Gera o código de UM comando.
    def comando(self, no):
        if isinstance(no, Atribuicao):
            # (set x expr): calcula expr (o valor fica no topo da pilha) e guarda em x.
            self.expressao(no.expressao)
            self.emitir('ARMZ', self.endereco(no.nome))

        elif isinstance(no, Imprimir):
            # (print expr): calcula expr e imprime o topo da pilha.
            self.expressao(no.expressao)
            self.emitir('IMPR')

        elif isinstance(no, Se):
            #       <condição>
            #       DSVF L1        condição falsa (0): pula para o ramo falso
            #       <verdadeiro>
            #       DSVS L2        terminou o verdadeiro: pula o ramo falso
            #   L1: NADA
            #       <falso>
            #   L2: NADA
            rotulo_falso = self.novo_rotulo()
            rotulo_fim = self.novo_rotulo()
            self.expressao(no.condicao)
            self.emitir('DSVF', rotulo_falso)
            self.comando(no.verdadeiro)
            self.emitir('DSVS', rotulo_fim)
            self.marcar(rotulo_falso)
            self.comando(no.falso)
            self.marcar(rotulo_fim)

        elif isinstance(no, Enquanto):
            #   L1: NADA           volta para cá a cada repetição
            #       <condição>
            #       DSVF L2        condição falsa (0): sai do laço
            #       <corpo>
            #       DSVS L1        volta e testa a condição de novo
            #   L2: NADA
            rotulo_inicio = self.novo_rotulo()
            rotulo_fim = self.novo_rotulo()
            self.marcar(rotulo_inicio)
            self.expressao(no.condicao)
            self.emitir('DSVF', rotulo_fim)
            self.comando(no.comando)
            self.emitir('DSVS', rotulo_inicio)
            self.marcar(rotulo_fim)

        elif isinstance(no, Bloco):
            # begin não gera instrução própria: só gera os comandos de dentro, em sequência.
            for filho in no.comandos:
                self.comando(filho)

        else:
            raise TypeError(f"Nó de comando desconhecido: {no!r}")

    # Gera o código de UMA expressão. Ao terminar, o valor dela está no topo da pilha.
    def expressao(self, no):
        if isinstance(no, Numero):
            # Constante: empilha o valor. Inteiro é normalizado ('007' vira 7); decimal fica como foi escrito.
            if '.' in no.valor:
                valor = no.valor
            else:
                valor = str(int(no.valor))
            self.emitir('CRCT', valor)

        elif isinstance(no, Variavel):
            # Leitura de variável: empilha o valor guardado no endereço dela.
            self.emitir('CRVL', self.endereco(no.nome))

        elif isinstance(no, Operacao):
            if no.operador == '%':
                # MEPA não tem instrução de resto, então usa-se a % b = a - (a / b) * b.
                # Como as expressões não têm efeito colateral, é seguro gerar 'a' e 'b' duas vezes.
                self.expressao(no.esquerda)      # a
                self.expressao(no.esquerda)      # a a
                self.expressao(no.direita)       # a a b
                self.emitir('DIVI')              # a (a/b)
                self.expressao(no.direita)       # a (a/b) b
                self.emitir('MULT')              # a ((a/b)*b)
                self.emitir('SUBT')              # a - (a/b)*b
            else:
                # Operação comum: empilha o operando esquerdo, depois o direito, e manda a instrução,
                # que tira os dois do topo e empilha o resultado.
                self.expressao(no.esquerda)
                self.expressao(no.direita)
                self.emitir(OPERADORES[no.operador])

        else:
            raise TypeError(f"Nó de expressão desconhecido: {no!r}")
