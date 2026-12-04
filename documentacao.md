# Documentação do projeto — Trabalho Prático de PAA

## 1. Visão geral

O programa implementa uma aplicação para trabalhar com três problemas de otimização sobre uma representação simplificada do metrô de Paris:

- **Problema A — Máximo de estações:** encontrar o maior ciclo simples que começa e termina em uma estação escolhida.
- **Problema B — Instalação de guichês:** encontrar um menor conjunto de estações onde instalar guichês, de modo que todas as estações tenham um guichê nelas ou em uma estação vizinha.
- **Problema C — Períodos de manutenção:** colorir as estações com o menor número de cores possível, sem que duas estações ligadas diretamente tenham a mesma cor.

Para cada problema, o código disponibiliza três estratégias: força bruta, branch-and-bound e uma estratégia aproximada gulosa. A aplicação também possui uma interface gráfica, um gerador de conjuntos de teste e um modo de execução em lote para produzir resultados em CSV.

O arquivo principal é `main.py`. Os conjuntos de teste são armazenados na pasta `data/`, e os CSVs produzidos pelo modo de experimentos são gravados em `result/`.

---

## 2. Bibliotecas e organização inicial

O programa utiliza a biblioteca **NiceGUI** para construir a interface web. As demais bibliotecas cuidam de tarefas específicas:

| Biblioteca | Utilização no projeto |
|---|---|
| `csv` | Gravar os resultados dos experimentos em formato CSV. |
| `itertools` | Gerar combinações de estações na força bruta do problema B. |
| `json` | Transportar o resultado de uma execução entre processos. |
| `math` | Operações matemáticas, como distância e arredondamento para cima. |
| `os`, `sys` | Acessar argumentos, caminhos e encerrar processos. |
| `subprocess` | Executar cada experimento exato em um processo separado. |
| `threading` | Criar um cronômetro de segurança para encerrar uma execução. |
| `time` | Medir duração e controlar limites de tempo. |
| `datetime` | Identificar os arquivos CSV com data e hora. |
| `html.escape` | Escapar os nomes das estações antes de inseri-los no SVG. |
| `pathlib.Path` | Trabalhar com caminhos de arquivos e pastas. |

Os caminhos principais são definidos a partir da localização do próprio arquivo:

```python
PASTA = Path(__file__).resolve().parent
DADOS = PASTA / 'data'
```

Assim, o programa procura a pasta `data/` ao lado de `main.py`, em vez de depender da pasta em que o terminal foi aberto.

O dicionário `estado` mantém os dados carregados e utilizados pela interface:

```python
estado = {
    'estacoes': {},
    'linhas': [],
    'adj': {},
    'arestas': {},
    'destaque': {},
}
```

Ele guarda as coordenadas das estações, as linhas e seus trechos, a lista de vizinhos de cada estação, as arestas com suas cores e os destaques que devem aparecer no mapa.

---

## 3. Como o grafo do metrô foi construído

### 3.1. O que cada elemento representa

O metrô é modelado como um **grafo não direcionado**:

- **Vértice (ou nó):** uma estação.
- **Aresta:** uma ligação direta entre duas estações consecutivas de uma linha.
- **Grau de um vértice:** quantidade de estações vizinhas conectadas diretamente a ele.

Por exemplo, se uma linha contém a sequência `A — B — C`, são criadas as arestas `A-B` e `B-C`. Não é criada uma aresta direta entre `A` e `C`, porque essas estações não são consecutivas nessa sequência.

O grafo é não direcionado porque a ligação entre duas estações pode ser percorrida nos dois sentidos. Por isso, em `montar_grafo`, cada trecho `(a, b)` é registrado nas duas listas de adjacência:

```python
adj[a].add(b)
adj[b].add(a)
```

O uso de `set` evita que uma mesma estação vizinha seja repetida na lista de adjacência.

### 3.2. Como as linhas e estações foram escolhidas

O código contém duas estruturas que descrevem o mapa:

- `COORD_GERADOR`: associa o nome de cada estação a uma posição `(x, y)` no desenho.
- `LINHAS_GERADOR`: associa o identificador de cada linha à sua cor e à sequência de estações que formam seus ramos.

Um exemplo simplificado da estrutura é:

```python
1: ('amarela', [[
    'La_Défense',
    'Charles_de_Gaulle-Étoile',
    'Franklin_D._Roosevelt',
    'Champs-Élysées_Clemenceau',
    'Concorde',
    'Châtelet'
]])
```

A lista representa a ordem das estações naquela linha. A função `gerar_arquivos` percorre cada ramo e utiliza:

```python
trechos = [
    (a, b)
    for ramo in ramos
    for a, b in zip(ramo, ramo[1:])
]
```

O `zip(ramo, ramo[1:])` combina cada estação com a seguinte. Para a sequência `A, B, C`, o resultado é `[(A, B), (B, C)]`.

As coordenadas foram definidas manualmente para organizar visualmente as estações e aproximar o desenho da disposição do mapa. Elas são coordenadas de desenho, não coordenadas geográficas. O SVG utiliza esses valores para posicionar os círculos e traçar as ligações.

### 3.3. Por que algumas linhas têm mais de um ramo

A estrutura permite que uma linha tenha vários ramos. A linha 13, por exemplo, possui duas sequências no código. Cada sequência gera seus próprios trechos. Isso permite representar ramificações sem criar uma ligação artificial entre o final de um ramo e o começo de outro.

### 3.4. Como o grafo é montado a partir dos arquivos

A função `montar_grafo(estacoes, linhas)` recebe os dados lidos dos arquivos `.txt` e cria:

1. `adj`: um dicionário em que cada estação aponta para um conjunto de vizinhas;
2. `arestas`: um dicionário em que cada par de estações guarda a identificação e a cor da linha que o utiliza.

A chave da aresta é ordenada:

```python
chave = tuple(sorted((a, b)))
```

Isso faz com que `A-B` e `B-A` sejam tratados como a mesma ligação. Se duas linhas diferentes compartilham o mesmo trecho, a aresta lógica continua sendo uma só para os algoritmos, mas o dicionário `arestas` guarda as informações das duas linhas para que o desenho possa mostrar as duas cores.

A função também verifica inconsistências:
- estação citada em uma linha, mas ausente do arquivo de estações;
- trecho que liga uma estação a ela mesma;
- arquivos vazios ou com estrutura inválida.

Essas verificações evitam executar os algoritmos sobre um grafo incompleto ou inconsistente.

---

## 4. Os conjuntos de teste e a quantidade de simulações

### 4.1. Por que existem cinco conjuntos

O gerador seleciona cinco subconjuntos progressivos de linhas:

```python
CONJUNTOS_GERADOR = {
    '03linhas': [1, 2, 3],
    '04linhas': [1, 2, 3, 4],
    '06linhas': [1, 2, 3, 4, 6, 9],
    '08linhas': [1, 2, 3, 4, 6, 9, 11, 12],
    '10linhas': [1, 2, 3, 4, 6, 9, 11, 12, 13, 14],
}
```

A seleção das linhas está relacionada ao cálculo registrado no comentário do código:

```python
# matriculas: 866767 + 874201 + 835625 + 775258 = 3351851 -> N = 3351851 mod 5 = 1
# linhas canvas (N=1): 1, 2, 3, 4, 6, 9, 11, 12, 13, 14
```

A partir dessa seleção, são montados conjuntos com 3, 4, 6, 8 e 10 linhas. Como as linhas compartilham estações, a quantidade de estações não é simplesmente a soma das estações de cada linha: uma estação compartilhada é contada uma única vez no grafo.

### 4.2. Quantidades de cada conjunto

Considerando as sequências de estações e os trechos definidos em `LINHAS_GERADOR`, os conjuntos possuem:

| Conjunto | Linhas | Estações (vértices) | Arestas distintas |
|---|---:|---:|---:|
| `03linhas` | 3 | 24 | 25 |
| `04linhas` | 4 | 30 | 33 |
| `06linhas` | 6 | 36 | 46 |
| `08linhas` | 8 | 40 | 56 |
| `10linhas` | 10 | 45 | 68 |

A quantidade de arestas é a quantidade de ligações distintas no grafo. Se duas linhas compartilham o mesmo trecho, ele não é contado duas vezes como aresta para os algoritmos.

### 4.3. Como é calculado o total de execuções de `--rodar`

O comando `--rodar` compara os dois métodos exatos:

- `branch_bound`;
- `forca_bruta`.

O código calcula:

```python
metodos_exatos = ['branch_bound', 'forca_bruta']
total = len(problemas) * len(conjuntos) * len(metodos_exatos)
```

Portanto, quando são selecionados os três problemas (`A`, `B` e `C`) e os cinco conjuntos, temos:

\[
3 \times 5 \times 2 = 30
\]

Isso significa **30 execuções exatas**: para cada problema e para cada conjunto, roda-se uma vez a força bruta e uma vez o branch-and-bound.

A aproximação também é executada em cada conjunto para servir de referência de tempo e de solução, mas ela não entra nesse número de 30 execuções exatas. São mais:

\[
3 \times 5 = 15
\]

execuções aproximadas. Assim, no cenário completo, o CSV pode conter **45 registros de execução**: 30 exatos e 15 aproximados.

Se forem selecionados apenas dois problemas, por exemplo A e C, o total exato passa a ser:

\[
2 \times 5 \times 2 = 20
\]

A quantidade de estações e arestas influencia o custo de cada execução, mas não altera diretamente essa fórmula. O número de execuções depende da quantidade de problemas selecionados, da quantidade de conjuntos encontrados na pasta `data/` e dos dois métodos exatos.

### 4.4. O limite de tempo

O tempo máximo teórico é calculado assim:

```python
maximo = total * timeout
```

Com 30 execuções exatas e limite de 60 segundos, por exemplo, o pior caso estimado é:

\[
30 \times 60 = 1800\text{ segundos} = 30\text{ minutos}
\]

É uma estimativa de pior caso: algumas execuções podem terminar antes do limite. A aproximação é executada antes dos métodos exatos e seu tempo é medido separadamente.

---

## 5. Geração dos arquivos de entrada — `--gerar`

O comando:

```bash
python main.py --gerar
```

executa a função `gerar_arquivos()`.

Ela cria a pasta `data/`, caso ainda não exista, e gera dois arquivos para cada conjunto:

- `estacoes_03linhas.txt`, `estacoes_04linhas.txt` etc.;
- `linhas_03linhas.txt`, `linhas_04linhas.txt` etc.

O arquivo de estações contém uma estação por linha, no formato:

```text
Nome_da_Estacao x y
```

Exemplo ilustrativo:

```text
La_Défense 90 390
Charles_de_Gaulle-Étoile 285 390
Franklin_D._Roosevelt 430 390
```

O nome usa `_` no lugar de espaços para que seja possível separar o nome das duas coordenadas.

O arquivo de linhas contém um cabeçalho por linha de metrô:

```text
Linha1 amarela 9
La_Défense Charles_de_Gaulle-Étoile
Charles_de_Gaulle-Étoile Franklin_D._Roosevelt
...
```

O número no cabeçalho informa quantos trechos devem ser lidos para aquela linha. Em seguida aparecem exatamente esses pares de estações.

A função percorre as linhas escolhidas, transforma cada sequência de estações em trechos consecutivos e identifica todas as estações utilizadas. Depois escreve as coordenadas das estações utilizadas e os trechos das linhas nos arquivos correspondentes.

**Importante:** `--gerar` não desenha nem exporta um SVG. Ele gera os arquivos `.txt` de entrada usados pela interface e pelos experimentos. O desenho SVG é criado em tempo de execução pela função `gerar_svg`.

---

## 6. Leitura dos arquivos e o caractere U+FEFF

As funções `ler_estacoes` e `ler_linhas` transformam o conteúdo dos `.txt` em estruturas Python.

No começo da leitura aparece:

```python
texto.removeprefix('﻿').splitlines()
```

O caractere que aparece entre as aspas é **U+FEFF**, conhecido como BOM (*Byte Order Mark*). Ele pode aparecer invisivelmente no início de um arquivo de texto, especialmente quando o arquivo foi salvo por alguns editores com a opção UTF-8 com BOM.

O problema é que, sem remover esse caractere, a primeira palavra do arquivo pode ser interpretada como algo parecido com `﻿La_Défense`, em vez de `La_Défense`. Para o programa, os nomes são diferentes. Isso pode fazer com que uma estação pareça não existir quando a linha do metrô tenta utilizá-la.

A chamada:

```python
texto.removeprefix('﻿')
```

remove somente esse caractere se ele estiver no início do texto. Depois:

```python
.splitlines()
```

separa o conteúdo em linhas. A limpeza é feita nas duas funções de leitura, tanto para o arquivo de estações quanto para o de linhas.

A função `ler_estacoes` também usa:

```python
partes = linha.rsplit(None, 2)
```

O `rsplit` separa a linha a partir da direita, em no máximo três partes. Assim, as duas últimas partes são as coordenadas `x` e `y`, e a primeira é o nome. O formato exige que nomes com espaços sejam escritos com `_`.

Já `ler_linhas` lê primeiro o cabeçalho, obtém a quantidade de trechos e, em seguida, lê exatamente essa quantidade de pares. Se o arquivo terminar antes, ou se um trecho não tiver dois nomes, é gerado um erro.

---

## 7. Problema A — maior ciclo simples

### 7.1. O que o algoritmo precisa encontrar

Dada uma estação inicial, o objetivo é encontrar um ciclo simples com o maior número possível de estações. Um ciclo simples:

- começa na estação inicial;
- percorre ligações que realmente existem;
- não visita a mesma estação duas vezes durante o percurso;
- volta à estação inicial;
- possui pelo menos três estações distintas.

Por exemplo, `A → B → C → A` é um ciclo com três estações. O último `A` apenas fecha o percurso e não deve ser contado como uma nova estação.

O estado da busca contém:
- `visitados`: indica quais estações já estão no caminho;
- `caminho`: sequência percorrida até o momento;
- `melhor`: maior ciclo encontrado até aquele momento;
- `controlador`: contabiliza passos e controla o tempo limite.

### 7.2. Por que é necessário copiar `caminho` com `[:]`

Quando um ciclo melhor é encontrado, o código faz:

```python
melhor = caminho[:]
```

Isso é importante porque `caminho` é uma lista que será modificada durante o retorno da recursão. O algoritmo usa backtracking: adiciona uma estação, explora o ramo e depois remove essa estação.

Se fosse feito apenas:

```python
melhor = caminho
```

as duas variáveis apontariam para a mesma lista. Quando o backtracking executasse `caminho.pop()`, a suposta melhor solução também seria alterada. A cópia `[:]` cria uma nova lista com os elementos daquele instante, preservando a solução encontrada.

### 7.3. Força bruta

A força bruta explora todos os caminhos simples possíveis que partem da estação inicial. Em cada chamada recursiva:

1. verifica se a estação atual está ligada à inicial e se o caminho tem pelo menos três estações;
2. se o caminho for maior que o melhor já encontrado, salva uma cópia;
3. percorre cada vizinha ainda não visitada;
4. marca a vizinha, adiciona ao caminho e chama a função recursivamente;
5. ao retornar, remove a estação e desmarca sua visita.

O trecho central é:

```python
for v in adj[atual]:
    if not visitados[v]:
        visitados[v] = True
        caminho.append(v)
        melhor = forca_bruta_ciclo(
            adj, inicio, v, visitados, caminho, melhor, controlador
        )
        caminho.pop()
        visitados[v] = False
```

A força bruta não descarta um ramo por estimar que ele não poderá superar a melhor solução. Ela continua explorando as possibilidades válidas até terminar ou atingir o limite de tempo. Por isso, pode crescer rapidamente em grafos maiores.

### 7.4. Branch-and-bound

O branch-and-bound também percorre caminhos possíveis, mas tenta evitar explorar ramos que não podem produzir uma solução melhor.

A função `contar_alcancaveis` faz uma busca em profundidade usando uma pilha. Ela conta as estações ainda livres que podem ser alcançadas a partir da estação atual, sem atravessar estações que já estão no caminho. Também verifica se existe alguma estação alcançável que tenha ligação com a estação inicial. Essa segunda informação indica se ainda existe possibilidade de fechar um ciclo.

O código da poda é:

```python
alcancaveis, fechar_ciclo = contar_alcancaveis(
    adj, inicio, atual, visitados
)

if fechar_ciclo and len(caminho) + alcancaveis > len(melhor):
    # continua explorando os vizinhos
```

A ideia é comparar um limite otimista com a melhor solução atual:

- `len(caminho)`: estações já incluídas;
- `alcancaveis`: estações livres que ainda poderiam ser alcançadas;
- `len(melhor)`: tamanho da melhor solução conhecida.

Se nem considerando todas as estações alcançáveis o ramo conseguir superar a melhor solução, não há motivo para continuar nele. O ramo também só é explorado quando existe possibilidade de fechar o ciclo na estação inicial.

A condição usa `>` porque o objetivo é encontrar um ciclo **maior** que o atual. Um ramo que, no máximo, empataria com a melhor solução não consegue melhorá-la.

O backtracking é o mesmo princípio da força bruta: a estação é adicionada antes da chamada recursiva e removida depois. A diferença está na decisão de continuar ou não a exploração.

### 7.5. Heurística aproximada gulosa

A heurística do problema A não tenta garantir o maior ciclo. Ela escolhe um próximo passo por uma regra local.

Para cada vizinha ainda não visitada, verifica se ela ainda permite alcançar uma região que possa fechar o ciclo. Entre as opções consideradas, calcula quantos vizinhos livres a candidata possui e prefere aquela com menor quantidade de saídas livres. Essa escolha lembra a regra de escolher primeiro uma opção mais restrita.

A busca segue recursivamente apenas a candidata escolhida:

```python
if escolhido is None or livres < menor:
    escolhido = v
    menor = livres
```

Depois de escolher, adiciona a estação, continua a busca e desfaz a alteração ao retornar.

Ela é gulosa porque toma uma decisão local — escolher agora a candidata com menor número de vizinhos livres — sem comparar todas as sequências futuras e sem voltar para experimentar outra candidata. Por isso, é mais rápida, mas pode deixar passar um ciclo maior que existiria por outro caminho.

A função `contar_alcancaveis` é usada aqui para evitar escolher uma estação que não tenha perspectiva de alcançar uma forma de fechar o ciclo. Isso é um filtro de viabilidade, não uma prova de que a escolha gulosa produzirá o ótimo.

### 7.6. Limite de tempo no problema A

As três funções do problema A consultam `time.perf_counter()` por meio do dicionário `controlador`. Quando o prazo termina, `completo` passa a `False`. A melhor solução encontrada até aquele momento pode ser devolvida, mas o resultado precisa ser apresentado como **melhor encontrado**, e não como ótimo comprovado.

---

## 8. Problema B — instalação de guichês

### 8.1. Modelo de conjunto dominante

O problema B é modelado como o problema do **conjunto dominante mínimo**.

Uma estação está coberta quando:
- possui um guichê nela mesma; ou
- possui pelo menos um vizinho com guichê.

A função `calcular_vizinhanca_fechada` representa a cobertura de cada possível guichê:

```python
return {
    estacao: {estacao} | adj[estacao]
    for estacao in adj
}
```

A vizinhança fechada de uma estação contém a própria estação e todas as suas vizinhas diretas. O objetivo é escolher o menor conjunto de estações cuja união dessas vizinhanças cubra o grafo inteiro.

### 8.2. Força bruta

A força bruta testa combinações de estações por tamanho crescente:

```python
for tamanho_combinacao in range(1, quantidade_estacoes + 1):
    for conjunto_candidato in itertools.combinations(
        todas_estacoes, tamanho_combinacao
    ):
        if verifica_dominancia(adj, conjunto_candidato):
            return ...
```

Primeiro testa todos os conjuntos com um guichê, depois todos com dois, depois com três, e assim por diante.

`itertools.combinations` gera combinações sem repetir elementos e sem considerar ordens diferentes como soluções distintas. Por exemplo, `{A, B}` e `{B, A}` não são testados separadamente.

Quando a primeira combinação cobre todas as estações, ela é mínima: todos os tamanhos menores já foram testados e falharam. Essa é a razão da parada antecipada.

O número de combinações de tamanho `k` entre `n` estações é:

\[
\binom{n}{k} = \frac{n!}{k!(n-k)!}
\]

Somando os tamanhos, o espaço de busca pode crescer exponencialmente. Por isso, o código verifica o tempo limite durante a enumeração.

### 8.3. Branch-and-bound

O branch-and-bound constrói uma árvore de decisões. Para cada estação na ordem escolhida, decide:
- incluir a estação no conjunto de guichês;
- não incluir a estação.

A ordem é por grau decrescente:

```python
vertices_ordenados = sorted(
    todas_estacoes,
    key=lambda estacao: (-len(adj[estacao]), estacao)
)
```

Assim, estações com mais vizinhos são consideradas primeiro. Essa ordem tende a encontrar coberturas úteis mais cedo, embora não altere a definição do problema.

A solução inicial é conservadora: colocar guichê em todas as estações. Isso garante uma solução válida e fornece um limite superior inicial para o tamanho da melhor solução.

O algoritmo mantém:
- `cobertura`: quantos guichês escolhidos cobrem cada estação;
- `quantidade_nao_cobertas`: quantas estações ainda não estão cobertas;
- `conjunto_atual`: guichês escolhidos no ramo;
- `melhor_solucao`: menor conjunto completo encontrado.

A cobertura é atualizada incrementalmente quando um guichê entra ou sai do conjunto durante o backtracking. Isso evita recalcular toda a cobertura do zero em cada nó da árvore.

#### Poda 1 — cota superior

```python
if len(conjunto_atual) >= melhor_tamanho:
    return
```

Se o conjunto parcial já possui tantos guichês quanto a melhor solução completa, esse ramo não poderá produzir uma solução estritamente menor, porque só seria possível manter ou aumentar a quantidade de guichês. Portanto, ele é encerrado.

#### Poda 2 — inviabilidade futura

O código calcula a última posição da ordem em que ainda existe uma estação capaz de cobrir cada estação do grafo. Se uma estação continua descoberta, mas todas as candidatas que poderiam cobri-la já ficaram para trás na ordem, não há como corrigir o ramo.

A verificação é:

```python
return any(
    cobertura[estacao] == 0
    and ultima_posicao_que_cobre[estacao] < indice_atual
    for estacao in todas_estacoes
)
```

Se isso acontecer, o ramo é inviável e é encerrado.

#### Poda 3 — cota inferior

Um guichê pode cobrir, no máximo, `grau_maximo + 1` estações: seus vizinhos e a própria estação. Assim, o algoritmo calcula um limite inferior para a quantidade adicional de guichês necessária:

```python
cota_inferior_adicional = math.ceil(
    quantidade_nao_cobertas / (grau_maximo + 1)
)
```

Em seguida, soma esse mínimo teórico ao número de guichês já escolhidos:

```python
if len(conjunto_atual) + cota_inferior_adicional >= melhor_tamanho:
    return
```

Se até essa estimativa otimista não for possível ficar abaixo da melhor solução, o ramo é podado.

A cota é otimista: ela supõe que cada novo guichê consiga cobrir o máximo possível de estações ainda descobertas. Na prática, pode cobrir menos, mas nunca mais que `grau_maximo + 1`.

### 8.4. Aproximada gulosa

A aproximação do problema B também é gulosa. Enquanto existirem estações descobertas, o algoritmo avalia cada estação como possível local de um novo guichê e conta quantas estações ainda não cobertas seriam cobertas por ela.

O critério é escolher a estação que cobre a maior quantidade de estações novas:

```python
novos_cobertos = len(
    vizinhanca_fechada[estacao_candidata] & estacoes_nao_cobertas
)
```

A interseção `&` mantém apenas as estações que estão na vizinhança fechada da candidata e ainda não foram cobertas.

Depois da escolha:

```python
conjunto_guiches.append(melhor_vertice)
estacoes_nao_cobertas -= vizinhanca_fechada[melhor_vertice]
```

O guichê é adicionado e todas as estações cobertas por ele são removidas do conjunto de pendências.

É gulosa porque escolhe, a cada etapa, o guichê que oferece o maior ganho imediato. Não testa todas as combinações nem desfaz escolhas anteriores. O método termina com uma cobertura válida, mas não garante que a quantidade de guichês seja mínima.

Em caso de empate, como as estações são percorridas em ordem alfabética (`sorted`), permanece a primeira candidata que alcançou a maior cobertura.

---

## 9. Problema C — períodos de manutenção (coloração de vértices)

### 9.1. Como a coloração representa os períodos

Cada estação recebe uma cor, que representa um período de manutenção. Duas estações diretamente conectadas não podem receber a mesma cor, pois isso indicaria que duas estações vizinhas teriam manutenção no mesmo período.

O objetivo é utilizar o menor número de cores possível. No código, as cores são representadas por números inteiros começando em zero. Na interface, a apresentação soma 1 para mostrar `Período 1`, `Período 2` etc.

### 9.2. Ordenação por grau

Antes de colorir, o programa ordena as estações por grau decrescente:

```python
pares.append((-grau, estacao))
pares.sort()
```

O sinal negativo faz com que graus maiores apareçam primeiro em uma ordenação crescente. Em caso de empate, o nome da estação é usado como critério de desempate.

`prepararColoracao` transforma os nomes das estações em índices inteiros e converte também as listas de vizinhos para esses índices. Isso facilita a manipulação das cores durante a busca. Ao final, `traduzirParaNomes` transforma os índices de volta nos nomes originais.

### 9.3. Força bruta

A força bruta tenta colorir o grafo com `k` cores, começando em `k = 1` e aumentando até `n`, o número de estações.

Para cada `k`, a função recursiva `gerar` atribui a cada estação todas as cores possíveis, uma por vez. Só quando todas as estações receberam uma cor (`i == n`) a função `coloracaoValida` verifica se existe alguma aresta cujas pontas tenham a mesma cor.

O trecho central é:

```python
for c in range(k):
    passos = passos + 1
    cor[i] = c
    if gerar(i + 1, k):
        return True
```

A primeira quantidade `k` que produz uma coloração válida é o número cromático mínimo, porque todos os valores menores de `k` já foram testados e não produziram solução.

Essa implementação é uma força bruta bastante direta: ela pode gerar até \(k^n\) atribuições para um valor de `k`, e a validação completa acontece apenas na folha da recursão. Por isso, o crescimento pode ser muito alto.

### 9.4. Aproximada gulosa — Welsh e Powell

A aproximação usa a heurística de Welsh e Powell: percorre as estações em ordem de grau decrescente e atribui a cada uma a menor cor que não aparece entre suas vizinhas já coloridas.

```python
for v in ordenarPorGrau(adj):
    proibidas = set()
    for u in adj[v]:
        if u in cores:
            proibidas.add(cores[u])
    c = 0
    while c in proibidas:
        c = c + 1
    cores[v] = c
```

Exemplo: se uma estação possui vizinhas já coloridas com as cores `0` e `1`, essas cores ficam proibidas. A estação recebe a cor `2`, que é a menor disponível.

É gulosa porque decide a cor da estação atual com base no que já foi colorido. Ela não volta para mudar a cor de uma estação anterior. A coloração produzida é válida, mas não necessariamente usa o menor número possível de períodos.

O código informa no resultado que a quantidade encontrada pela heurística não garante o mínimo.

### 9.5. Branch-and-bound

O branch-and-bound usa a mesma ideia de atribuir cores estação por estação, mas evita combinações que não podem melhorar a melhor solução conhecida.

Primeiro, executa a heurística gulosa. O número de cores que ela usa funciona como **limite superior**: já sabemos que é possível colorir o grafo com essa quantidade.

Depois, calcula um **limite inferior** com `lowerBoundColoracao`:
- grafo vazio: zero;
- grafo sem arestas: uma cor;
- grafo bipartido com arestas: pelo menos duas cores;
- grafo não bipartido: pelo menos três cores.

A função verifica a bipartição por busca em largura, alternando os lados 0 e 1. Se encontrar uma aresta ligando dois vértices do mesmo lado, o grafo não é bipartido e exige pelo menos três cores.

Durante a busca, são aplicadas estas podas:

**Poda por limite inferior atingido**

```python
if melhor_k == piso:
    return
```

Se a melhor solução já atingiu o limite inferior, não existe possibilidade de encontrar uma solução com menos cores. A busca pode terminar.

**Poda por restrição**

As cores usadas pelas vizinhas já coloridas são reunidas em `proibidas`. Uma cor proibida não pode ser atribuída à estação atual, porque criaria uma aresta com as duas pontas da mesma cor.

**Poda por limite superior**

```python
if nova >= melhor_k:
    continue
```

Se a atribuição atual já exige uma quantidade de cores igual ou maior que a melhor solução, ela não pode melhorá-la. O ramo é descartado.

**Poda por simetria**

```python
for c in range(usadas + 1):
```

O algoritmo só considera cores que já apareceram ou a próxima cor nova. Não precisa testar, por exemplo, usar a cor `5` pela primeira vez enquanto as cores `0` a `4` ainda não foram usadas. Os números das cores são apenas rótulos: trocar todos os rótulos de uma solução não cria uma solução estruturalmente diferente.

Essa poda reduz repetições equivalentes na árvore de busca.

Quando uma coloração completa usa menos cores que a melhor solução atual, o algoritmo guarda uma cópia da lista de cores. Ao final, traduz a solução para os nomes das estações.

---

## 10. Por que as soluções aproximadas são chamadas de gulosas

Uma heurística gulosa escolhe a opção que parece melhor naquele momento, de acordo com um critério local, e segue em frente. Ela não precisa enumerar todas as possibilidades.

No projeto, os critérios são diferentes para cada problema:

| Problema | Decisão local da heurística |
|---|---|
| A — Ciclo | Escolher uma próxima estação elegível com menor quantidade de vizinhos livres, mantendo a possibilidade de fechar o ciclo. |
| B — Guichês | Escolher a estação cujo guichê cobre o maior número de estações ainda descobertas. |
| C — Coloração | Atribuir a menor cor que não é usada por uma vizinha já colorida. |

A vantagem é a rapidez. A desvantagem é que uma decisão local pode prejudicar escolhas futuras. Por isso, uma heurística gulosa geralmente encontra uma solução válida rapidamente, mas não prova que ela é ótima.

Já a força bruta procura entre todas as possibilidades relevantes. O branch-and-bound também busca uma solução ótima, mas tenta provar que certos ramos não podem melhorar a melhor solução conhecida e os elimina antes de explorá-los por completo.

---

## 11. Interface gráfica com NiceGUI

A interface é construída com componentes do NiceGUI e organizada em três áreas principais.

### 11.1. Cabeçalho

O cabeçalho apresenta o ícone de trem, o nome do trabalho e os integrantes:

```python
with ui.header():
    ui.icon('train', size='40px')
    ui.label('Trabalho Prático - PAA')
```

As cores são definidas no começo do arquivo. Há uma paleta para a interface e outra para as linhas do metrô, baseada nas cores configuradas no dicionário `CORES_LINHAS`.

### 11.2. Cartão de controles

Na parte superior, o usuário pode:
- escolher o problema A, B ou C;
- selecionar o método;
- definir o limite de tempo;
- carregar o arquivo de estações;
- carregar o arquivo de linhas;
- escolher um conjunto de teste pronto;
- executar o algoritmo.

A seleção da estação inicial aparece somente quando o problema A está selecionado. Isso é controlado por:

```python
inicio_sel.bind_visibility_from(
    problema, 'value', backward=lambda v: v == 'A'
)
```

Os arquivos de estações e linhas são enviados separadamente. O programa precisa dos dois para reconstruir o grafo.

### 11.3. Mapa e resultado

O mapa fica em um cartão próprio. Ele possui controles de zoom e tela cheia. Abaixo dele aparece a legenda das linhas carregadas.

O cartão de resultado mostra o título, a solução, o tempo de execução e a quantidade de passos ou atribuições, conforme o problema. A função `mostrar_resultado` atualiza tanto a interface quanto a variável `ultimo_relatorio`, utilizada pelo botão de exportação do relatório em texto.

### 11.4. Execução sem travar a interface

A execução do algoritmo é chamada por:

```python
r = await run.io_bound(algoritmo, adj, ...)
```

O `run.io_bound` encaminha o trabalho para uma thread de execução, evitando que o processamento pesado bloqueie diretamente a atualização da interface. Enquanto o algoritmo roda, o botão é desabilitado e o indicador de carregamento fica visível. O bloco `finally` garante que o spinner seja escondido e o botão reativado ao final, inclusive se ocorrer uma exceção.

### 11.5. Validação e mensagens

Antes de executar, a interface verifica se o grafo foi carregado e se o problema A possui uma estação inicial. Os leitores de arquivos também verificam o formato e notificam o usuário quando encontram dados inválidos.

Se uma cor de linha não estiver no dicionário conhecido, o programa avisa e desenha essa linha em cinza, usando a cor padrão definida por `cor_hex`.

---

## 12. Como o SVG desenha o mapa

### 12.1. SVG gerado pelo Python

A função `gerar_svg(destaque)` constrói uma string contendo o código SVG. Ela percorre as arestas e os vértices do grafo e monta os elementos gráficos.

O início define a área de visualização:

```python
s = [
    f'<svg xmlns="http://www.w3.org/2000/svg" '
    f'viewBox="{minx} {miny} {largura} {altura}" '
    f'preserveAspectRatio="xMidYMid meet" '
    f'style="width:100%;height:100%">'
]
```

O `viewBox` determina qual região das coordenadas será exibida. A função calcula os limites mínimos e máximos de `x` e `y`, adiciona margens e considera o fator `zoom_mapa`.

### 12.2. Desenho das arestas

Para cada aresta, o programa consulta as coordenadas das duas estações. Quando duas linhas usam o mesmo trecho, as linhas coloridas são deslocadas um pouco para os lados. O deslocamento é calculado com um vetor perpendicular à ligação:

```python
dx, dy = x2 - x1, y2 - y1
comp = math.hypot(dx, dy) or 1
nx, ny = -dy / comp, dx / comp
```

A variável `off` determina quanto cada representação da aresta será deslocada. Isso permite enxergar mais de uma cor no mesmo trecho, em vez de desenhar uma linha exatamente sobre a outra.

Cada faixa colorida é desenhada primeiro com uma linha branca mais grossa e depois com a cor da linha do metrô. A borda branca ajuda a separar visualmente as ligações e o fundo.

### 12.3. Desenho dos vértices e rótulos

Cada estação é desenhada como um círculo SVG (`<circle>`), posicionado nas coordenadas cadastradas. O nome é desenhado com `<text>`.

O texto recebe um contorno branco por meio de `paint-order` e `stroke`, para continuar legível mesmo quando passa por cima de uma linha colorida.

A função `escape(nome_bonito(nome))` protege caracteres especiais no conteúdo textual inserido no SVG. `nome_bonito` troca `_` por espaço para apresentar nomes mais agradáveis.

### 12.4. Destaques dos resultados

A mesma função consegue desenhar o mapa normal ou destacar uma solução:

- **Problema A:** o ciclo encontrado recebe destaque amarelo, e a estação inicial recebe azul.
- **Problema B:** estações escolhidas para guichês recebem destaque verde.
- **Problema C:** as estações recebem as cores associadas aos períodos de manutenção.

Quando há um ciclo, arestas e vértices que não fazem parte dele ficam visualmente menos destacados. Assim, o usuário consegue identificar o percurso escolhido sem perder completamente o contexto do mapa.

### 12.5. Inserção do SVG na interface

A função `redesenhar` chama `gerar_svg` e coloca a string resultante no componente HTML:

```python
svg = gerar_svg(estado['destaque'])
mapa.content = svg
```

O SVG é, portanto, gerado pelo Python e inserido na página pelo NiceGUI. Não é uma imagem estática pronta: ele é reconstruído quando o grafo, o zoom ou os destaques mudam.

---

## 13. JavaScript usado para interação com o mapa

O JavaScript não calcula os algoritmos nem constrói o grafo. Ele complementa o SVG gerado pelo Python, oferecendo interações no navegador.

### 13.1. Arrastar o mapa (*pan*)

Dentro de `redesenhar`, o programa chama `ui.run_javascript` para registrar eventos de ponteiro no contêiner do mapa.

- `pointerdown`: começa o arrasto quando o botão principal do mouse é pressionado sobre o SVG;
- `pointermove`: calcula o deslocamento e aplica `transform: translate(...)`;
- `pointerup`, `pointercancel` e `lostpointercapture`: encerram o arrasto.

O deslocamento é calculado pela diferença entre a posição atual do ponteiro e a posição em que o arrasto começou:

```javascript
deslocamentoX = event.clientX - inicioX;
deslocamentoY = event.clientY - inicioY;

svgAtual.style.transform =
    `translate(${deslocamentoX}px, ${deslocamentoY}px)`;
```

O atributo `dataset.panEnabled` impede que os mesmos listeners sejam registrados repetidamente quando o mapa é redesenhado.

### 13.2. Zoom

Os botões de mais e menos chamam `alterar_zoom(delta)`, em Python. A função altera `zoom_mapa`, mantendo o valor entre `0.5` e `3.0`, e solicita um novo desenho:

```python
zoom_mapa = max(0.5, min(3.0, zoom_mapa + delta))
redesenhar(estado.get('destaque'))
```

Portanto, o zoom é feito recalculando o `viewBox` do SVG, enquanto o arrasto é feito no navegador por JavaScript.

### 13.3. Tela cheia

O botão de tela cheia chama `alternar_tela_cheia()`, que executa JavaScript usando a Fullscreen API do navegador:

```javascript
if (!document.fullscreenElement) {
    el.requestFullscreen()
} else {
    document.exitFullscreen();
}
```

O evento `fullscreenchange` ajusta altura, largura e bordas do contêiner quando o usuário entra ou sai da tela cheia. O mesmo botão continua disponível para retornar ao tamanho normal.

---

## 14. Exportação dos resultados

Há dois tipos de exportação no programa.

### 14.1. Relatório da execução pela interface

O botão **Salvar resultado (.txt)** chama `salvar_relatorio_web()`:

```python
ui.download.content(
    ultimo_relatorio,
    'resultado_simulacao.txt',
    'text/plain; charset=utf-8'
)
```

O conteúdo exportado é o texto montado pela função `mostrar_resultado`. Ele contém o título e as linhas do resultado que estão sendo exibidas na interface. É uma exportação do relatório da última execução feita pela interface, não de todos os experimentos em lote.

### 14.2. CSV do modo `--rodar`

O modo de experimentos cria a pasta `result/` e um arquivo com nome que inclui os problemas, o limite e a data/hora:

```python
destino = pasta / (
    f'rodar_{problemas}_{int(timeout)}s_'
    f'{datetime.now():%Y%m%d_%H%M%S}.csv'
)
```

O arquivo é escrito com `csv.DictWriter`. A codificação `utf-8-sig` facilita a abertura do CSV em programas de planilha que esperam BOM para reconhecer UTF-8.

As colunas registram:
- problema e conjunto;
- quantidade de linhas, estações e arestas;
- método utilizado;
- limite de tempo;
- tempo de referência da aproximação;
- status da execução;
- rodada/faixa de tempo;
- duração;
- razão entre o tempo da execução e o tempo de referência;
- valor da solução;
- validade;
- passos;
- estação inicial, quando aplicável;
- descrição da solução.

A função `conferir_solucao` valida novamente o resultado antes de gravá-lo:
- no problema A, verifica fechamento do ciclo, ausência de repetição e existência das arestas;
- no problema B, verifica se toda estação possui guichê nela ou em uma vizinha;
- no problema C, verifica se todas as estações receberam cor e se extremidades de cada aresta têm cores diferentes.

Isso é importante porque o CSV não registra apenas o que o algoritmo retornou: também registra se a solução passou pela verificação independente.

### 14.3. Por que cada execução exata roda em um processo separado

O código usa `subprocess.run` para chamar novamente o próprio `main.py`, com o argumento interno `--rodar-exec`. Assim, cada execução exata acontece em um processo filho.

Há também um `threading.Timer` de segurança. Se o algoritmo ultrapassar o prazo por algum motivo, o processo filho imprime uma marca especial com o status de limite e encerra. O processo principal procura essa marca na saída e recupera o JSON do resultado.

Essa separação evita que uma execução muito demorada impeça o programa principal de continuar o experimento. O CSV é atualizado e recebe `flush()` após cada registro, preservando os resultados que já terminaram caso o lote seja interrompido.

---

## 15. Como usar os modos de execução

### 15.1. Instalar a dependência

```bash
pip install nicegui
```

### 15.2. Gerar os conjuntos de teste

Na pasta em que está `main.py`:

```bash
python main.py --gerar
```

Isso cria os arquivos `.txt` dentro de `data/`.

### 15.3. Abrir a interface

```bash
python main.py
```

O servidor NiceGUI é iniciado em `http://127.0.0.1:8080` e o navegador é aberto pelo próprio programa. Na interface, carregue os dois arquivos de entrada ou selecione um conjunto pronto.

### 15.4. Rodar os experimentos em lote

Para executar os três problemas, com limite de 3600 segundos por execução exata:

```bash
python main.py --rodar a b c 3600
```

Também é possível informar as letras juntas:

```bash
python main.py --rodar abc 3600
```

Para executar apenas A e C:

```bash
python main.py --rodar a c 3600
```

O número deve ser maior que zero. Se nenhuma letra for informada, o código considera `ABC`. O modo procura os conjuntos existentes em `data/`, calcula a aproximação de referência e depois executa branch-and-bound e força bruta para cada combinação de problema e conjunto.

Os CSVs são salvos em `result/`.

---

## 16. Como interpretar os resultados

- **Tempo:** duração medida com `time.perf_counter()`, em segundos.
- **Passos:** contador interno de chamadas, combinações ou atribuições, conforme o algoritmo.
- **Valor:** quantidade de estações do ciclo, guichês escolhidos ou períodos de manutenção.
- **Válido:** resultado da verificação independente feita por `conferir_solucao`.
- **Status `ok`:** a execução terminou conforme o controle do algoritmo.
- **Status `limite`:** a execução foi interrompida pelo limite de tempo ou pelo mecanismo de segurança.

Uma execução interrompida não deve ser interpretada como prova de que não existe solução. Ela apenas indica que o algoritmo não terminou a busca dentro do tempo disponível. No problema A, pode existir uma melhor solução parcial guardada; nos demais, o retorno depende de a implementação já ter uma solução registrada.

No problema C, a força bruta e o branch-and-bound retornam uma solução ótima quando terminam, pois percorrem a busca com suas regras de poda. A heurística gulosa retorna uma solução válida, mas não garante o mínimo.

No problema B, a força bruta e o branch-and-bound buscam o conjunto dominante mínimo. A aproximação gulosa busca uma cobertura válida rapidamente, sem garantia de minimalidade.

---

## 17. Resumo das três estratégias

| Estratégia | Como funciona | Vantagem | Limitação |
|---|---|---|---|
| Força bruta | Enumera as possibilidades e testa as soluções. | É direta e permite provar o ótimo quando termina. | Pode explorar uma quantidade enorme de possibilidades. |
| Branch-and-bound | Explora uma árvore de busca e elimina ramos que não podem melhorar a melhor solução. | Pode reduzir bastante a busca e ainda provar o ótimo quando termina. | O custo ainda pode ser alto; a qualidade das podas influencia o desempenho. |
| Aproximada gulosa | Escolhe a melhor opção segundo um critério local e segue sem voltar atrás. | Geralmente é rápida e útil como referência. | Não garante a solução ótima. |

A comparação entre os métodos é justamente uma parte importante do trabalho: observar como o tamanho do grafo — quantidade de estações, ligações e linhas — afeta o tempo, o número de passos e a capacidade de cada método de concluir a busca.

---

## 18. Observações importantes sobre o comportamento do código

1. **O SVG pertence à interface.** O código cria o SVG dinamicamente para mostrar o grafo e os destaques. O comando `--gerar` cria arquivos de entrada `.txt`; o comando `--rodar` cria um CSV de experimentos. Nenhum desses dois comandos exporta o SVG.
2. **A quantidade de execuções não é a quantidade de estações.** O total de execuções em lote é calculado pelo número de problemas selecionados, conjuntos encontrados e métodos exatos. O tamanho do grafo influencia o tempo de cada execução.
3. **A aproximação é uma referência separada.** Ela é rodada para cada problema e conjunto antes dos métodos exatos. Seu tempo médio por problema é usado como referência no CSV.
4. **A heurística do problema A é especialmente restritiva.** Ela escolhe uma única próxima estação por chamada recursiva; portanto, pode não encontrar um ciclo que outra sequência encontraria.
5. **Os limites de tempo não significam que o problema não tem solução.** Significam que a busca não terminou dentro do prazo.
6. **Os nomes das estações nos arquivos usam `_`.** A interface troca esse caractere por espaço apenas na apresentação.
7. **As coordenadas são para visualização.** Elas organizam o desenho do mapa e não participam do cálculo dos algoritmos de otimização.
