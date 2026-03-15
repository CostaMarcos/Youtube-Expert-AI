"""
Utilitário para executar tool calls retornadas pelo LLM e produzir ToolMessages.
Usado pelo loop ReAct de cada agent para fechar o ciclo LLM → tool → LLM.
"""

import json
from typing import Any

from langchain_core.messages import ToolMessage
from langchain_core.tools import BaseTool


def build_tools_map(tools: list[BaseTool]) -> dict[str, BaseTool]:
    """Cria um dict {nome_da_tool: tool_object} a partir de uma lista de tools."""
    return {t.name: t for t in tools}


def execute_tool_calls(response, tools_map: dict[str, BaseTool]) -> list[ToolMessage]:
    """
    Executa todas as tool_calls presentes em uma resposta do LLM e retorna
    uma lista de ToolMessages com os resultados.

    Args:
        response: Mensagem AIMessage com tool_calls.
        tools_map: Dicionário {nome: tool} retornado por build_tools_map.

    Returns:
        Lista de ToolMessages prontos para serem adicionados à conversa.
    """
    tool_messages = []

    for tc in response.tool_calls:
        tool_name = tc["name"]
        tool_args = tc["args"]
        tool_call_id = tc["id"]

        if tool_name in tools_map:
            try:
                result: Any = tools_map[tool_name].invoke(tool_args)
                content = json.dumps(result, ensure_ascii=False, default=str)
            except Exception as exc:
                content = f"[Erro ao executar {tool_name}: {exc}]"
        else:
            content = f"[Tool não encontrada: {tool_name}]"

        tool_messages.append(
            ToolMessage(content=content, tool_call_id=tool_call_id)
        )

    return tool_messages


def run_agent_loop(
    llm_with_tools,
    messages: list,
    tools_map: dict[str, BaseTool],
    max_iterations: int = 10,
):
    """
    Executa o loop ReAct: LLM invoca tools → resultados alimentam o LLM → repete
    até que o LLM pare de fazer tool calls ou o limite de iterações seja atingido.

    Args:
        llm_with_tools: LLM com tools vinculadas via bind_tools.
        messages: Lista de mensagens iniciais (SystemMessage + HumanMessage).
        tools_map: Dicionário {nome: tool} para execução das tool calls.
        max_iterations: Número máximo de rodadas para evitar loops infinitos.

    Returns:
        Tupla (final_response, all_new_messages) onde:
        - final_response: Última AIMessage retornada pelo LLM.
        - all_new_messages: Todas as mensagens geradas durante o loop
          (AIMessages + ToolMessages), sem incluir as mensagens iniciais.
    """
    all_new_messages = []

    for _ in range(max_iterations):
        response = llm_with_tools.invoke(messages)
        messages.append(response)
        all_new_messages.append(response)

        # Sem tool calls → LLM terminou de raciocinar
        if not getattr(response, "tool_calls", None):
            break

        tool_messages = execute_tool_calls(response, tools_map)
        messages.extend(tool_messages)
        all_new_messages.extend(tool_messages)

    return response, all_new_messages
