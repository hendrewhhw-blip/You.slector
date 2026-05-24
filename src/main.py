import gspread
from google.oauth2.service_account import Credentials
from gspread.utils import rowcol_to_a1
import requests
import tkinter as tk
from tkinter.scrolledtext import ScrolledText
import webbrowser
import sys
import os
import re
import traceback
from collections import Counter
from tqdm import tqdm
import time

# ===================== CONFIGURAÇÕES =====================

YOUTUBE_API_KEY = 'AIzaSyDUY5Lmj_CONfi7aqa8YVYQAEna9pigD4E'  # <- substitua pela sua chave

CAMINHO_PALAVRAS_PROIBIDAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'palavras_proibidas.txt')

# =========================================================

class Redirecionar_Texto_Para_Terminal:
    def __init__(self, widget, tag='stdout'):
        self.widget = widget
        self.tag = tag

    def write(self, msg):
        self.widget.configure(state="normal")
        self.widget.insert("end", msg, (self.tag,))
        self.widget.see("end")
        self.widget.configure(state="disabled")

    def flush(self):
        pass


if getattr(sys, 'frozen', False):
    pasta_base = sys._MEIPASS
else:
    pasta_base = os.path.dirname(os.path.abspath(__file__))

caminho_credencial = os.path.join(pasta_base, "TV_EEP.json")


def carregar_palavras_proibidas():
    try:
        with open(CAMINHO_PALAVRAS_PROIBIDAS, 'r', encoding='utf-8') as f:
            palavras = [linha.strip().lower() for linha in f if linha.strip()]
        print(f'✅ {len(palavras)} palavras proibidas carregadas.\n')
        return palavras
    except FileNotFoundError:
        print(f'⚠️ Arquivo de palavras proibidas não encontrado em: {CAMINHO_PALAVRAS_PROIBIDAS}\n')
        return []
    except Exception as e:
        print(f'⚠️ Erro ao carregar palavras proibidas: {e}\n')
        return []


def extrair_video_id(url):
    id_url = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11})", url)
    return id_url.group(1) if id_url else None


def buscar_titulo_youtube(video_id):
    try:
        url = (
            f'https://www.googleapis.com/youtube/v3/videos'
            f'?part=snippet&id={video_id}&key={YOUTUBE_API_KEY}'
        )
        resposta = requests.get(url, timeout=10)
        dados = resposta.json()
        items = dados.get('items', [])
        if items:
            return items[0]['snippet']['title']
        return None
    except Exception as e:
        print(f'⚠️ Erro ao buscar título do vídeo {video_id}: {e}\n')
        return None


def titulo_tem_palavra_proibida(titulo, palavras_proibidas):
    titulo_lower = titulo.lower()
    for palavra in palavras_proibidas:
        if palavra in titulo_lower:
            return palavra
    return None


def RECEBER_PLAYLIST():
    try:
        PLAYLIST_RECEBIDA = FAZER_PLAYLIST_DO_DIA()
        if not PLAYLIST_RECEBIDA:
            print('Falha ao gerar a playlist.\n')
            return
        if sys.platform.startswith('win'):
            janela.after(0, lambda: os.startfile(PLAYLIST_RECEBIDA))
        else:
            janela.after(0, lambda: webbrowser.open(PLAYLIST_RECEBIDA, new=2))
    except Exception as e:
        print(f'Falha ao abrir no navegador: {e}\n')
        print(traceback.format_exc())


def FAZER_PLAYLIST_DO_DIA():

    SCOPES = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
        "https://www.googleapis.com/auth/script.external_request"
    ]

    try:
        credencial = Credentials.from_service_account_file(caminho_credencial, scopes=SCOPES)
    except Exception as e:
        print(f'Erro ao carregar credenciais: {e}\n')
        print(traceback.format_exc())
        return None

    try:
        USUARIO = gspread.authorize(credencial)
    except Exception as e:
        print(f'Erro na autorização do gspread: {e}\n')
        print(traceback.format_exc())
        return None

    try:
        ABRIR_PLANILHA = USUARIO.open('Planilha TV EEP')
    except Exception as e:
        print(f'Erro ao abrir a planilha: {e}\n')
        print(traceback.format_exc())
        return None

    try:
        ABA_DA_PLANILHA = ABRIR_PLANILHA.worksheet('Respostas ao formulário 1')
    except Exception as e:
        print(f'Erro ao abrir a aba da planilha: {e}\n')
        print(traceback.format_exc())
        return None

    try:
        COLETAR_DADOS_DOS_LINKS = ABA_DA_PLANILHA.col_values(2)
    except Exception as e:
        print(f'Erro ao ler a coluna de links: {e}\n')
        print(traceback.format_exc())
        return None
    ARTE_ASCII = """
          ▓▓▒▒▒▒▒▒▒▒▒▒            
       ▓▓▒▒▒▒▓    ▓▒▒▒▒▒▒▒        
     ▒▒▓▓              ▒▒▒▓       
    ▓▓▒▒▒▓▓▓▓▓▓▓▓▓▓▓▓▓▓ ▓▓▒▒▒     
  ▓▓▓▒▒▒▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▒▒     
 ▓▓▒▒▒▒▒▓▓▒▓▓▓▓▓▓▓▓▓▓▓▓▓▓▒▓▓▒▒▓   
▓▓▒▒▒▒▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▒▓▓▒▒▓  
▓▒▒▒▒▓▓▓▒▓▓▓▓▓▓▓▓▓▓▓▒▒▓▓▓▓▓▒▓▓▒▒▓ 
 ▒▒▓▓▓▓▒▓▓▓▓▓▒▓▓▓▓▓▒▓▓▒▓▓▓▓▒▓▓▓▒▓▓
 ▓▓▓▓▒▓▓▓▓▓▓▓▒▒▒▓▓▓▒▒▒▒▓▓▓▓▓▒▓▓▓▓▓   8888888b.   .d8888b.
▓▓▓▓▓▓▓▓▒▒▒▓▓▓▒▒▒▓▓▓▒▒▒▓▓▓▓▓▓▓▓▓▓▓   888  "Y88b d88P  Y88b
▓▓▓▓▓▓▓▓▒▓▓▓▒▓▓▓▒▓▓▓▓▓▓▓▓▓▒▒▓▓▓▓▓▓   888    888 Y88b.
▓▓▓▓▓▓▓▓▒▓▓▓▓▓▓▓▓▓▓▓▓▓▒▓▓▓▓▓▓▓▓▓     888    888  "Y888b.
 ▓▓  ▓▓▓▓▒▒▒▒▒▒▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▒▒     888    888     "Y88b.
      ▓▓▓▒▒▒▒▒▓▓▓▒▒▒▓▓▓▓▓▓▓▓▓▓▓▒▒▒   888    888       "888
        ▓▒▒▓▒▓▓▓▒▒▒▒▒▓▓▓▓▓▓▓▓▒▒▒▒▒   888  .d88P Y88b  d88P
        ▒▒▒▓▓▓▓▒▒▒▒▒▒▓▓▓▓▓▒▒▒▒▒▒▒▒   8888888P"   "Y8888P"
        ▒▒▒▒▒▒▒▒▒▒▒▒▒     ▒▒▒▒▒▒▒▒ 
         ▒▒▒▒▒▒▒▒▒▒▒                
          ▒▒▒▒▒▒▒▒ 
"""
    print(ARTE_ASCII)
    #  ── Contar links mais enviados ──
    contagem_links = Counter(
        coluna for coluna in COLETAR_DADOS_DOS_LINKS
        if coluna and ('youtube.com' in coluna or 'youtu.be' in coluna)
    )

    if not contagem_links:
        print('Nenhum link do YouTube encontrado na planilha.\n')
        return None

    # ── Carregar palavras proibidas ──
    palavras_proibidas = carregar_palavras_proibidas()

    # ── Filtrar por título e montar lista final ──
    print('🔍 Verificando títulos dos vídeos...\n')

    links_de_musica_do_youtube = []

    for link, votos in contagem_links.most_common():
        if len(links_de_musica_do_youtube) == 15:
            break

        video_id = extrair_video_id(link)
        if not video_id:
            print(f'⚠️ ID inválido ignorado: {link}\n')
            continue

        titulo = buscar_titulo_youtube(video_id)
        if not titulo:
            print(f'⚠️ Não foi possível obter o título de: {link} — ignorado.\n')
            continue

        palavra_encontrada = titulo_tem_palavra_proibida(titulo, palavras_proibidas)
        if palavra_encontrada:
            print(f'🚫 Removido: "{titulo}" — contém palavra proibida: "{palavra_encontrada}"\n')
            continue

        links_de_musica_do_youtube.append((link, titulo, votos))

    if not links_de_musica_do_youtube:
        print('Nenhum link válido após filtragem.\n')
        return None

    print(f'\n🎵 {len(links_de_musica_do_youtube)} videos selecionadas (mais enviados):\n')
    for i, (link, titulo, votos) in enumerate(links_de_musica_do_youtube, start=1):
        print(f'{i}: {titulo} ({votos} envio{"s" if votos > 1 else ""})\n   {link}\n')

    # ── Montar playlist ──
    ids_dos_videos = [extrair_video_id(link) for link, _, _ in links_de_musica_do_youtube]
    ids_dos_videos = [vid for vid in ids_dos_videos if vid]

    PLAYLIST = 'https://www.youtube.com/watch_videos?video_ids=' + ','.join(ids_dos_videos)
    print(f'Entre Nesse Link Para Usar A Playlist Criada: {PLAYLIST}\n')

    # ── Limpar planilha ──
    NUMERO_DE_COLUNAS = len(ABA_DA_PLANILHA.row_values(1))
    INTERVALO = f'A2:{rowcol_to_a1(1000, NUMERO_DE_COLUNAS)}'

    try:
        ABA_DA_PLANILHA.batch_clear([INTERVALO])
    except Exception as e:
        print(f'Falha ao limpar o intervalo na planilha: {e}\n')

    # ── Chamar WebApp ──
    URL_DO_WEBAPP = 'https://script.google.com/macros/s/AKfycbwF-jyNE2ay55BpXdMPE4dLY3r67Of8J47Q1jvoGPIMR-ZAQoAH_xhhui_X5UYjt0P4_Q/exec'

    try:
        RESPOSTA = requests.get(URL_DO_WEBAPP, timeout=10)
        if RESPOSTA.status_code == 200:
            print("WebApp Chamado com sucesso!\n")
        else:
            print(f"Webapp retounou{RESPOSTA.status_code}\n")
    except Exception as e:
        print(f'Falha ao chamar o WebApp: {e}\n')

    return PLAYLIST


# ── Interface ──

janela = tk.Tk()
janela.title('Playlist De Musicas Do Dia')
janela.resizable(False, False)
janela.configure(bg='#CE8FFF')

tk.Button(janela, text='Aperte Para Recebe A Playlist De Hoje', command=RECEBER_PLAYLIST,bg='#E522D7').pack()

texto_terminal = ScrolledText(janela, height=15, width=80, state='disabled',bg='#822F99',fg='#D3A9DE')
texto_terminal.pack(fill='both', expand=True)

sys.stdout = Redirecionar_Texto_Para_Terminal(texto_terminal, 'stdout')
sys.stderr = Redirecionar_Texto_Para_Terminal(texto_terminal, 'stderr')

tk.Label(janela, text='Creditos: Agrupamento DS\nPedro Lucas\nHendrew Willian',bg='#B681DB').pack()
tk.Label(janela, text='Otimização do código: Agrupamento DS\nHendrew Willian',bg='#B681DB').pack()

janela.mainloop()
