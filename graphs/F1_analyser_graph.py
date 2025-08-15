from langgraph.graph import StateGraph, END, START
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from utils.state import F1AgentState
from src.agent import analyse_telemtry_agent, sentiment_analysis, classify_query, routing_function_classify_query,routing_function_qa_node ,general_qa_node, generate_sub_queries
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

graph = StateGraph(F1AgentState)

graph.add_node("classify_query", classify_query)
graph.add_node("sentiment_analysis", sentiment_analysis)
graph.add_node("analyse_telemetry",analyse_telemtry_agent)
graph.add_node("general_qa_node", general_qa_node)
graph.add_node("generate_sub_queries", generate_sub_queries)

graph.add_edge(START, "generate_sub_queries")
graph.add_edge("generate_sub_queries", "classify_query")
graph.add_conditional_edges(
    "classify_query",
    routing_function_classify_query,
    {
        "sentiment_analysis": "sentiment_analysis",
        "general_qa_node": "general_qa_node",
    }
)

graph.add_conditional_edges(
    "general_qa_node",
    routing_function_qa_node,
    {
        "sentiment_analysis": "sentiment_analysis",
        END : END
    }
)

graph.add_edge("sentiment_analysis", "analyse_telemetry")
graph.add_edge("analyse_telemetry", END)

checkpointer = InMemorySaver()
f1_agent_graph = graph.compile(checkpointer=checkpointer)

#Save Mermaid PNG to a file
png_bytes = f1_agent_graph.get_graph().draw_mermaid_png()
with open("graph.png", "wb") as f:
    f.write(png_bytes)

config = {"configurable": {"thread_id": "2"}}
# input = {"messages": ["Hi i am planning to visit beaches in india, can you help me with that?"]}
# # for step in app_planner.stream(input, config=config):
# #     print(step)
# output = app_planner.invoke(input,config=config)
# print(output['__interrupt__'])
# resume_command = Command(resume="Tell me more about goa")
# result = app_planner.invoke(resume_command, config=config)
# print("RESULT AFTER INTERRUPT \n")
# print('\n')
# print(result)
input = {"user_input": "get me info about the 2024 China GP Race lap 4 for Norris", 'messages':[]}
# # input = {"user_input": "Hi", 'messages':[]}
output = f1_agent_graph.invoke(input,config=config)
# print(output)
# for message in output["messages"]:
#     if isinstance(message, HumanMessage):
#         print(f"👤 USER: {message.content}")
#     elif isinstance(message, AIMessage):
#         print(f"🤖 BOT: {message.content}")

