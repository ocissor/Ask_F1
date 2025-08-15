from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, SystemMessage
from langchain_core.tools import tool
from langchain_core.output_parsers import StrOutputParser
from langchain.load import dumps, loads
from langchain_google_genai import ChatGoogleGenerativeAI
from urllib.request import urlopen
from urllib.parse import urlencode
import json
import pandas as pd
import os 
import plotly.express as px
from datetime import datetime, timedelta
from utils.state import F1AgentState
from rapidfuzz import process
from langgraph.graph import END
from typing import Optional, TypedDict, Annotated, Sequence, List 
from config.defualt_values import SESSION_MAPPING, f1_number_to_driver_2025, f1_driver_numbers_2025
from utils.pydantic_models import InputToStructuredOutput, AnalysisOutput, ClassifyQuery
from utils.agent_functions import get_lap_data, get_car_data, analyse_telemetry
from utils.state import CompleteQuery, F1DataQuery
load_dotenv()

DeepSeek_API = os.getenv("DEEPSEEK_API")
Gemini_api_key = os.getenv("GEMINI_API_KEY")

# Session name mapping for user convenience

def generate_sub_queries(state: F1AgentState) -> F1AgentState:
    """
    Generate sub-queries based on the user input.
    This function is used to break down complex queries into simpler sub-queries.
    """
    past_messages = state['messages']
    current_input = state['user_input']
    system_message = SystemMessage(content = """
    You are an expert Formula 1 analyst. split the user request into multiple standalone queries.
    Each standalone query should be clear, concise, and focused on a specific aspect of the original query.
    Provide the standalone queries in a structured format. Each standalone query should be separated by a newline.
    Example:
        Input : get info and analyse for Belgium GP Race 2025 for driver number 4 and 55, lap 4, also how old is carlos sainz
        Output:
            Query 1 → get info and analyse for Belgium GP Race 2025 for driver number 4, lap 4

            Query 2 → get info and analyse for Belgium GP Race 2025 for driver number 55, lap 4

            Query 3 → how old is Carlos Sainz
    """)
    model = ChatGoogleGenerativeAI(model="gemini-2.0-flash-001", api_key=Gemini_api_key, temperature = 0.1)
    parser = StrOutputParser()
    
    all_messages = [system_message] + list(past_messages) + [HumanMessage(content=current_input)]
    all_messages = [msg for msg in all_messages if msg.content and msg.content.strip() != ""]   
    response = parser.invoke(model.invoke(all_messages))
    stanalone_ques = response.split('\n')
    final_ques_list = [ques for ques in stanalone_ques if ques.strip() != ""]

    state['sub_queries'] = final_ques_list
    if len(final_ques_list) > 0:
        state['query_classification'] = []
    state['structured_output'] = []
    print(final_ques_list)
    return state

def classify_query(state: F1AgentState) -> F1AgentState:
    """
    Given thr query, you have to determine wether its a general; query or a specific query.
    """
    past_messages = state['messages']
    list_of_queries = state['sub_queries']

    model = ChatGoogleGenerativeAI(model="gemini-2.0-flash-001", api_key=Gemini_api_key)
    classify_model = model.with_structured_output(ClassifyQuery)
    # Prepare messages
    system_message = [SystemMessage(content="""
    You are an expert Formula 1 analyst. Classify the user query into one of the following categories:
    1. f1_data_query: The query is related to specific F1 data (e.g., lap times, car telemetry).
    2. general_query: The query is general in nature and does not request specific F1 data.
    Always produce clear, concise, and structured answers.
    """)] 
    for query in list_of_queries:
        current_input = query.strip()
        all_messages = system_message + list(past_messages) + [HumanMessage(content=current_input)]
        all_messages = [msg for msg in all_messages if msg.content and msg.content.strip() != ""]

        response = classify_model.invoke(all_messages)
        query_info = {"is_f1_query": response.f1_data_query, "is_general_query": response.general_query, "actual_query": current_input}
        state['query_classification'].append(CompleteQuery(**query_info))

    print(state['query_classification'])
    
    return state


def general_qa_node(state: F1AgentState) -> F1AgentState:
    """
    This node handles general queries that do not require specific F1 data.
    It can be used to provide general information or answer questions about F1.
    """
    print("In general qa node")
    past_messages = state['messages']
    user_query_list = state['query_classification']
    for query in user_query_list:
        if query.is_general_query:
            current_input = query.actual_query.strip()
            print(f"Processing general query: {current_input}")

            model = ChatGoogleGenerativeAI(model="gemini-2.0-flash-001", api_key=Gemini_api_key)

            system_message = SystemMessage(content="""
            You are an expert Formula 1 analyst. Answer the user's query based on your knowledge and expertise.
            Provide clear, concise, and informative responses.
            """)

            # Prepare messages
            all_messages = [system_message] + list(past_messages) + [HumanMessage(content=current_input)]
            all_messages = [msg for msg in all_messages if msg.content and msg.content.strip() != ""]   
            response = model.invoke(all_messages)

            # Add the response to the state
            state['messages'] = list(state['messages']) + [HumanMessage(content = current_input), response]

    return state

def sentiment_analysis(state : F1AgentState):
    print("In sentiment analysis node")
    past_messages = state['messages']
    user_query_list = state['query_classification']
    model = ChatGoogleGenerativeAI(model="gemini-2.0-flash-001", api_key=Gemini_api_key)
    structured_llm = model.with_structured_output(AnalysisOutput)
    for query in user_query_list:
        if query.is_f1_query:
            current_input = query.actual_query.strip()
            print(f"Processing general query: {current_input}")

            #include Tool Message as well
            conversation_context = ""
            if len(past_messages) > 5:
                for msg in past_messages[-5:]:  # Last 5 messages for context
                    if isinstance(msg, HumanMessage):
                        conversation_context += f"Human: {msg.content}\n"
                    elif isinstance(msg, AIMessage):
                        conversation_context += f"AI: {msg.content}\n"
            else:
                for msg in past_messages:  
                    if isinstance(msg, HumanMessage):
                        conversation_context += f"Human: {msg.content}\n"
                    elif isinstance(msg, AIMessage):
                        conversation_context += f"AI: {msg.content}\n"

            # Create the prompt for analysis
            analysis_prompt = f"""
            Based on the user query and conversation history, provide a structured analysis:

            User Query: {current_input}
            
            Conversation History:
            {conversation_context}
            
            Analyze and determine:
            - data_car: True if the query contains or requests car data/information, False otherwise
            - data_lap: True if the query contains or requests lap data/information, False otherwise
            - analysis: True if the query requires analysis or reasoning, False otherwise
            
            Provide your response in the specified JSON format.
            """
            
            # Get structured output from the LLM
            try:
                result = structured_llm.invoke(analysis_prompt)
                structured_output = {
                    "data_car": result.data_car,
                    "data_lap": result.data_lap,
                    "is_analysis_needed": result.analysis,
                    "query": current_input
                }


                print(f"Structured Output: {structured_output}")
                state['structured_output'].append(F1DataQuery(**structured_output))
            except Exception as e:
                print(f"Error getting structured output: {e}")

                # Fallback to default values
                structured_output = {"data_car": False, "data_car":False, "analysis": False, "query": current_input}
                state['structured_output'].append(F1DataQuery(**structured_output))
            #add a key to state name as structured output and update it and the messages as well
            # state['structured_output'] = structured_output

    return state



def analyse_telemtry_agent(state : F1AgentState) -> F1AgentState:

    """
    Main agent function that processes user queries about F1 telemetry data.
    """
    
    # Create system message with context about available tools and capabilities
    system_message = SystemMessage(content="""
    You are an expert Formula 1 telemetry analyst with access to real-time race data via the OpenF1 API.

    Given a user query, extract structured information into this schema:

    driver_data: a list of dictionaries with:
      - driver_name (string or None)
      - driver_number (int or None)
      - country (string or None)
      - session (string or None, e.g., 'Race', 'Qualifying', 'Practice 1')
      - year (int or None)
      - lap_number (int or None)
      - speed (int or None)

    Rules:
    - If any field is not mentioned, set it to None.
    - If not applicable, set it to an empty string.
    - Normalize session names:
        "quali" → "Qualifying"
        "FP1/FP2/FP3" → "Practice 1/2/3"
        "sprint" → "Sprint"

    Example:
    Input: "get info and analyse for Belgium GP Race 2025 for driver number 4 lap 4"
    Output:
    driver_data=[
      {
        "driver_name": None,
        "driver_number": 4,
        "country": "Belgium",
        "session": "Race",
        "year": 2025,
        "lap_number": 4,
        "speed": None
      }
    ]
    """)

    #user can mention multiple laps, so we need to handle that, multiple drivers with multiple laps, multiple sessions, multiple years
    model = ChatGoogleGenerativeAI(model="gemini-2.0-flash-001", api_key=Gemini_api_key)
    structured_model = model.with_structured_output(InputToStructuredOutput)

    num_queries = len(state['structured_output'])

    for i in range(num_queries):
        user_input = state['structured_output'][i].query.strip()
 
        # Prepare messages
        all_messages = [system_message] + list(state['messages']) + [HumanMessage(content = user_input)]
        all_messages  = [msg for msg in all_messages if msg.content and msg.content.strip() != ""]

        response = structured_model.invoke(all_messages)
        state['messages'] = list(state['messages']) 
        
        print(response)

        driver_telemetry_data = []

        
        driver_name = response.driver_name
        driver_number = response.driver_number
        country = response.country
        session = response.session
        year = response.year
        lap_number = response.lap_number
        speed = response.speed
        
    if driver_number is not None and session is not None and year is not None and country is not None:
        # Get lap data
        print("getting lap data")
        lap_data = get_lap_data(country_name=country, session=session, year=int(year), driver_number=int(driver_number), lap_number=int(lap_number))
        if isinstance(lap_data, Exception):
            print(f"Error getting lap data: {lap_data}")
        else:
            print(pd.DataFrame(lap_data))
            state['messages'].append(AIMessage(content = f"{driver_name} lap {lap_number} data > {json.dumps(lap_data, default=str)}"))
            
    #         # Get car data
    #         car_data = get_car_data(country_name=country, session=session, year=int(year), driver_number=int(driver_number), speed=speed)
    #         if isinstance(car_data, Exception):
    #             print(f"Error getting car data: {car_data}")
    #             continue
            
    #         # Analyze telemetry
    #         analysis_result = analyse_telemetry(data_lap=lap_data, data_car=car_data)
    #         if not isinstance(analysis_result, Exception):
    #             analysis_dict = {"driver_name": driver_name, "driver_number": driver_number, "country": country, "session": session, "year": year, "lap_number": lap_number, "speed": speed, "analysis_result": analysis_result}
    #             driver_telemetry_data.append(analysis_dict)
            
    # state['messages'].append(AIMessage(content=f"{json.dumps(driver_telemetry_data, default=str)}"))

    return state


def routing_function_classify_query(state: F1AgentState):
    """ Route the state based on the query classification.
    """
    query_details = state['query_classification']
    if len(query_details) == 0:
        raise ValueError("No query classification found in the state.")
    
    for query in query_details: 
        if query.is_general_query:
            return "general_qa_node"
    
    return "sentiment_analysis"

def routing_function_qa_node(state: F1AgentState):
    query_list = state['query_classification']
    for query in query_list:
        if query.is_f1_query:
            return "sentiment_analysis"
    
    return END