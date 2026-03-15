"""
Entry point principal para análise de canal do YouTube.

Uso:
    python main.py --channel UCxxxxxxxxxxxxxxxxxxxxxx
    python main.py --channel https://youtube.com/@nomedocanal
    python main.py --channel @nomedocanal --output minha_analise
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()


def get_llm():
    """Inicializa e retorna o modelo de linguagem."""
    from langchain_openai import ChatOpenAI

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        print("❌ Configure OPENAI_API_KEY no arquivo .env")
        sys.exit(1)

    return ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.2,
        api_key=api_key,
    )


def run_analysis(channel_id: str, verbose: bool = False) -> dict:
    """
    Executa o pipeline completo de análise do canal.

    Args:
        channel_id: ID ou URL do canal do YouTube.
        verbose: Se True, exibe o estado intermediário de cada agent.

    Returns:
        Dicionário com os insights finais.
    """
    from graph.workflow import build_graph

    print(f"\n🔍 Iniciando análise do canal: {channel_id}")
    print("=" * 60)

    llm = get_llm()
    graph = build_graph(llm)

    initial_state = {
        "channel_id": channel_id,
        "videos_data": [],
        "title_analyst": {},
        "thumbnail_analyst": {},
        "comments_analyst": {},
        "transcript_analyst": {},
        "synthesizer": {},
        "messages": [],
        "error": None,
    }

    if verbose:
        # Modo verbose: exibe cada etapa do grafo
        for step in graph.stream(initial_state):
            node_name = list(step.keys())[0]
            print(f"\n▶ Agent concluído: {node_name}")
            if node_name != "__end__":
                node_output = step[node_name]
                if isinstance(node_output, dict) and node_output.get("messages"):
                    last_msg = node_output["messages"][-1]
                    print(f"  → {str(last_msg.content)}...")
                    initial_state[node_name] = last_msg.content
        result = step.get("__end__", initial_state)
    else:
        result = graph.invoke(initial_state)

    return result


def build_json_output(result: dict) -> dict:
    """
    Constrói o payload JSON estruturado a partir do resultado da análise.
    Este arquivo é destinado ao consumo por agents futuros (ex: gerador de títulos).
    """
    final_insights = result.get("synthesizer", {})
    
    if final_insights:
        final_insights = json.loads(final_insights)

    return {
        "channel_id": result.get("channel_id", "N/A"),
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "schema_version": "1.0",
        "title_patterns": final_insights.get("title_patterns", {}),
        "thumbnail_patterns": final_insights.get("thumbnail_patterns", {}),
        "audience_analysis": final_insights.get("audience_analysis", {}),
        "content_structure": final_insights.get("content_structure", {}),
        "next_video_recommendations": final_insights.get("next_video_recommendations", {}),
    }


def build_markdown_report(result: dict) -> str:
    """Constrói um relatório completo em Markdown a partir do resultado da análise."""
    channel_id = result.get("channel_id", "N/A")
    lines = [
        f"# Análise de Canal YouTube: `{channel_id}`\n",
    ]

    sections = [
        ("title_analyst",     "🔤 Análise de Títulos"),
        ("thumbnail_analyst", "🖼️ Análise de Thumbnails"),
        ("comments_analyst",  "💬 Análise de Comentários"),
        ("transcript_analyst","📄 Análise de Transcrições"),
        ("final_insights",    "🚀 Insumos para o Próximo Vídeo"),
    ]

    for key, heading in sections:
        analysis = result.get(key, {})
        lines.append(f"## {heading}\n")
        content = analysis
        lines.append(content if content else "_Análise não disponível._")
        lines.append("\n---\n")

    lines.append("## 🚀 Insumos para o Próximo Vídeo\n")
    lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Analisa um canal do YouTube e gera insumos para criação de novos vídeos."
    )
    parser.add_argument(
        "--channel",
        required=True,
        help="ID ou URL do canal do YouTube (ex: UCxxxxxx ou @nomedocanal)",
    )

    args = parser.parse_args()

    result = run_analysis(channel_id=args.channel, verbose=True)

    channel_id = result.get("channel_id", "canal_youtube")
    safe_name = channel_id.rstrip("/").split("/")[-1].lstrip("@") or "canal_youtube"
    base_name = f"analise_{safe_name}"

    os.makedirs("outputs", exist_ok=True)

    # Arquivo de relatório humano (Markdown)
    md_path = f"outputs/{base_name}.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(build_markdown_report(result))
    print(f"📄 Relatório salvo em:  {md_path}")

    # Arquivo estruturado para agents (JSON)
    json_path = f"outputs/{base_name}_analysis.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(build_json_output(result), f, ensure_ascii=False, indent=2)
    print(f"🗂️  Dados estruturados: {json_path}")


if __name__ == "__main__":
    main()
