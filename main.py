"""
Entry point principal para análise de canal do YouTube.

Uso:
    python main.py --channel UCxxxxxxxxxxxxxxxxxxxxxx
    python main.py --channel https://youtube.com/@nomedocanal
"""

import argparse
import os
import sys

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
        "final_insights": {},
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
        ("synthesizer",       "🧠 Síntese Final"),
    ]

    for key, heading in sections:
        analysis = result.get(key, {})
        lines.append(f"## {heading}\n")
        content = analysis
        lines.append(content if content else "_Análise não disponível._")
        lines.append("\n---\n")

    lines.append("## 🚀 Insumos para o Próximo Vídeo\n")
    final = result.get("final_insights", {}).get("raw_response", "").strip()
    lines.append(final if final else "_Síntese não disponível._")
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
    # Extrai o nome do canal da URL (ex: @GutoGalego) ou usa o ID diretamente
    safe_name = channel_id.rstrip("/").split("/")[-1].lstrip("@") or "canal_youtube"
    file_output = f"analise_{safe_name}.md"

    with open(f"outputs/{file_output}", "w", encoding="utf-8") as f:
        f.write(build_markdown_report(result))
    print(f"\n💾 Resultado salvo em: outputs/{file_output}")


if __name__ == "__main__":
    main()
