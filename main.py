# -----------------------------------
# 	GRUPO G06
# Eduardo Henrique Aniceto Teixeira 
# Izabel Oliveira da paz Chaves
# Sirius Victor Zevallos 
# Theo Diniz Viana1
# ------------------------------------

# RODE COM: python main.py
# GERE TESTES COM (.txt na pasta /data): python main.py --gerar 

# icons do nicegui https://nicegui.io/documentation/icon
# pip install nicegui

# -----------------------------
# IMPORTS E LIBS
# -----------------------------

from nicegui import ui, run
import csv
import itertools
import json
import math
import os
import sys
import subprocess
import threading
import time
from datetime import datetime
from html import escape
from pathlib import Path

PASTA = Path(__file__).resolve().parent
DADOS = PASTA / 'data'

# cores da interface
# https://www.ratp.fr/en/plan-metro
azul_principal = "#2887C6"
azul_escuro = "#072D72"
creme = '#F7F3EA'
branco = '#FFFFFF'
cinza_texto = '#374151'
cinza_claro = '#E5E7EB'
verde_resultado = '#2E7D32'

# cores das linhas do metro
CORES_LINHAS = {
    'amarela': '#FFCD00',
    'azul': '#003CA6',
    'verde_oliva': '#837902',
    'magenta': '#CF009E',
    'laranja': '#FF7E2E',
    'verde_clara': '#6ECA97',
    'rosa': '#FA9ABA',
    'lilas': '#E19BDF',
    'oliva': '#B6BD00',
    'ocre': '#C9910D',
    'marrom': '#704B1C',
    'verde': '#007852',
    'azul_claro': '#6EC4E8',
    'roxa': '#62259D',
    'vermelha': '#E2231A',
}

PALETA_PERIODOS = [
    '#E53935', '#1E88E5', '#43A047', '#FB8C00', '#8E24AA', '#00ACC1',
    '#F4511E', '#6D4C41', '#C0CA33', '#3949AB', '#D81B60', '#546E7A',
]

ultimo_relatorio = 'Nenhuma simulação executada ainda. \n'

estado = {
    'estacoes': {},     # nome -> (x, y)
    'linhas': [],       # [(id, cor, [(a, b), ...]), ...]
    'adj': {},          # nome -> set(vizinhos)
    'arestas': {},      # (a, b) ordenado -> [(id_linha, cor_hex), ...]
    'destaque': {},
}

# -----------------------------
# GERADOR
# -----------------------------

# matriculas: 866767 + 874201 + 835625 + 775258 = 3351851 -> N = 3351851 mod 5 = 1
# linhas canvas (N=1): 1, 2, 3, 4, 6, 9, 11, 12, 13, 14

COORD_GERADOR = {
    'La_Défense': (90, 390),
    'Charles_de_Gaulle-Étoile': (285, 390),
    'Franklin_D._Roosevelt': (430, 390),
    'Champs-Élysées_Clemenceau': (505, 390),
    'Concorde': (600, 390),
    'Châtelet': (805, 430),
    'Hôtel_de_Ville': (875, 430),
    'Gare_de_Lyon': (965, 555),
    'Nation': (1115, 500),
    'Château_de_Vincennes': (1270, 500),

    'Porte_Dauphine': (105, 260),
    'Villiers': (405, 205),
    'Place_de_Clichy': (500, 155),
    'Pigalle': (600, 145),
    'Barbès-Rochechouart': (690, 190),
    'Belleville': (965, 270),
    'Père_Lachaise': (1055, 365),

    'Pont_de_Levallois-Bécon': (90, 85),
    'Saint-Lazare': (555, 315),
    'Havre-Caumartin': (635, 325),
    'Réaumur-Sébastopol': (800, 340),
    'Arts_et_Métiers': (865, 315),
    'République': (930, 310),
    'Gallieni': (1280, 365),

    'Miromesnil': (500, 325),
    'Porte_de_Clignancourt': (675, 65),
    'Marcadet-Poissonniers': (710, 135),
    'Strasbourg-Saint-Denis': (850, 285),

    'Montparnasse-Bienvenüe': (535, 690),
    'Denfert-Rochereau': (625, 800),
    "Porte_d'Orléans": (570, 900),
    'Trocadéro': (325, 500),
    'Pasteur': (535, 600),
    'Bercy': (1020, 620),
    'Pont_de_Sèvres': (70, 820),
    'Mairie_de_Montreuil': (1280, 465),
    'Mairie_des_Lilas': (1190, 170),
    "Mairie_d'Issy": (360, 900),
    'Porte_de_la_Chapelle': (820, 55),
    'Madeleine': (640, 375),
    'Olympiades': (1080, 745),
    'Gabriel_Péri': (300, 45),
    'La_Fourche': (545, 115),
    'Saint-Denis-Université': (190, 10),
    'Châtillon-Montrouge': (465, 980),
}

# id da linha: (cor, [ramos])
LINHAS_GERADOR = {
    1: ('amarela', [['La_Défense', 'Charles_de_Gaulle-Étoile', 'Franklin_D._Roosevelt',
                     'Champs-Élysées_Clemenceau', 'Concorde', 'Châtelet', 'Hôtel_de_Ville',
                     'Gare_de_Lyon', 'Nation', 'Château_de_Vincennes']]),
    2: ('azul', [['Porte_Dauphine', 'Charles_de_Gaulle-Étoile', 'Villiers', 'Place_de_Clichy',
                  'Pigalle', 'Barbès-Rochechouart', 'Belleville', 'Père_Lachaise', 'Nation']]),
    3: ('verde_oliva', [['Pont_de_Levallois-Bécon', 'Villiers', 'Saint-Lazare', 'Havre-Caumartin',
                         'Réaumur-Sébastopol', 'Arts_et_Métiers', 'République', 'Père_Lachaise',
                         'Gallieni']]),
    4: ('magenta', [['Porte_de_Clignancourt', 'Marcadet-Poissonniers', 'Barbès-Rochechouart',
                     'Strasbourg-Saint-Denis', 'Réaumur-Sébastopol', 'Châtelet',
                     'Montparnasse-Bienvenüe', 'Denfert-Rochereau', "Porte_d'Orléans"]]),
    6: ('verde_clara', [['Charles_de_Gaulle-Étoile', 'Trocadéro', 'Pasteur',
                         'Montparnasse-Bienvenüe', 'Denfert-Rochereau', 'Bercy', 'Nation']]),
    9: ('oliva', [['Pont_de_Sèvres', 'Trocadéro', 'Franklin_D._Roosevelt', 'Miromesnil',
                   'Havre-Caumartin', 'Strasbourg-Saint-Denis', 'République', 'Nation',
                   'Mairie_de_Montreuil']]),
    11: ('marrom', [['Châtelet', 'Hôtel_de_Ville', 'Arts_et_Métiers', 'République', 'Belleville',
                     'Mairie_des_Lilas']]),
    12: ('verde', [["Mairie_d'Issy", 'Pasteur', 'Montparnasse-Bienvenüe', 'Concorde', 'Madeleine',
                    'Saint-Lazare', 'Pigalle', 'Marcadet-Poissonniers', 'Porte_de_la_Chapelle']]),
    13: ('azul_claro', [['Gabriel_Péri', 'La_Fourche', 'Place_de_Clichy', 'Saint-Lazare',
                         'Miromesnil', 'Champs-Élysées_Clemenceau', 'Montparnasse-Bienvenüe',
                         'Châtillon-Montrouge'],
                        ['Saint-Denis-Université', 'La_Fourche']]),
    14: ('roxa', [['Saint-Lazare', 'Madeleine', 'Châtelet', 'Gare_de_Lyon', 'Bercy',
                   'Olympiades']]),
}

# conjunto teste com a linha do canvas
CONJUNTOS_GERADOR = {
    '03linhas': [1, 2, 3],
    '04linhas': [1, 2, 3, 4],
    '06linhas': [1, 2, 3, 4, 6, 9],
    '08linhas': [1, 2, 3, 4, 6, 9, 11, 12],
    '10linhas': [1, 2, 3, 4, 6, 9, 11, 12, 13, 14],
}

def gerar_arquivos():
    DADOS.mkdir(exist_ok=True)
    for nome, ids in CONJUNTOS_GERADOR.items():
        usadas, secoes = set(), []
        for i in ids:
            cor, ramos = LINHAS_GERADOR[i]
            trechos = [(a, b) for ramo in ramos for a, b in zip(ramo, ramo[1:])]
            usadas.update(e for t in trechos for e in t)
            secoes.append(f'Linha{i} {cor} {len(trechos)}\n'
                          + ''.join(f'{a} {b}\n' for a, b in trechos))
        with open(DADOS / f'estacoes_{nome}.txt', 'w', encoding='utf-8') as f:
            for e in COORD_GERADOR:
                if e in usadas:
                    f.write(f'{e} {COORD_GERADOR[e][0]} {COORD_GERADOR[e][1]}\n')
        with open(DADOS / f'linhas_{nome}.txt', 'w', encoding='utf-8') as f:
            f.write(''.join(secoes))
        print(f'{nome}: {len(usadas)} estações, linhas {ids}')

# python main.py --gerar
if __name__ == '__main__':
    if '--gerar' in sys.argv:
        gerar_arquivos()
        sys.exit(0)
    if not all((DADOS / f'{p}_{n}.txt').exists()
               for n in CONJUNTOS_GERADOR for p in ('estacoes', 'linhas')):
        gerar_arquivos()

# -----------------------------
# LEITURA DE ARQUIVOS
# -----------------------------
def cor_hex(nome_cor: str) -> str:
    if nome_cor.startswith('#'):
        return nome_cor
    return CORES_LINHAS.get(nome_cor.lower(), '#888888')

def cores_desconhecidas(linhas: list) -> list:
    return sorted({cor for _, cor, _ in linhas
                   if not cor.startswith('#') and cor.lower() not in CORES_LINHAS}) # vira cinza

def nome_bonito(nome: str) -> str:
    return nome.replace('_', ' ')

def ler_estacoes(texto: str) -> dict:
    # cada linha recebe 'Nome x y' do .txt
    estacoes = {}
    for n, linha in enumerate(texto.removeprefix('﻿').splitlines(), 1):
        linha = linha.strip()
        if not linha:
            continue
        partes = linha.rsplit(None, 2)
        if len(partes) != 3:
            raise ValueError(f'Arquivo de estações, linha {n}: esperado "Nome x y".')
        nome, x, y = partes
        if len(nome.split()) != 1:
            raise ValueError(f'Arquivo de estações, linha {n}: o nome "{nome}" não pode ter espaços (use "_").')
        if nome in estacoes:
            raise ValueError(f'Arquivo de estações, linha {n}: estação "{nome}" duplicada.')
        try:
            coordenadas = (float(x), float(y))
        except ValueError:
            raise ValueError(f'Arquivo de estações, linha {n}: coordenadas inválidas.')
        if not all(math.isfinite(c) for c in coordenadas):
            raise ValueError(f'Arquivo de estações, linha {n}: coordenadas inválidas.')
        estacoes[nome] = coordenadas
    if not estacoes:
        raise ValueError('Arquivo de estações vazio.')
    return estacoes

def ler_linhas(texto: str) -> list:
    linhas_txt = [l.strip() for l in texto.removeprefix('﻿').splitlines() if l.strip()]
    i = 0
    resultado = []
    while i < len(linhas_txt):
        cab = linhas_txt[i].split()
        if len(cab) != 3 or not cab[2].isdigit():
            raise ValueError(f'Cabeçalho de linha inválido: "{linhas_txt[i]}".')
        ident, cor, qtd = cab[0], cab[1], int(cab[2])
        trechos = []
        for _ in range(qtd):
            i += 1
            if i >= len(linhas_txt):
                raise ValueError(f'{ident}: faltam trechos (esperado {qtd}).')
            p = linhas_txt[i].split()
            if len(p) != 2:
                raise ValueError(f'{ident}: trecho inválido "{linhas_txt[i]}".')
            trechos.append((p[0], p[1]))
        resultado.append((ident, cor, trechos))
        i += 1
    if not resultado:
        raise ValueError('Arquivo de linhas vazio.')
    return resultado

def montar_grafo(estacoes: dict, linhas: list):
    adj = {n: set() for n in estacoes}
    arestas = {}
    faltando = set()
    lacos = set()
    for ident, cor, trechos in linhas:
        hexcor = cor_hex(cor)
        for a, b in trechos:
            for nome in (a, b):
                if nome not in estacoes:
                    faltando.add(nome)
            if a == b:
                lacos.add(a)
            if a in estacoes and b in estacoes and a != b:
                adj[a].add(b)
                adj[b].add(a)
                chave = tuple(sorted((a, b)))
                lista = arestas.setdefault(chave, [])
                if (ident, hexcor) not in lista:
                    lista.append((ident, hexcor))
    if faltando:
        raise ValueError('Estações das linhas ausentes no arquivo de estações: '
                         + ', '.join(sorted(faltando)))
    if lacos:
        raise ValueError('Trechos ligando uma estação a ela mesma: '
                         + ', '.join(sorted(lacos)))
    return adj, arestas

# -----------------------------
# DESENHO GRAFO COM SVG
# -----------------------------
zoom_mapa = 1.0

def gerar_svg(destaque: dict = None) -> str:
    est = estado['estacoes']
    if not est:
        return ''
    destaque = destaque or {}
    ciclo = destaque.get('ciclo') or []
    guiches = destaque.get('guiches') or set()
    cores_periodo = destaque.get('cores') or {}
    inicio = destaque.get('inicio')

    arestas_ciclo = set()
    for a, b in zip(ciclo[:-1], ciclo[1:]):
        arestas_ciclo.add(tuple(sorted((a, b))))
    nos_ciclo = set(ciclo)

    xs = [p[0] for p in est.values()]
    ys = [p[1] for p in est.values()]
    minx, maxx = min(xs) - 115, max(xs) + 250
    miny, maxy = min(ys) - 100, max(ys) + 100
    
    largura = (maxx - minx) / zoom_mapa
    altura = (maxy - miny) / zoom_mapa
    centro_x, centro_y = (minx + maxx) / 2, (miny + maxy) / 2
    minx, miny = centro_x - largura / 2, centro_y - altura / 2
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{minx} {miny} {largura} {altura}" '
         f'preserveAspectRatio="xMidYMid meet" style="width:100%;height:100%">']

    for (a, b), infos in estado['arestas'].items():
        x1, y1 = est[a]
        x2, y2 = est[b]
        dx, dy = x2 - x1, y2 - y1
        comp = math.hypot(dx, dy) or 1
        nx, ny = -dy / comp, dx / comp
        k = len(infos)
        no_ciclo = (a, b) in arestas_ciclo
        aresta_guiche = bool(guiches) and (a in guiches or b in guiches)
        destacar_arestas = bool(ciclo or guiches)
        ativa = no_ciclo if ciclo else aresta_guiche
        opac = 1 if (not destacar_arestas or ativa) else 0.72
        if no_ciclo:
            s.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#263238" '
                     f'stroke-width="17" stroke-linecap="round" opacity="0.28"/>')
        for idx, (_, cor) in enumerate(infos):
            off = (idx - (k - 1) / 2) * 9
            xa, ya = x1 + nx * off, y1 + ny * off
            xb, yb = x2 + nx * off, y2 + ny * off
            s.append(f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" '
                     f'stroke="#FFFFFF" stroke-width="13" stroke-linecap="round" opacity="{opac}"/>')
            cor_desenho = cor if (not destacar_arestas or ativa) else '#BFC3C8'
            s.append(f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" '
                     f'stroke="{cor_desenho}" stroke-width="8" stroke-linecap="round" opacity="{opac}"/>')

    # vertices + nomes
    for nome, (x, y) in est.items():
        fill, stroke, r = '#FFFFFF', '#222222', 11
        negrito = False
        if nome in cores_periodo:
            fill = PALETA_PERIODOS[cores_periodo[nome] % len(PALETA_PERIODOS)]
        if nome in guiches:
            fill, stroke, r, negrito = verde_resultado, '#0B3D0F', 15, True
        if nome in nos_ciclo:
            fill, negrito = '#FFEB3B', True
        if nome == inicio:
            fill, stroke, r = azul_principal, '#000', 15
        opac_no = 0.35 if (ciclo and nome not in nos_ciclo) else 1
        s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" '
                 f'stroke-width="3" opacity="{opac_no}"/>')
        peso = 'bold' if negrito else '500'

        s.append(f'<text x="{x + 15}" y="{y - 12}" font-size="17" font-weight="{peso}" '
                 f'font-family="Arial, sans-serif" fill="#202124" opacity="{opac_no}" '
                 f'style="paint-order:stroke;stroke:#fff;stroke-width:5px;stroke-linejoin:round">'
                 f'{escape(nome_bonito(nome))}</text>')
    s.append('</svg>')
    return ''.join(s)

# ------------------------------------------------------------------
# PROBLEMA A - Maximo de estacoes
# (a) maior ciclo simples que passa por inicio 
# ------------------------------------------------------------------

# --------------
# HEURISTICA
# -------------

def heuristica_ciclo(adj, inicio, atual, visitados, caminho, melhor, controlador):
    controlador['passos'] += 1
    if time.perf_counter() > controlador['fim']:
        controlador['completo'] = False
        resultado = melhor
    else:
        if ((inicio in adj[atual]) and (len(caminho) >= 3)):
            if (len(caminho) > len(melhor)):
                melhor = caminho[:]

        escolhido = None
        menor = 0
        for v in adj[atual]:
            if not visitados[v]:
                alcancaveis, fechar_ciclo = contar_alcancaveis(adj, inicio, v, visitados)
                if fechar_ciclo or (inicio in adj[v] and len(caminho) >= 2):
                    # o calculo de livres e a escolha ficam aqui dentro
                    livres = 0
                    # conta os livres
                    for a in adj[v]:
                        if not visitados[a]:
                            livres += 1

                    if livres == 0:
                        livres = len(adj) + 1
                    if escolhido is None or livres < menor:
                        escolhido = v
                        menor = livres
                        
        if escolhido is None:
            resultado = melhor
        else:
            visitados[escolhido] = True
            caminho.append(escolhido)
            melhor = heuristica_ciclo(adj, inicio, escolhido, visitados, caminho, melhor, controlador)
            caminho.pop()
            visitados[escolhido] = False
            resultado = melhor
    return resultado

def contar_alcancaveis(adj, inicio, atual, visitados):
    alcancaveis = 0
    visitados_busca = {v: False for v in adj}
    visitados_busca[atual] = True
    pilha = [atual]
    fechar_ciclo = False
    
    while pilha:
        ultimo = pilha.pop()
        for v in adj[ultimo]:               # repita para cada viziho v de ultimo
            if ((not visitados_busca[v]) and (not visitados[v])):
                visitados_busca[v] = True
                pilha.append(v)
                alcancaveis += 1
                if inicio in adj[v]:      # inicio eh vizinho de v
                    fechar_ciclo = True

    return alcancaveis, fechar_ciclo
    
# -----------------------------
# BRANCH AND BOUND
# -----------------------------
def branch_and_bound_ciclo(adj, inicio, atual, visitados, caminho, melhor, controlador):
    controlador['passos'] += 1
    if (time.perf_counter() > controlador['fim']):
        controlador['completo'] = False
    else:
        if ((inicio in adj[atual]) and (len(caminho) >= 3)):
            if (len(caminho) > len(melhor)):
                melhor = caminho[:]      # [:] cria uma copia

        # poda quando nao tem ninguem livre que fecha o ciclo ou nem somando supera o melhor
        alcancaveis, fechar_ciclo = contar_alcancaveis(adj, inicio, atual, visitados)        

        if ((fechar_ciclo) and (len(caminho) + alcancaveis > len(melhor))):
            for v in adj[atual]:           # eh o backtraking
                if not visitados[v]:
                    visitados[v] = True
                    caminho.append(v)                         # acrescenta na solucao
                    melhor = branch_and_bound_ciclo(adj, inicio, v, visitados, caminho, melhor, controlador)
                    caminho.pop()                # remove no backtraking
                    visitados[v] = False                   # remove visitados
                    if not controlador['completo']:
                        break

    return melhor

# -----------------------------
# FORCA BRUTA
# -----------------------------
def forca_bruta_ciclo(adj, inicio, atual, visitados, caminho, melhor, controlador):
    controlador['passos'] += 1
    if (time.perf_counter() > controlador['fim']):
            controlador['completo'] = False
    else:
        if ((inicio in adj[atual]) and (len(caminho) >= 3)):
            if (len(caminho) > len(melhor)):
                melhor = caminho[:]            # [:] cria uma copia

        for v in adj[atual]:   
            if (not visitados[v]):   
                visitados[v] = True
                caminho.append(v)
                melhor = forca_bruta_ciclo(adj, inicio, v, visitados, caminho, melhor, controlador)
                caminho.pop()
                visitados[v] = False
                if not controlador['completo']:
                    break

    return melhor

def preparacao_algoritmo(adj, inicio, limite, tipo):
    comeco_execucao = time.perf_counter()
    controlador = {'passos': 0, 'fim': comeco_execucao + limite, 'completo': True}
    visitados = {v: False for v in adj}
    visitados[inicio] = True
    caminho = [inicio]
    melhor = []

    # no parametro tem inicio duas vezes porque tenho que enviar
    # onde comeca e qual o atual inspecionado das funcoes
    if tipo == '1': 
        melhor = branch_and_bound_ciclo(adj, inicio, inicio, visitados, caminho, melhor, controlador)
    elif tipo == '2':
        melhor = forca_bruta_ciclo(adj, inicio, inicio, visitados, caminho, melhor, controlador)
    elif tipo == '3':
        melhor = heuristica_ciclo(adj, inicio, inicio, visitados, caminho, melhor, controlador)
    else: 
        raise ValueError(f'Método desconhecido para o problema A: {tipo}')
    
    if (len(melhor) >= 3):
        resultado = melhor + [inicio]     # fecha o ciclo com o no inicial
    else:
        resultado = []     # nao tem ciclo valido

    return {'ciclo': resultado, 'completo': controlador['completo'], 'tempo': time.perf_counter() - comeco_execucao, 'passos': controlador['passos']}    

def ciclo_branch_bound(adj, inicio, limite):
    return preparacao_algoritmo(adj, inicio, limite, '1')

def ciclo_forca_bruta(adj, inicio, limite):
    return preparacao_algoritmo(adj, inicio, limite, '2')

def ciclo_heuristica(adj, inicio, limite):
    return preparacao_algoritmo(adj, inicio, limite, '3')

# -----------------------------------------------------------------------------------------------
# PROBLEMA B - Instalacao de Guiches
# separa os vertices em dois conjuntos, que possuem ou nao guiches 
# -----------------------------------------------------------------------------------------------

def calcular_vizinhanca_fechada(adj: dict) -> dict:
    # usada pra branch and bound e heuristica, calcula estacoes cobertas por um guiche colocado em um vertice v
    return {estacao: {estacao} | adj[estacao] for estacao in adj}


def verifica_dominancia(adj: dict, conjunto_candidato) -> bool:
    # usada pra heuristica, calcula a propriedade do conjunto dominante = uniao das viz. fechadas dos cobre todos os vertices
    estacoes_cobertas = set()
    for estacao_com_guiche in conjunto_candidato:
        estacoes_cobertas.add(estacao_com_guiche)
        for vizinho in adj[estacao_com_guiche]:
            estacoes_cobertas.add(vizinho)
    return len(estacoes_cobertas) == len(adj)

# ---------------
# FORCA BRUTA 
# ---------------
# testa TODOS os tamanhos 
def forca_bruta_guiches(adj: dict, limite: float) -> dict:
    inicio_execucao = time.perf_counter()
    todas_estacoes = sorted(adj)
    quantidade_estacoes = len(todas_estacoes)
    combinacoes_testadas = 0
    tamanho_testado = 0

    for tamanho_combinacao in range(1, quantidade_estacoes + 1):
        tamanho_testado = tamanho_combinacao
        for conjunto_candidato in itertools.combinations(todas_estacoes, tamanho_combinacao):
            # Timeout (o Alexei falou pro Iuri que podia interromper as execuções pros métodos mais demorados)
            # importante!! parece que a bel já implementou o timeout? avg! Sim, já fiz
            if time.perf_counter() - inicio_execucao > limite:
                return {'guiches': [], 'completo': False, 'k_testado': tamanho_testado,
                        'passos': combinacoes_testadas,
                        'tempo': time.perf_counter() - inicio_execucao}
            combinacoes_testadas += 1
            if verifica_dominancia(adj, conjunto_candidato):
                # parada antecipada -> a primeira solução encontrada ja eh a mínima
                return {'guiches': list(conjunto_candidato), 'completo': True,
                        'k_testado': tamanho_combinacao, 'passos': combinacoes_testadas,
                        'tempo': time.perf_counter() - inicio_execucao}

    return {'guiches': [], 'completo': True, 'k_testado': tamanho_testado,
            'passos': combinacoes_testadas, 'tempo': time.perf_counter() - inicio_execucao}

# ----------------
# BRANCH AND BOUND 
# ----------------
# cria uma árvore de recursão através da decisão de incluir/não incluir cada estação, usa poda por 3 limites (superior, inviabilidade e inferior)
def branch_bound_guiches(adj: dict, limite: float) -> dict:
    inicio_execucao = time.perf_counter()
    todas_estacoes = sorted(adj)
    quantidade_estacoes = len(todas_estacoes)
    vizinhanca_fechada = calcular_vizinhanca_fechada(adj)

    # ordenação dos vértices por grau decrescente p/ que a árvore comece pelo vértice de maior grau
    vertices_ordenados = sorted(todas_estacoes, key=lambda estacao: (-len(adj[estacao]), estacao))
    posicao_na_ordem = {estacao: indice for indice, estacao in enumerate(vertices_ordenados)}

    # última posição da ordem capaz de cobrir cada estação, usada na poda por inviabilidade
    ultima_posicao_que_cobre = {
        estacao: max(posicao_na_ordem[candidata] for candidata in vizinhanca_fechada[estacao])
        for estacao in todas_estacoes}
    grau_maximo = max(len(adj[estacao]) for estacao in todas_estacoes)

    # solução inicial conservadorassa -> guichê em TODAS as estações
    melhor_tamanho = quantidade_estacoes
    melhor_solucao = list(todas_estacoes)

    # quantidade de guichês do conjunto atual que cobrem a estação v
    cobertura = {estacao: 0 for estacao in todas_estacoes}
    quantidade_nao_cobertas = quantidade_estacoes
    conjunto_atual = []
    nos_visitados = 0
    podas = {'cota_superior': 0, 'inviabilidade': 0, 'cota_inferior': 0}
    busca_interrompida = False

    def incrementar_cobertura_vizinhanca(estacao_escolhida):
        nonlocal quantidade_nao_cobertas
        for estacao_coberta in vizinhanca_fechada[estacao_escolhida]:
            if cobertura[estacao_coberta] == 0:
                quantidade_nao_cobertas -= 1
            cobertura[estacao_coberta] += 1

    def decrementar_cobertura_vizinhanca(estacao_escolhida):
        nonlocal quantidade_nao_cobertas
        for estacao_coberta in vizinhanca_fechada[estacao_escolhida]:
            cobertura[estacao_coberta] -= 1
            if cobertura[estacao_coberta] == 0:
                quantidade_nao_cobertas += 1

    def existe_estacao_impossivel_de_cobrir(indice_atual) -> bool:
        return any(cobertura[estacao] == 0 and ultima_posicao_que_cobre[estacao] < indice_atual
                   for estacao in todas_estacoes)

    def buscar_bb(indice_atual):
        nonlocal melhor_tamanho, melhor_solucao, nos_visitados, busca_interrompida
        if busca_interrompida:
            return
        if time.perf_counter() - inicio_execucao > limite:
            busca_interrompida = True
            return
        nos_visitados += 1

        # SUPERIOR -> poda por limite superior
        if len(conjunto_atual) >= melhor_tamanho:
            podas['cota_superior'] += 1
            return

        # verificador de solução completa (todas as estações cobertas)
        if quantidade_nao_cobertas == 0:
            melhor_tamanho = len(conjunto_atual)
            melhor_solucao = list(conjunto_atual)
            return

        # Se chegou no fim das estações sem cobrir todas ---> ramo desrespeita a obrigação
        if indice_atual == quantidade_estacoes:
            return

        estacao_atual = vertices_ordenados[indice_atual]

        # INVIADILIDADE -> poda por inviabilidade no futuro
        if existe_estacao_impossivel_de_cobrir(indice_atual):
            podas['inviabilidade'] += 1
            return

        # INFERIOR -> poda por cota inferior (cada guichê cobre no máximo grau_maximo + 1 (ele mesmo) estações)
        cota_inferior_adicional = math.ceil(quantidade_nao_cobertas / (grau_maximo + 1))
        if len(conjunto_atual) + cota_inferior_adicional >= melhor_tamanho:
            podas['cota_inferior'] += 1
            return

        # Opção 1 -> inclui a estação atual
        conjunto_atual.append(estacao_atual)
        incrementar_cobertura_vizinhanca(estacao_atual)
        buscar_bb(indice_atual + 1)
        # backtracking
        decrementar_cobertura_vizinhanca(estacao_atual)
        conjunto_atual.pop()

        # Opção 2 -> não inclui a estação atual
        buscar_bb(indice_atual + 1)

    sys.setrecursionlimit(max(sys.getrecursionlimit(), quantidade_estacoes + 200))
    buscar_bb(0)

    return {'guiches': melhor_solucao, 'completo': not busca_interrompida,
            'k_testado': melhor_tamanho, 'passos': nos_visitados,
            'podas': podas, 'tamanho_inicial': quantidade_estacoes,
            'tempo': time.perf_counter() - inicio_execucao}

# ---------------
# APROXIMADA
# ---------------
# heuristica gulosa paseada no problema de cobertura de conjuntos
# param. limite inserido só para manter a assinatura padrao, mas não é usado...
def aproximada_guiches(adj: dict, limite: float) -> dict:
    inicio_execucao = time.perf_counter()
    todas_estacoes = sorted(adj)
    vizinhanca_fechada = calcular_vizinhanca_fechada(adj)
    conjunto_guiches = []
    estacoes_nao_cobertas = set(todas_estacoes)
    avaliacoes_realizadas = 0

    while estacoes_nao_cobertas:
        melhor_vertice = None
        maior_cobertura = -1
        for estacao_candidata in todas_estacoes:
            avaliacoes_realizadas += 1
            novos_cobertos = len(vizinhanca_fechada[estacao_candidata] & estacoes_nao_cobertas)
            if novos_cobertos > maior_cobertura:
                maior_cobertura = novos_cobertos
                melhor_vertice = estacao_candidata
        conjunto_guiches.append(melhor_vertice)
        estacoes_nao_cobertas -= vizinhanca_fechada[melhor_vertice]

    return {'guiches': conjunto_guiches, 'completo': True,
            'k_testado': len(conjunto_guiches), 'passos': avaliacoes_realizadas,
            'tempo': time.perf_counter() - inicio_execucao}


# MÉTODOS DO PROBLEMA B -> indexados pelo seletor da interface
GUICHES_POR_METODO = {
    'forca_bruta': forca_bruta_guiches,
    'branch_bound': branch_bound_guiches,
    'aproximada': aproximada_guiches,
}

ALGORITMOS = {
    ('B', 'forca_bruta'): forca_bruta_guiches,
    ('B', 'branch_bound'): branch_bound_guiches,
    ('B', 'aproximada'): aproximada_guiches,
}

# ----------------------------------------------------------
# PROBLEMA C: PERÍODOS DE MANUTENÇÃO (COLORAÇÃO DE VÉRTICES)
# ----------------------------------------------------------
def ordenarPorGrau(adj: dict) -> list:
    # estacoes em ordem de grau decrescente, desempatando pelo nome
    pares = []
    for estacao in adj:
        grau = len(adj[estacao])
        pares.append((-grau, estacao))     # o sinal de menos faz o maior grau vir primeiro
    pares.sort()                           # ordena pelo grau
    ordemPorGrau = []
    for par in pares:
        ordemPorGrau.append(par[1])        # guarda só o nome
    return ordemPorGrau


def prepararColoracao(adj: dict) -> tuple:
    # Troca os nomes por índices na ordem de grau, para a busca ficar mais simples
    ordemPorGrau = ordenarPorGrau(adj)

    # nome da estação -> número dela (a posição em ordemPorGrau)
    estacaoComGrau = {}
    for i in range(len(ordemPorGrau)):
        estacaoComGrau[ordemPorGrau[i]] = i

    # vizinhas de cada estação, escritas com números
    vizinhos = []
    for estacao in ordemPorGrau:
        vizinhasEstacao = []
        for vizinha in sorted(adj[estacao]):
            vizinhasEstacao.append(estacaoComGrau[vizinha])
        vizinhos.append(vizinhasEstacao)
    return ordemPorGrau, vizinhos

def traduzirParaNomes(ordem: list, cor: list) -> dict:
    # Converte a coloração por número (lista) em coloração por nome (dicionário)
    cores = {}
    for i in range(len(ordem)):
        cores[ordem[i]] = cor[i]
    return cores

def coloracaoValida(cor: list, arestas: list) -> bool:
    # AVALIADOR: verdadeiro se nenhuma aresta liga duas estações com a mesma cor.
    for a, b in arestas:
        if cor[a] == cor[b]:
            return False
    return True

# ---------------
# FORCA BRUTA
# ---------------
# (c) Gera todas as k^n colorações e so confere se alguma eh válida ao chegar na folha
def forcaBrutaColoracao(adj: dict, limite: float | None = None) -> dict:
    comeco = time.perf_counter()
    ordem, vizinhos = prepararColoracao(adj)
    n = len(ordem)

    # cada aresta uma vez só, vizinhos tem os dois sentidos entao guarda só i < j
    arestas = []
    for i in range(n):
        for j in vizinhos[i]:
            if i < j:
                arestas.append((i, j))

    cor = []
    for i in range(n):
        cor.append(0)
    passos = 0

    def gerar(i: int, k: int) -> bool:
        nonlocal passos                                # permite alterar a variavel passos de fora
        if i == n:                                     # folha: coloraca completa
            return coloracaoValida(cor, arestas)       
        for c in range(k):                             # GERADOR: todas as cores
            passos = passos + 1
            cor[i] = c
            if gerar(i + 1, k):
                return True
        return False

    for k in range(1, n + 1):
        if gerar(0, k):
            return {'cores': traduzirParaNomes(ordem, cor), 'k': k, 'completo': True,
                    'tempo': time.perf_counter() - comeco, 'passos': passos}
    return {'cores': {}, 'k': 0, 'completo': True,              # grafo sem estações
            'tempo': time.perf_counter() - comeco, 'passos': passos}

# ----------------
# APROXIMADA
# ----------------
def gulosaAproximadaColoracao(adj: dict, limite: float | None = None) -> dict:
    # (c) heuristica gulosa de Welsh e Powell (1967): segue as estacoes em ordem de grau
    # decrescente e da a cada uma a menor cor que nenhuma vizinha já colorida usa,
    # sem nunca voltar atrás. O(n log n + m) e no maximo delta + 1 cores
    comeco = time.perf_counter()
    cores = {}
    for v in ordenarPorGrau(adj):                     
        proibidas = set()
        for u in adj[v]:
            if u in cores:                             # vizinha já colorida
                proibidas.add(cores[u])
        c = 0
        while c in proibidas:                          # criterio guloso: menor cor livre
            c = c + 1
        cores[v] = c                                   # nunca mais muda

    # as cores usadas sao sempre 0, 1, ..., maior, entao k = maior cor + 1
    k = 0
    for v in cores:
        if cores[v] + 1 > k:
            k = cores[v] + 1
    return {'cores': cores, 'k': k, 'completo': True,
            'tempo': time.perf_counter() - comeco, 'passos': len(cores)}

def lowerBoundColoracao(adj: dict) -> int:
    # menor numero de cores possivel: 1 sem arestas, 2 se o grafo é bipartido e 3 se tem ciclo ímpar (testado com busca em largura alternando 2 cores)
    if len(adj) == 0:
        return 0
    temAresta = False
    for v in adj:
        if len(adj[v]) > 0:
            temAresta = True
    if not temAresta:
        return 1

    lado = {}
    for origem in adj:
        if origem not in lado:                         # comeca uma busca em cada parte do grafo
            lado[origem] = 0
            fila = [origem]
            inicioFila = 0
            while inicioFila < len(fila):
                v = fila[inicioFila]
                inicioFila = inicioFila + 1
                for u in adj[v]:
                    if u not in lado:
                        lado[u] = 1 - lado[v]          # vizinha vai para o lado oposto
                        fila.append(u)
                    elif lado[u] == lado[v]:           # aresta do mesmo lado eh ciclo ímpar
                        return 3
    return 2

# ----------------
# BRANCH AND BOUND
# ----------------
def bnbColoracao(adj: dict, limite: float | None = None) -> dict:
    # (c) Branch-and-bound: a mesma árvore da força bruta, com podas.
    # - limite superior inicial: a heurística gulosa
    # - limite inferior: lowerBoundColoracao, que encerra a busca ao ser atingido
    # - poda por restrição: a cor nao pode repetir a de uma vizinha já colorida
    # - poda por limite: tem que usar menos cores que a melhor solução
    # - simetria: cada estação usa uma cor já usada ou só a próxima cor nova (copia do artigo!!)
    comeco = time.perf_counter()
    ordem, vizinhos = prepararColoracao(adj)
    n = len(ordem)

    inicial = gulosaAproximadaColoracao(adj)                # limite superior
    melhor_k = inicial['k']
    melhor_cor = []
    for v in ordem:
        melhor_cor.append(inicial['cores'][v])
    piso = lowerBoundColoracao(adj)              # limite inferior

    cor = []
    for i in range(n):
        cor.append(-1)                                 # -1 = estação ainda sem cor
    passos = 0

    def bnb(i: int, usadas: int) -> None:
        nonlocal melhor_k, melhor_cor, passos          # permite alterar essas variáveis de fora
        if melhor_k == piso:                           # nenhuma soluçcao pode ser melhor
            return
        if i == n:                                     # folha: só chega aqui se usadas < melhor_k
            melhor_k = usadas
            melhor_cor = []
            for c in cor:                              # guarda uma cópia da coloração
                melhor_cor.append(c)
            return

        proibidas = set()
        for j in vizinhos[i]:
            if cor[j] != -1:                           # vizinha já colorida
                proibidas.add(cor[j])

        for c in range(usadas + 1):                    # simetria: cores usadas + a proxima nova
            passos = passos + 1
            if c in proibidas:                         # poda por restrição
                continue
            if c == usadas:                            # c é uma cor nova
                nova = usadas + 1
            else:
                nova = usadas
            if nova >= melhor_k:                       # poda por limite
                continue
            cor[i] = c                                 # coloca a opcao
            bnb(i + 1, nova)
            cor[i] = -1                                # desfaz a opcao

    bnb(0, 0)
    return {'cores': traduzirParaNomes(ordem, melhor_cor), 'k': melhor_k, 'completo': True,
            'tempo': time.perf_counter() - comeco, 'passos': passos}

# algoritmos usados pela interface
ALGORITMOS.update({
    ('A', 'forca_bruta'):  ciclo_forca_bruta,
    ('A', 'branch_bound'): ciclo_branch_bound,
    ('A', 'aproximada'): ciclo_heuristica,
    ('C', 'forca_bruta'): forcaBrutaColoracao,
    ('C', 'branch_bound'): bnbColoracao,
    ('C', 'aproximada'): gulosaAproximadaColoracao,
})

NOMES_METODOS = {
    'forca_bruta': 'força bruta',
    'branch_bound': 'branch-and-bound',
    'aproximada': 'heurística gulosa',
}

# -----------------------------
# INTERFACE
# -----------------------------
def criar_html(conteudo=''):
    try:
        return ui.html(conteudo, sanitize=False)   
    except TypeError:
        return ui.html(conteudo)                  

def listar_exemplos():
    exemplos = []
    for p in sorted(DADOS.glob('estacoes_*.txt')):
        nome = p.stem[len('estacoes_'):]
        if (DADOS / f'linhas_{nome}.txt').exists():
            exemplos.append(nome)
    return exemplos

# header 
with ui.header().style(
    f'background-color: {azul_principal};'
).classes('items-center justify-center'):

    with ui.row().classes('items-center gap-3'):
        ui.icon('train', size='40px').classes('text-white')
        ui.label('Trabalho Prático - PAA').classes('text-3xl font-bold text-white')
        ui.label('Eduardo • Izabel • Sirius • Theo').classes('text-sm text-white opacity-90')

# body 
with ui.column().classes('w-full p-6 gap-5'):

    # controles na horizontal, acima do mapa 
    with ui.card().classes('p-5 w-full'):
        with ui.row().classes('w-full items-start justify-between gap-8'):

            # problema
            with ui.column().classes('gap-2'):
                ui.label('Problemas').classes('text-xl font-bold')

                ui.label('Escolha o problema que deseja resolver:').classes('text-sm').style(
                    f'color: {cinza_texto};')

                problema = ui.select(
                    {
                        'A': 'A - Máximo de estações',
                        'B': 'B - Instalação de guichês',
                        'C': 'C - Períodos de manutenção',
                    },
                    value='A',
                    label='Problema'
                ).classes('w-64')

                inicio_sel = ui.select([], label='Estação inicial (problema A)').classes('w-64')
                inicio_sel.bind_visibility_from(problema, 'value', backward=lambda v: v == 'A')

            # metodo
            with ui.column().classes('gap-2'):
                ui.label('Método de solução').classes('text-xl font-bold')

                metodo = ui.select(
                    {
                        'forca_bruta': 'Força Bruta',
                        'branch_bound': 'Branch and Bound',
                        'aproximada': 'Solução Aproximada',
                    },
                    value='forca_bruta',
                    label='Algoritmo'
                ).classes('w-64')

                limite_s = ui.number('Tempo limite (segundos)', value=60, min=1, format='%.0f').classes('w-64')

            # arquivo 
            with ui.column().classes('gap-2'):
                ui.label('Arquivos de entrada').classes('text-xl font-bold')

                up_est = ui.upload(on_upload=lambda e: tratar_upload(e, 'est'), auto_upload=True,
                                   max_files=1).props('accept=.txt').classes('hidden')
                up_lin = ui.upload(on_upload=lambda e: tratar_upload(e, 'lin'), auto_upload=True,
                                   max_files=1).props('accept=.txt').classes('hidden')

                with ui.row().classes('items-center gap-2'):
                    ui.button(icon='upload_file', on_click=lambda: up_est.run_method('pickFiles')).props(
                        'outline round dense').tooltip('Localização das Estações (.txt)')
                    lbl_est = ui.label('Nenhum arquivo carregado').classes('text-xs').style(f'color: {cinza_texto};')

                with ui.row().classes('items-center gap-2'):
                    ui.button(icon='route', on_click=lambda: up_lin.run_method('pickFiles')).props(
                        'outline round dense').tooltip('Linhas de Metrô (.txt)')
                    lbl_lin = ui.label('Nenhum arquivo carregado').classes('text-xs').style(f'color: {cinza_texto};')

                # exemplos prontos (pasta data/)
                exemplos = listar_exemplos()
                with ui.row().classes('items-center gap-2'):
                    exemplo_sel = ui.select(exemplos, value=exemplos[0] if exemplos else None,
                                            label='Conjunto de teste').classes('w-40')
                    ui.button(icon='download', on_click=lambda: carregar_exemplo()).props(
                        'outline round dense').tooltip('Carregar conjunto de teste')

            # execucao 
            with ui.column().classes('gap-2 self-center'):
                botao_exec = ui.button('Executar algoritmo', icon='play_arrow',
                                       on_click=lambda: executar()).style(
                    f'background-color: {azul_principal};').props('size=lg')
                spinner = ui.spinner(size='lg').classes('self-center')
                spinner.visible = False

    # mapa 
    with ui.card().classes('p-5 w-full'):
        with ui.row().classes('items-center gap-3'):
            ui.icon('map', size='30px').style(f'color: {azul_principal};')
            ui.label('Mapa do Metrô de Paris').classes('text-xl font-bold')

        ui.separator().classes('my-3')
        with ui.element('div').classes(
            'w-full h-[500px] rounded-xl flex items-center justify-center relative'
        ).props('id=mapa-container').style(
            f'background-color: {creme}; border: 2px solid {cinza_claro}; overflow: hidden;'
        ) as mapa_container:
            with ui.row().classes(
                'absolute top-2 right-2 z-10 items-center gap-1 bg-white/80 rounded-lg p-1'
            ):
                ui.button(icon='remove', on_click=lambda: alterar_zoom(-0.2)).props(
                    'round flat dense').tooltip('Diminuir zoom')
                ui.button(icon='add', on_click=lambda: alterar_zoom(0.2)).props(
                    'round flat dense').tooltip('Aumentar zoom')
                ui.button(icon='person', on_click=lambda: alternar_tela_cheia()).props(
                    'round flat dense').tooltip('Alternar tela cheia')
            icone_mapa = ui.icon('map', size='70px').style(f'color: {cinza_claro};')
            mapa = criar_html('').classes('w-full h-full')
        legenda = ui.row().classes('gap-3 mt-2')

    # resultado 
    with ui.card().classes('p-5 w-full'):
        ui.label('Resultado').classes('text-xl font-bold')
        ui.separator().classes('my-3')
        resultado = ui.column().classes('gap-1 w-full')
        with resultado:
            ui.label('Carregue os arquivos e execute um algoritmo.').classes('text-sm').style(
                f'color: {cinza_texto};')
        with ui.row().classes('gap-3 mt-3'):
            ui.button('Salvar resultado (.txt)', icon='save',
                      on_click=lambda: salvar_relatorio_web()).props('outline')

# -----------------------------
# LOGICA DA INTERFACE
# -----------------------------
def alterar_zoom(delta):
    global zoom_mapa
    zoom_mapa = max(0.5, min(3.0, zoom_mapa + delta))
    redesenhar(estado.get('destaque'))

def alternar_tela_cheia():
    ui.run_javascript('''
        const el = document.getElementById("mapa-container");
        if (!el) return;
        if (!document.fullscreenElement) {
            el.requestFullscreen().then(() => {
                el.style.height = "100vh";
                el.style.width = "100vw";
                el.style.borderRadius = "0";
            }).catch(() => {});
        } else {
            document.exitFullscreen();
        }
        if (!el.dataset.fullscreenListener) {
            el.dataset.fullscreenListener = "true";
            document.addEventListener("fullscreenchange", () => {
                const mapa = document.getElementById("mapa-container");
                if (!mapa) return;
                if (document.fullscreenElement === mapa) {
                    mapa.style.height = "100vh";
                    mapa.style.width = "100vw";
                    mapa.style.borderRadius = "0";
                } else {
                    mapa.style.height = "500px";
                    mapa.style.width = "100%";
                    mapa.style.borderRadius = "0.75rem";
                }
            });
        }
    ''')

def redesenhar(destaque=None):
    estado['destaque'] = destaque or {}
    svg = gerar_svg(estado['destaque'])
    mapa.content = svg
    icone_mapa.visible = not svg
    ui.run_javascript('''
        const container = document.getElementById("mapa-container");
        if (container && !container.dataset.panEnabled) {
            container.dataset.panEnabled = "true";
            let arrastando = false;
            let inicioX = 0;
            let inicioY = 0;
            let deslocamentoX = 0;
            let deslocamentoY = 0;
            let svgAtual = null;

            container.addEventListener("pointerdown", (event) => {
                const svg = event.target.closest("svg");
                if (!svg || event.button !== 0) return;
                arrastando = true;
                svgAtual = svg;
                inicioX = event.clientX - deslocamentoX;
                inicioY = event.clientY - deslocamentoY;
                svg.style.cursor = "grabbing";
                svg.style.userSelect = "none";
                container.setPointerCapture(event.pointerId);
                event.preventDefault();
            });

            container.addEventListener("pointermove", (event) => {
                if (!arrastando || !svgAtual) return;
                deslocamentoX = event.clientX - inicioX;
                deslocamentoY = event.clientY - inicioY;
                svgAtual.style.transform =
                    `translate(${deslocamentoX}px, ${deslocamentoY}px)`;
            });

            const finalizarArrasto = () => {
                if (svgAtual) svgAtual.style.cursor = "grab";
                arrastando = false;
                svgAtual = null;
            };
            container.addEventListener("pointerup", finalizarArrasto);
            container.addEventListener("pointercancel", finalizarArrasto);
            container.addEventListener("lostpointercapture", finalizarArrasto);
        }
        const svg = container && container.querySelector("svg");
        if (svg) {
            svg.style.cursor = "grab";
            svg.style.touchAction = "none";
        }
    ''')
    legenda.clear()
    with legenda:
        for ident, cor, _ in estado['linhas']:
            ui.label(ident).classes('text-xs font-bold px-2 rounded').style(
                f'background-color: {cor_hex(cor)}; color: #fff; text-shadow: 0 0 2px #000;')

def relatorio_coloracao(r: dict, metodo_c: str, limite: float) -> tuple:
    # titulo e linhas do resultado do problema C, usados na interface
    titulo = f'Problema C — períodos de manutenção ({NOMES_METODOS[metodo_c]})'
    if not r['cores']:
        return 'Tempo limite atingido', [
            f'Sem solução confirmada em {limite:.0f}s ({NOMES_METODOS[metodo_c]}).',
            f'Atribuições testadas: {r["passos"]}']
    if not r['completo']:
        cabecalho = f'Melhor solução encontrada antes do limite de {limite:.0f}s: {r["k"]} períodos'
    elif metodo_c == 'aproximada':
        cabecalho = f'Períodos encontrados pela heurística (não garante o mínimo): {r["k"]}'
    else:
        cabecalho = f'Número mínimo de períodos de manutenção: {r["k"]}'
    grupos = {}
    for est, c in r['cores'].items():
        grupos.setdefault(c, []).append(est)
    linhas = [cabecalho]
    for c in sorted(grupos):
        linhas.append(f'Período {c + 1}: ' + ', '.join(nome_bonito(x) for x in sorted(grupos[c])))
    linhas.append(f'Tempo: {r["tempo"]:.6f} s ({r["tempo"] * 1000:.3f} ms) | '
                  f'atribuições testadas: {r["passos"]}')
    return titulo, linhas

def mostrar_resultado(titulo, linhas, ok=True):
    global ultimo_relatorio
    ultimo_relatorio = titulo + '\n' + '\n'.join(linhas) + '\n'
    resultado.clear()
    with resultado:
        ui.label(titulo).classes('text-lg font-bold').style(
            f'color: {verde_resultado if ok else azul_principal};')
        for l in linhas:
            ui.label(l).classes('text-sm')

def reconstruir():
    estado['adj'], estado['arestas'] = {}, {}
    if estado['estacoes'] and estado['linhas']:
        try:
            estado['adj'], estado['arestas'] = montar_grafo(estado['estacoes'], estado['linhas'])
        except ValueError as e:
            ui.notify(str(e), type='negative', multi_line=True)
    inicio_sel.set_options(sorted(estado['adj']), value=None)
    inicio_sel.value = 'Nation' if 'Nation' in estado['adj'] else None
    redesenhar()

def carregar_estacoes(texto, nome):
    try:
        estado['estacoes'] = ler_estacoes(texto)
    except ValueError as e:
        ui.notify(str(e), type='negative')
        return
    lbl_est.text = f'{nome} — {len(estado["estacoes"])} estações'
    reconstruir()

def carregar_linhas(texto, nome):
    try:
        estado['linhas'] = ler_linhas(texto)
    except ValueError as e:
        ui.notify(str(e), type='negative')
        return
    lbl_lin.text = f'{nome} — {len(estado["linhas"])} linhas'
    desconhecidas = cores_desconhecidas(estado['linhas'])
    if desconhecidas:
        ui.notify('Cores desconhecidas, desenhadas em cinza: ' + ', '.join(desconhecidas), type='warning')
    reconstruir()

async def tratar_upload(e, tipo):
    if hasattr(e, 'file'):               
        texto = await e.file.text()
        nome = e.file.name
    else:                                
        texto = e.content.read().decode('utf-8')
        nome = e.name
    if tipo == 'est':
        carregar_estacoes(texto, nome)
        up_est.reset()
    else:
        carregar_linhas(texto, nome)
        up_lin.reset()

def carregar_exemplo():
    nome = exemplo_sel.value
    if not nome:
        ui.notify('Nenhum conjunto de teste encontrado na pasta data/.', type='warning')
        return
    estado['linhas'] = []
    carregar_estacoes((DADOS / f'estacoes_{nome}.txt').read_text(encoding='utf-8'), f'estacoes_{nome}.txt')
    carregar_linhas((DADOS / f'linhas_{nome}.txt').read_text(encoding='utf-8'), f'linhas_{nome}.txt')

async def executar():
    if not estado['adj']:
        ui.notify('Carregue o arquivo de estações e o de linhas primeiro.', type='warning')
        return
    prob, met = problema.value, metodo.value
    algoritmo = ALGORITMOS.get((prob, met))
    if algoritmo is None:
        ui.notify(f'{NOMES_METODOS[met].capitalize()} ainda não foi implementado '
                  f'para o problema {prob}.', type='info')
        return

    inicio = inicio_sel.value
    if prob == 'A' and not inicio:
        ui.notify('Escolha a estação inicial.', type='warning')
        return
    limite = float(limite_s.value or 60)
    adj = estado['adj']
    botao_exec.disable()
    spinner.visible = True
    try:
        if problema.value == 'A':
            inicio = inicio_sel.value
            if not inicio:
                ui.notify('Escolha a estação inicial.', type='warning')
                return
            r = await run.io_bound(algoritmo, adj, inicio, limite)
            if not r['ciclo']:
                mostrar_resultado('Nenhum ciclo encontrado', [
                    f'A estação {nome_bonito(inicio)} não pertence a nenhum ciclo simples '
                    f'(ou o tempo limite foi atingido).',
                    f'Tempo: {r["tempo"]:.6f} s ({r["tempo"] * 1000:.3f} ms)'], ok=False)
                redesenhar({'inicio': inicio})
            else:
                n_est = len(r['ciclo']) - 1
                linhas = [f'Máximo de estações visitadas (contando a inicial): {n_est}',
                          'Percurso: ' + ' → '.join(nome_bonito(x) for x in r['ciclo']),
                          f'Tempo: {r["tempo"]:.6f} s ({r["tempo"] * 1000:.3f} ms) | passos: {r["passos"]}']
                if not r['completo']:
                    linhas.append(f'⚠ Tempo limite de {limite:.0f}s atingido: este é o melhor ciclo '
                                  f'encontrado, não necessariamente o ótimo.')
                mostrar_resultado(f'Problema A — maior ciclo ({NOMES_METODOS[metodo.value]})', linhas, ok=r['completo'])
                redesenhar({'ciclo': r['ciclo'], 'inicio': inicio})

        elif problema.value == 'B':
            r = await run.io_bound(GUICHES_POR_METODO[metodo.value], adj, limite)
            if not r['completo']:
                mostrar_resultado('Tempo limite atingido', [
                    f'Nenhuma solução encontrada até k = {r["k_testado"]} guichês em {limite:.0f}s.',
                    'A força bruta cresce como C(n, k): use um arquivo com menos linhas.'], ok=False)
                redesenhar()
            else:
                g = sorted(r['guiches'])
                mostrar_resultado(f'Problema B — guichês ({NOMES_METODOS[metodo.value]})', [
                    f'Número mínimo de guichês: {len(g)}',
                    'Estações: ' + ', '.join(nome_bonito(x) for x in g),
                    f'Tempo: {r["tempo"]:.6f} s ({r["tempo"] * 1000:.3f} ms) | combinações testadas: {r["passos"]}'])
                redesenhar({'guiches': set(g)})

        else:
            r = await run.io_bound(ALGORITMOS[('C', metodo.value)], adj, limite)
            titulo, linhas = relatorio_coloracao(r, metodo.value, limite)
            mostrar_resultado(titulo, linhas, ok=r['completo'])
            redesenhar({'cores': r['cores']} if r['cores'] else None)
    finally:
        spinner.visible = False
        botao_exec.enable()

# -----------------------------
# MAIN
# -----------------------------

# -----------------------------
# EXPORTACAO DE RESULTADOS
# -----------------------------
def salvar_relatorio_web():
    nome = 'resultado_simulacao.txt'
    ui.download.content(ultimo_relatorio, nome, 'text/plain; charset=utf-8')
    ui.notify(f'Preparando {nome}', type='positive')

def iniciar_servidor_web(porta: int):
    # executa o NiceGUI e abre a pagina no navegador
    print(f"Página web: http://127.0.0.1:{porta}")
    print("Para encerrar a página, feche a janela do servidor ou pressione Ctrl+C nela.")
    ui.run(
        title="G6 - Trabalho PAA",
        host="127.0.0.1",
        port=porta,
        reload=False,
        show=True,
        storage_secret="paa-g6-local-app",
    )

# -----------------------------
# RODAR EXPERIMENTOS (--rodar)
# -----------------------------
# python main.py --rodar [a, b e/ou c] [segundos]

MARCA_RESULTADO = '@@RESULTADO@@'
CAMPOS_RODAR = ['problema', 'arquivo', 'linhas', 'estacoes', 'arestas', 'metodo', 'timeout_s',
                'X_aproximada_s', 'status', 'rodada', 'rodada_limite_s', 'tempo_s', 'vezes_X',
                'valor', 'valido', 'passos', 'inicio', 'solucao']

def carregar_conjunto(nome):
    # le os dois .txt do conjunto e devolve (grafo, quantidade de arestas, quantidade de linhas)
    estacoes = ler_estacoes((DADOS / f'estacoes_{nome}.txt').read_text(encoding='utf-8'))
    linhas = ler_linhas((DADOS / f'linhas_{nome}.txt').read_text(encoding='utf-8'))
    adj, arestas = montar_grafo(estacoes, linhas)
    return adj, len(arestas), len(linhas)

def estacao_inicial(adj):
    # problema A: a estacao de maior grau, desempatando pelo nome
    return min(adj, key=lambda v: (-len(adj[v]), v))

def conferir_solucao(problema, adj, r, inicio):
    # devolve (valor, valido, solucao) conferindo a resposta 
    if problema == 'A':
        ciclo = r['ciclo']
        valido = not ciclo or (
            len(ciclo) >= 4 and ciclo[0] == ciclo[-1] == inicio
            and len(set(ciclo[:-1])) == len(ciclo) - 1
            and all(b in adj[a] for a, b in zip(ciclo, ciclo[1:])))
        return (len(ciclo) - 1 if ciclo else 0), valido, ' > '.join(ciclo)
    if problema == 'B':
        guiches = set(r['guiches'])
        valido = all(v in guiches or adj[v] & guiches for v in adj)
        return len(guiches), valido, ', '.join(sorted(guiches))
    cores = r['cores']
    valido = (set(cores) == set(adj) and len(set(cores.values())) == r['k']
              and all(cores[u] != cores[v] for u in adj for v in adj[u]))
    return r['k'], valido, ', '.join(f'{est}={cores[est]}' for est in sorted(cores))

def executar_algoritmo(problema, metodo, adj, inicio, limite):
    # roda um algoritmo de ALGORITMOS (sem mexer nele) e devolve os campos medidos
    algoritmo = ALGORITMOS[(problema, metodo)]
    comeco = time.perf_counter()
    r = algoritmo(adj, inicio, limite) if problema == 'A' else algoritmo(adj, limite)
    tempo = time.perf_counter() - comeco
    valor, valido, solucao = conferir_solucao(problema, adj, r, inicio)
    if not solucao:      # estourou o tempo sem nenhuma solução guardada
        valor, valido = '', None
    return {'status': 'ok' if r['completo'] else 'limite', 'tempo': tempo, 'passos': r['passos'],
            'valor': valor, 'valido': valido, 'solucao': solucao}

def rodar_execucao_filha(problema, metodo, nome, limite, inicio):
    # o cronometro abaixo encerra o processo se o algoritmo passar do temp
    adj, _, _ = carregar_conjunto(nome)

    def estourou():
        print(MARCA_RESULTADO + json.dumps({'status': 'limite', 'tempo': limite}), flush=True)
        os._exit(0)

    cronometro = threading.Timer(limite + 1.0, estourou)   # +1 s para quem para sozinho no limite
    cronometro.daemon = True
    cronometro.start()
    resultado = executar_algoritmo(problema, metodo, adj, None if inicio == '-' else inicio, limite)
    cronometro.cancel()
    print(MARCA_RESULTADO + json.dumps(resultado), flush=True)

def executar_em_processo(problema, metodo, nome, limite, inicio):
    comando = [sys.executable, str(Path(__file__).resolve()), '--rodar-exec',
               problema, metodo, nome, repr(limite), inicio or '-']
    try:
        saida = subprocess.run(comando, capture_output=True, text=True, encoding='utf-8',
                               errors='replace', timeout=limite + 60, cwd=str(PASTA))
    except subprocess.TimeoutExpired:
        return {'status': 'limite', 'tempo': limite}
    for linha in saida.stdout.splitlines():
        if linha.startswith(MARCA_RESULTADO):
            return json.loads(linha[len(MARCA_RESULTADO):])
    erro = saida.stderr.strip().splitlines()
    return {'status': 'erro: ' + (erro[-1] if erro else 'sem resposta'), 'tempo': ''}

def marcas_de_tempo(x, timeout):
    # flags: X * 10^6, X * 10^9, X * 10^12... enquanto menores que o timeout, a ultima eh o timeout
    marcas = []
    k = 1
    while x * 10 ** (3 * k + 3) < timeout:
        marcas.append(x * 10 ** (3 * k + 3))
        k += 1
    marcas.append(timeout)
    return marcas

def formatar_duracao(segundos):
    horas, resto = divmod(int(round(segundos)), 3600)
    minutos, segs = divmod(resto, 60)
    return f'{horas} h {minutos} min {segs} s' if horas else f'{minutos} min {segs} s'

def interpretar_rodar(argumentos):
    # tokens depois de --rodar: letras a/b/c (juntas ou separadas) e os segundos
    letras, segundos = '', None
    for token in argumentos:
        if token.replace('.', '', 1).isdigit():
            segundos = float(token)
        elif token and set(token.lower()) <= set('abc'):
            letras += token.upper()
        else:
            raise ValueError(f'argumento inválido: {token}')
    if segundos is None or segundos <= 0:
        raise ValueError('informe os segundos (número maior que zero)')
    problemas = ''.join(dict.fromkeys(letras or 'ABC'))      # sem repetir, mantendo a ordem
    return problemas, segundos

def rodar_experimentos(argumentos):
    try:
        problemas, timeout = interpretar_rodar(argumentos)
    except ValueError as erro:
        print(f'Erro: {erro}')
        print('Uso: python main.py --rodar [a, b e/ou c] [segundos]   ex.: python main.py --rodar a b c 3600')
        return
    conjuntos = listar_exemplos()
    if not conjuntos:
        print('Nenhum conjunto de teste em data/. Rode primeiro: python main.py --gerar')
        return

    grafos = {nome: carregar_conjunto(nome) for nome in conjuntos}
    metodos_exatos = ['branch_bound', 'forca_bruta']
    total = len(problemas) * len(conjuntos) * len(metodos_exatos)
    maximo = total * timeout                      # pior caso: toda execucao vai ate o timeout
    print(f'Rodando... tempo estimado: no máximo {maximo:.0f} segundos ({formatar_duracao(maximo)})')
    print(f'Problemas: {", ".join(problemas)} | conjuntos: {", ".join(conjuntos)} | '
          f'{total} execuções exatas de até {timeout:.0f} s (aproximação não conta: é bem rápida)')

    pasta = PASTA / 'result'
    pasta.mkdir(exist_ok=True)
    destino = pasta / f'rodar_{problemas}_{int(timeout)}s_{datetime.now():%Y%m%d_%H%M%S}.csv'
    inicio_total = time.perf_counter()

    with destino.open('w', newline='', encoding='utf-8-sig') as arquivo:
        saida = csv.DictWriter(arquivo, fieldnames=CAMPOS_RODAR)
        saida.writeheader()

        def gravar(problema, nome, metodo, x, marcas, r, inicio):
            adj, n_arestas, n_linhas = grafos[nome]
            tempo = r.get('tempo', '')
            rodada, limite_rodada = '', ''
            if r['status'] == 'limite':
                rodada = 'timeout'
            elif tempo != '':
                for i, marca in enumerate(marcas, 1):
                    if tempo <= marca:
                        rodada, limite_rodada = i, marca
                        break
            linha = {'problema': problema, 'arquivo': nome, 'linhas': n_linhas,
                     'estacoes': len(adj), 'arestas': n_arestas, 'metodo': metodo,
                     'timeout_s': timeout if metodo != 'aproximada' else '',
                     'X_aproximada_s': f'{x:.9f}', 'status': r['status'], 'rodada': rodada,
                     'rodada_limite_s': f'{limite_rodada:.6f}' if limite_rodada != '' else '',
                     'tempo_s': f'{tempo:.6f}' if tempo != '' else '',
                     'vezes_X': f'{tempo / x:.1f}' if tempo != '' else '',
                     'valor': r.get('valor', ''),
                     'valido': {True: 'sim', False: 'nao', None: ''}[r.get('valido')],
                     'passos': r.get('passos', ''),
                     'inicio': inicio if problema == 'A' else '', 'solucao': r.get('solucao', '')}
            saida.writerow(linha)
            arquivo.flush()               # preserva o que ja terminou se for interrompido
            return linha

        try:
            # 1) aproximacao nos conjuntos: o tempo X de cada problema (media)
            aproximadas, X, marcas = {}, {}, {}
            for problema in problemas:
                for nome in conjuntos:
                    adj = grafos[nome][0]
                    aproximadas[(problema, nome)] = executar_algoritmo(
                        problema, 'aproximada', adj, estacao_inicial(adj), timeout)
                tempos = [aproximadas[(problema, nome)]['tempo'] for nome in conjuntos]
                X[problema] = max(sum(tempos) / len(tempos), 1e-9)
                marcas[problema] = marcas_de_tempo(X[problema], timeout)
                print(f'Problema {problema}: aproximação X = {X[problema]:.9f} s | rodadas (flags): ' +
                      ' | '.join(f'{i}a = {m:.3f} s' for i, m in enumerate(marcas[problema], 1)))
                for nome in conjuntos:
                    adj = grafos[nome][0]
                    gravar(problema, nome, 'aproximada', X[problema], marcas[problema],
                           aproximadas[(problema, nome)], estacao_inicial(adj))

            # 2) branch-and-bound e forca bruta, uma execucao de cada com o timeout dado
            feitas = 0
            for problema in problemas:
                for nome in conjuntos:
                    inicio = estacao_inicial(grafos[nome][0]) if problema == 'A' else None
                    for metodo in metodos_exatos:
                        r = executar_em_processo(problema, metodo, nome, timeout, inicio)
                        linha = gravar(problema, nome, metodo, X[problema], marcas[problema], r, inicio)
                        feitas += 1
                        print(f'[{feitas}/{total}] {problema} | {nome} | {metodo}: {linha["status"]} | '
                              f'{linha["tempo_s"] or "-"} s | rodada {linha["rodada"] or "-"} | '
                              f'valor {linha["valor"] if linha["valor"] != "" else "-"}')
        except KeyboardInterrupt:
            print('Interrompido: o que já terminou está no .csv.')

    print(f'Concluído em {formatar_duracao(time.perf_counter() - inicio_total)}. CSV: {destino}')

if __name__ in {"__main__", "__mp_main__"}:
    if '--rodar-exec' in sys.argv:
        argumentos = sys.argv[sys.argv.index('--rodar-exec') + 1:]
        rodar_execucao_filha(argumentos[0], argumentos[1], argumentos[2], float(argumentos[3]), argumentos[4])
    elif '--rodar' in sys.argv:
        rodar_experimentos(sys.argv[sys.argv.index('--rodar') + 1:])
    else:
        iniciar_servidor_web(8080)
