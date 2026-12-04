# Trabalho Prático — Projeto e Análise de Algoritmos

Projeto acadêmico desenvolvido em Python para a disciplina de **Projeto e Análise de Algoritmos (PAA)** da PUC Minas.

A aplicação utiliza uma representação da rede de metrô de Paris para trabalhar com três problemas de otimização envolvendo grafos:

- **Máximo de estações:** busca pelo maior ciclo simples em um grafo.
- **Instalação de guichês:** identificação do menor conjunto de estações capaz de atender toda a rede.
- **Períodos de manutenção:** distribuição de estações em períodos sem conflitos entre estações vizinhas.

## Tecnologias

- Python
- NiceGUI
- SVG
- CSV

## Funcionalidades

- Interface web para interação com os grafos.
- Implementação de diferentes algoritmos de resolução.
- Visualização gráfica das soluções.
- Execução de experimentos e comparação de desempenho.
- Exportação de resultados em CSV.

## Como executar

Clone o repositório, e dentro da pasta raiz faça os seguintes passos:

Instale a dependência:

```bash
pip install nicegui
```

Inicie a aplicação:

```bash
python main.py
```

Acesse pelo navegador:

```text
http://127.0.0.1:8080
```

Para gerar os conjuntos de teste:

```bash
python main.py --gerar
```

## Documentação

Para conhecer os detalhes da implementação, os algoritmos utilizados e os experimentos realizados, consulte o arquivo [`documentacao.md`](documentacao.md).

## Contexto acadêmico

Desenvolvido como trabalho prático da disciplina Projeto e Análise de Algoritmos — PUC Minas.