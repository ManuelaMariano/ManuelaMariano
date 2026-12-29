"""Gera as imagens do perfil a partir dos repositórios públicos.

Uso no GitHub Actions:  python scripts/gerar_svgs.py
Uso com clones locais:  python scripts/gerar_svgs.py --local /pasta/com/repositorios
Usa apenas a biblioteca padrão do Python.
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import tempfile
import urllib.request
from html import escape

USUARIO = 'ManuelaMariano'
AUTORA = 'Manuela'  # commits de colegas e de robôs não entram na contagem
SAIDA = pathlib.Path(__file__).resolve().parent.parent / 'assets'
MESES = 'jan fev mar abr mai jun jul ago set out nov dez'.split()
FONTE = "font-family=\"'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif\""
PRETO, PAINEL, ROXO, LILAS, CLARO, CINZA = '#0B0712', '#171022', '#A855F7', '#D8B4FE', '#F5EFFF', '#B3A6C6'

STACK = [
    ('Uso nos meus projetos', ['Python', 'Flask', 'Jinja', 'MySQL', 'HTML', 'CSS', 'JavaScript', 'Bootstrap', 'Git']),
    ('No FlowFix, com a plataforma Lovable', ['React', 'TypeScript', 'Supabase', 'Tailwind CSS']),
    ('No dia a dia do e-commerce', ['Tray', 'Ideris', 'Marketplaces', 'Photoshop', 'Canva']),
]


def texto(x, y, conteudo, tamanho, cor=CLARO, peso=400, extra=''):
    return f'<text x="{x}" y="{y}" font-size="{tamanho}" fill="{cor}" font-weight="{peso}" {FONTE} {extra}>{escape(str(conteudo))}</text>'


def svg(largura, altura, titulo, corpo):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {largura} {altura}" width="{largura}" height="{altura}" '
            f'role="img" aria-label="{escape(titulo)}"><title>{escape(titulo)}</title>'
            f'<rect width="{largura}" height="{altura}" rx="18" fill="{PRETO}"/>{corpo}</svg>')


def cabecalho():
    # O desenho é um grafo de commits: ramos que saem da linha principal e voltam para ela.
    ramos = (
        '<g fill="none" stroke-width="5" stroke-linecap="round">'
        '<path d="M560 252H900" stroke="#6B21A8"/>'
        '<path d="M600 252C640 252 640 190 680 190H760C800 190 800 252 840 252" stroke="#A855F7"/>'
        '<path d="M680 190C715 190 715 118 750 118H900" stroke="#D8B4FE"/></g>')
    pontos = ''.join(f'<circle cx="{x}" cy="{y}" r="9" fill="{PRETO}" stroke="{c}" stroke-width="5"/>' for x, y, c in [
        (600, 252, '#6B21A8'), (840, 252, '#6B21A8'), (680, 190, ROXO), (760, 190, ROXO), (750, 118, LILAS), (830, 118, LILAS)])
    corpo = ramos + pontos + texto(48, 104, 'Manuela', 66, CLARO, 700) + texto(48, 172, 'Mariano', 66, ROXO, 700)
    corpo += texto(50, 222, 'Do cadastro do produto ao código', 23, LILAS) + texto(50, 253, 'que organiza a operação.', 23, LILAS)
    return svg(900, 300, 'Manuela Mariano. Do cadastro do produto ao código que organiza a operação.', corpo)


def stack():
    corpo, y = '', 46
    for grupo, itens in STACK:
        corpo += texto(36, y, grupo, 19, LILAS, 600)
        x, y = 36, y + 18
        for item in itens:
            largura = round(len(item) * 10.6 + 34)
            if x + largura > 864:
                x, y = 36, y + 52
            corpo += f'<rect x="{x}" y="{y}" width="{largura}" height="40" rx="10" fill="{PAINEL}" stroke="#6B21A8"/>'
            corpo += texto(x + largura / 2, y + 26, item, 18, CLARO, 500, 'text-anchor="middle"')
            x += largura + 10
        y += 84
    return svg(900, y - 22, 'Tecnologias: ' + '; '.join(f'{g}: {", ".join(i)}' for g, i in STACK), corpo)


def git(pasta, *args):
    return subprocess.run(['git', '-C', str(pasta), *args], capture_output=True, text=True, check=True).stdout.split()


def ler_repositorio(nome, pasta):
    todas = sorted(git(pasta, 'log', '--no-merges', '--format=%as'))
    # O primeiro commit de projetos Lovable é um modelo com data antiga
    datas = sorted(git(pasta, 'log', '--no-merges', '--invert-grep', '--grep=template', '-i', '--format=%as')) or todas
    minhas = git(pasta, 'log', '--no-merges', f'--author={AUTORA}', '--format=%as')
    return {'nome': nome, 'inicio': datas[0], 'fim': datas[-1], 'minhas': minhas}


def api(caminho):
    pedido = urllib.request.Request('https://api.github.com' + caminho, headers={'Accept': 'application/vnd.github+json'})
    if os.getenv('GITHUB_TOKEN'):
        pedido.add_header('Authorization', 'Bearer ' + os.environ['GITHUB_TOKEN'])
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        return json.load(resposta)


def coletar(local):
    if local:
        pastas = [p for p in sorted(pathlib.Path(local).iterdir()) if (p / '.git').exists() and p.name != USUARIO]
        return [ler_repositorio(p.name, p) for p in pastas]
    repos = [r for r in api(f'/users/{USUARIO}/repos?per_page=100&type=owner')
             if not r['fork'] and not r['private'] and r['name'] != USUARIO and r['size'] > 0]
    dados = []
    with tempfile.TemporaryDirectory() as tmp:
        for r in repos:
            destino = pathlib.Path(tmp) / r['name']
            subprocess.run(['git', 'clone', '--quiet', '--bare', r['clone_url'], str(destino)], check=True)
            dados.append(ler_repositorio(r['name'], destino))
    return dados


def trajetoria(repos, hoje):
    commits = [d for r in repos for d in r['minhas']]
    numeros = [(len(repos), 'repositórios públicos'), (len(commits), 'commits de minha autoria'),
               (len({d[:7] for d in commits}), 'meses com commits')]
    corpo = ''
    for i, (valor, rotulo) in enumerate(numeros):
        x = 36 + i * 284
        corpo += texto(x, 72, valor, 50, ROXO, 700) + texto(x, 100, rotulo, 18, CINZA)
    # Linha do tempo: os últimos 10 meses, uma linha por projeto, do primeiro ao último commit
    janela = 10
    indice = lambda ano, mes: ano * 12 + mes - 1
    ultimo = indice(hoje.year, hoje.month)
    primeiro = ultimo - janela + 1
    x0, x1, topo, passo = 270, 864, 168, 38
    coluna = (x1 - x0) / janela

    def posicao(data):
        a, m, d = map(int, data.split('-'))
        return x0 + max(0, indice(a, m) - primeiro + (d - 1) / 31) * coluna

    visiveis = sorted((r for r in repos if posicao(r['fim']) > x0), key=lambda r: r['inicio'])
    base = topo + len(visiveis) * passo
    for i in range(janela):
        x = x0 + i * coluna
        corpo += f'<path d="M{x:.0f} {topo - 14}V{base - 8}" stroke="#2A1D3D"/>'
        corpo += texto(f'{x + coluna / 2:.0f}', topo - 22, MESES[(primeiro + i) % 12], 16, CINZA, 400, 'text-anchor="middle"')
    for i, r in enumerate(visiveis):
        y = topo + i * passo
        a, b = posicao(r['inicio']), posicao(r['fim'])
        corpo += texto(36, y + 15, r['nome'], 18, CLARO, 500)
        corpo += f'<rect x="{a:.0f}" y="{y}" width="{max(16, b - a):.0f}" height="18" rx="9" fill="{ROXO}"/>'
    corpo += texto(36, base + 24, f'Do primeiro ao último commit de cada projeto. Atualizado em {hoje:%d/%m/%Y}.', 16, CINZA)
    resumo = ', '.join(f'{v} {t}' for v, t in numeros)
    return svg(900, base + 48, f'Trajetória no GitHub: {resumo}.', corpo)


if __name__ == '__main__':
    opcoes = argparse.ArgumentParser()
    opcoes.add_argument('--local')
    local = opcoes.parse_args().local
    SAIDA.mkdir(exist_ok=True)
    fuso = dt.timezone(dt.timedelta(hours=-3))
    paginas = {'cabecalho': cabecalho(), 'stack': stack(), 'trajetoria': trajetoria(coletar(local), dt.datetime.now(fuso).date())}
    for nome, conteudo in paginas.items():
        (SAIDA / f'{nome}.svg').write_text(conteudo, encoding='utf-8')
        print('ok', nome)
