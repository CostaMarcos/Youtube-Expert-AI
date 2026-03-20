"""
Ferramentas para integração com o YouTube.
Utiliza YouTube Data API v3, youtube-transcript-api e OpenAI Vision.
"""

import os
import re
import base64

import requests
from googleapiclient.discovery import build
from langchain_core.tools import tool


# ---------------------------------------------------------------------------
# Helpers internos (não são tools)
# ---------------------------------------------------------------------------

def _get_youtube_client():
    """Constrói e retorna o cliente autenticado da YouTube Data API v3."""
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key or api_key == "your_youtube_api_key_here":
        raise ValueError("YOUTUBE_API_KEY não configurada no .env")
    return build("youtube", "v3", developerKey=api_key)


def _resolve_channel_id(channel_id_or_handle: str) -> str:
    """
    Resolve @handle, URL completa ou ID direto (UCxxxxxx) em um channel_id canônico.
    """
    s = channel_id_or_handle.strip()

    # Extrai a partir de URLs do YouTube
    if "youtube.com" in s:
        m = re.search(r"/channel/(UC[\w-]+)", s)
        if m:
            return m.group(1)
        m = re.search(r"/@([\w.]+)", s)
        if m:
            s = "@" + m.group(1)
        else:
            m = re.search(r"(?:/c/|/user/)([\w.]+)", s)
            if m:
                s = m.group(1)

    # Já é um channel ID canônico
    if s.startswith("UC"):
        return s

    youtube = _get_youtube_client()

    # Handle com @ (ex: @MrBeast)
    if s.startswith("@"):
        handle = s[1:]
        resp = youtube.channels().list(part="id", forHandle=handle).execute()
    else:
        # Tenta como username legado
        resp = youtube.channels().list(part="id", forUsername=s).execute()

    items = resp.get("items", [])
    if not items:
        raise ValueError(f"Canal não encontrado: {channel_id_or_handle}")
    return items[0]["id"]


def _best_thumbnail_url(thumbnails: dict) -> str:
    """Retorna a URL da melhor resolução disponível nas thumbnails."""
    for quality in ("maxres", "high", "medium", "default"):
        if quality in thumbnails:
            return thumbnails[quality].get("url", "")
    return ""


# ---------------------------------------------------------------------------
# Tools de informações do canal
# ---------------------------------------------------------------------------

def get_channel_info(channel_id: str) -> dict:
    """
    Retorna informações detalhadas de um canal do YouTube: nome, descrição,
    imagem, banner, estatísticas e metadados.

    Args:
        channel_id: ID (UCxxxxxx), handle (@nome) ou URL do canal do YouTube.

    Returns:
        Dict com: channel_id, title, description, custom_url, published_at,
        country, thumbnail_url, banner_url, subscriber_count, view_count,
        video_count, keywords.
    """
    youtube = _get_youtube_client()
    resolved_id = _resolve_channel_id(channel_id)

    resp = youtube.channels().list(
        part="snippet,statistics,brandingSettings",
        id=resolved_id,
    ).execute()

    items = resp.get("items", [])
    if not items:
        raise ValueError(f"Canal não encontrado: {channel_id}")

    item = items[0]
    snippet = item.get("snippet", {})
    stats = item.get("statistics", {})
    branding = item.get("brandingSettings", {})
    channel_branding = branding.get("channel", {})
    image_branding = branding.get("image", {})

    return {
        "channel_id": resolved_id,
        "title": snippet.get("title", ""),
        "description": snippet.get("description", ""),
        "custom_url": snippet.get("customUrl", ""),
        "published_at": snippet.get("publishedAt", ""),
        "country": snippet.get("country", ""),
        "thumbnail_url": _best_thumbnail_url(snippet.get("thumbnails", {})),
        "banner_url": image_branding.get(
            "bannerExternalUrl",
            channel_branding.get("bannerExternalUrl", ""),
        ),
        "subscriber_count": int(stats.get("subscriberCount", 0)),
        "view_count": int(stats.get("viewCount", 0)),
        "video_count": int(stats.get("videoCount", 0)),
        "keywords": channel_branding.get("keywords", ""),
    }


# ---------------------------------------------------------------------------
# Tools do TitleAnalystAgent
# ---------------------------------------------------------------------------

@tool
def get_channel_videos(channel_id: str, max_results: int = 4) -> list[dict]:
    """
    Retorna lista de vídeos do canal com título, ID, data de publicação
    e contagem de visualizações.

    Args:
        channel_id: ID (UCxxxxxx), handle (@nome) ou URL do canal do YouTube.
        max_results: Número máximo de vídeos a retornar (padrão: 4).

    Returns:
        Lista de dicts com: video_id, title, published_at, view_count,
        like_count, comment_count, thumbnail_url.
    """
    youtube = _get_youtube_client()
    resolved_id = _resolve_channel_id(channel_id)

    # Obtém o playlist de uploads do canal
    ch_resp = youtube.channels().list(
        part="contentDetails", id=resolved_id
    ).execute()
    uploads_playlist = (
        ch_resp["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    )

    videos = []
    next_page_token = None

    while len(videos) < max_results:
        batch = min(50, max_results - len(videos))
        pl_resp = youtube.playlistItems().list(
            part="contentDetails",
            playlistId=uploads_playlist,
            maxResults=batch,
            pageToken=next_page_token,
        ).execute()

        video_ids = [
            item["contentDetails"]["videoId"] for item in pl_resp.get("items", [])
        ]
        if not video_ids:
            break

        stats_resp = youtube.videos().list(
            part="snippet,statistics",
            id=",".join(video_ids),
        ).execute()

        for item in stats_resp.get("items", []):
            snippet = item.get("snippet", {})
            stats = item.get("statistics", {})
            videos.append(
                {
                    "video_id": item["id"],
                    "title": snippet.get("title", ""),
                    "published_at": snippet.get("publishedAt", ""),
                    "view_count": int(stats.get("viewCount", 0)),
                    "like_count": int(stats.get("likeCount", 0)),
                    "comment_count": int(stats.get("commentCount", 0)),
                    "thumbnail_url": _best_thumbnail_url(
                        snippet.get("thumbnails", {})
                    ),
                }
            )

        next_page_token = pl_resp.get("nextPageToken")
        if not next_page_token:
            break

    return videos[:max_results]


@tool
def get_video_stats(video_ids: list[str]) -> list[dict]:
    """
    Retorna estatísticas detalhadas para uma lista de vídeos.

    Args:
        video_ids: Lista de IDs de vídeos do YouTube.

    Returns:
        Lista de dicts com: video_id, title, view_count, like_count,
        comment_count, duration, tags.
    """
    youtube = _get_youtube_client()
    results = []

    # A API aceita até 50 IDs por requisição
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i : i + 50]
        resp = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            id=",".join(batch),
        ).execute()

        for item in resp.get("items", []):
            snippet = item.get("snippet", {})
            stats = item.get("statistics", {})
            content = item.get("contentDetails", {})
            results.append(
                {
                    "video_id": item["id"],
                    "title": snippet.get("title", ""),
                    "view_count": int(stats.get("viewCount", 0)),
                    "like_count": int(stats.get("likeCount", 0)),
                    "comment_count": int(stats.get("commentCount", 0)),
                    "duration": content.get("duration", ""),
                    "tags": snippet.get("tags", []),
                }
            )

    return results


# ---------------------------------------------------------------------------
# Tools do ThumbnailAnalystAgent
# ---------------------------------------------------------------------------

@tool
def download_thumbnail(thumbnail_url: str) -> str:
    """
    Faz download da thumbnail e retorna a imagem codificada em base64.

    Args:
        thumbnail_url: URL da thumbnail do YouTube.

    Returns:
        String base64 da imagem (formato data URI: data:image/jpeg;base64,...).
    """
    resp = requests.get(thumbnail_url, timeout=10)
    resp.raise_for_status()
    content_type = resp.headers.get("Content-Type", "image/jpeg").split(";")[0]
    b64 = base64.b64encode(resp.content).decode("utf-8")
    return f"data:{content_type};base64,{b64}"


@tool
def analyze_thumbnail_visual(thumbnail_url: str) -> dict:
    """
    Analisa características visuais de uma thumbnail usando OpenAI Vision,
    identificando cores, rostos, texto, objetos, composição e estilo.

    Args:
        thumbnail_url: URL pública da thumbnail do YouTube.

    Returns:
        Dict com: description (análise detalhada), thumbnail_url.
        A descrição inclui: cores dominantes, presença de rosto/expressão,
        texto sobreposto, objetos detectados, composição, brilho, contraste
        e tags de estilo.
    """
    import openai

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        raise ValueError("OPENAI_API_KEY não configurada no .env")

    client = openai.OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Analise esta thumbnail do YouTube e descreva detalhadamente: "
                            "1) Cores dominantes; "
                            "2) Presença de rosto humano e expressão facial; "
                            "3) Texto sobreposto (quantidade, posição, legibilidade); "
                            "4) Objetos e elementos principais; "
                            "5) Composição visual (regra dos terços, foco, enquadramento); "
                            "6) Nível de brilho e contraste; "
                            "7) Tags de estilo (minimalista, busy, colorido, dramático, etc.). "
                            "Responda em português."
                        ),
                    },
                    {"type": "image_url", "image_url": {"url": thumbnail_url}},
                ],
            }
        ],
        max_tokens=600,
    )

    return {
        "description": response.choices[0].message.content,
        "thumbnail_url": thumbnail_url,
    }


# ---------------------------------------------------------------------------
# Tools do CommentsAnalystAgent
# ---------------------------------------------------------------------------

@tool
def get_video_comments(video_id: str, max_results: int = 100) -> list[dict]:
    """
    Retorna os comentários mais relevantes de um vídeo do YouTube.

    Args:
        video_id: ID do vídeo do YouTube.
        max_results: Número máximo de comentários a retornar (padrão: 100).

    Returns:
        Lista de dicts com: comment_id, text, author, like_count,
        published_at, reply_count.
    """
    youtube = _get_youtube_client()
    comments = []
    next_page_token = None

    while len(comments) < max_results:
        batch = min(100, max_results - len(comments))
        try:
            resp = youtube.commentThreads().list(
                part="snippet",
                videoId=video_id,
                maxResults=batch,
                order="relevance",
                pageToken=next_page_token,
            ).execute()
        except Exception as e:
            # Comentários podem estar desativados no vídeo
            if "disabled" in str(e).lower() or "403" in str(e):
                break
            raise

        for item in resp.get("items", []):
            top = item["snippet"]["topLevelComment"]["snippet"]
            comments.append(
                {
                    "comment_id": item["id"],
                    "text": top.get("textDisplay", ""),
                    "author": top.get("authorDisplayName", ""),
                    "like_count": top.get("likeCount", 0),
                    "published_at": top.get("publishedAt", ""),
                    "reply_count": item["snippet"].get("totalReplyCount", 0),
                }
            )

        next_page_token = resp.get("nextPageToken")
        if not next_page_token:
            break

    return comments[:max_results]


# ---------------------------------------------------------------------------
# Tools do TranscriptAnalystAgent
# ---------------------------------------------------------------------------

@tool
def get_video_transcript(video_id: str, language: str = "pt") -> str:
    """
    Extrai a transcrição/legenda completa de um vídeo do YouTube.

    Args:
        video_id: ID do vídeo do YouTube.
        language: Código do idioma preferencial (ex: 'pt', 'en'). Faz fallback
                  automático para outros idiomas disponíveis.

    Returns:
        Texto completo da transcrição do vídeo como uma única string.
        Retorna mensagem de erro se a transcrição não estiver disponível.
    """
    from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound

    try:
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

        # Tenta o idioma solicitado primeiro, depois qualquer disponível
        try:
            transcript = transcript_list.find_transcript([language])
        except NoTranscriptFound:
            transcript = transcript_list.find_transcript(["pt", "en", "es"])

        entries = transcript.fetch()
        return " ".join(entry.get("text", "") for entry in entries)

    except Exception as e:
        return f"[Transcrição não disponível para o vídeo {video_id}: {e}]"
