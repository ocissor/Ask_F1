from typing import Optional, TypedDict, Annotated, Sequence, List 
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

class CompleteQuery(BaseModel):
    """Schema for the complete query input"""
    is_f1_query: bool = Field(..., description ="see if the given query is related to F1 data or not")
    is_general_query: bool = Field(..., description="see if the given query is general in nature or not")
    actual_query: str = Field(..., description="The actual query string that the user has provided")


class F1DataQuery(BaseModel):
    """Schema for the F1 data query input"""
    data_car: bool = Field(..., description="Boolean indicating if car data is needed or not")
    data_lap: bool = Field(..., description="Boolean indicating if lap data is needed or not")
    is_analysis_needed: bool = Field(..., description="Boolean indicating if analysis is needed or not")
    query:str = Field(..., description="The actual query string that the user has provided")

class F1AgentState(TypedDict):
    """"based on the user input have a conversation with the user about travel"""
    messages : Optional[Annotated[Sequence[BaseMessage], add_messages]]
    user_input : str
    structured_output : Optional[List[F1DataQuery]]
    query_classification : Optional[List[CompleteQuery]]  # 'f1_data_query' or 'general_query'
    sub_queries : Optional[List[str]]
